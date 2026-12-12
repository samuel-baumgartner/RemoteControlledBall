// Calibration tests for the digital twin (sim/). Each test drives a fixed profile, records the MPU6050 at
// 100 Hz into RAM and works out the numbers on the ESP. Page at http://192.168.4.1 (Wi-Fi "BallCalib").
#include <Arduino.h>
#include <ESP8266WebServer.h>
#include <ESP8266WiFi.h>
#include <Wire.h>
#include <math.h>

#include "../../firmware/config.h"
#include "analysis.h"
#include "page.h"
#include "stepper.h"

constexpr char AP_SSID[] = "BallCalib";
constexpr float MS = cfg::MICROSTEPS;

Stepper main_motor(cfg::PINS_MAIN, cfg::MAIN_FORWARD_DIR_HIGH, 2500.0f * MS, 250.0f * MS);
Stepper weight(cfg::PINS_WEIGHT, cfg::WEIGHT_PLUS_X_DIR_HIGH, cfg::WEIGHT_MAX_SPEED, cfg::WEIGHT_ACCEL);
ESP8266WebServer server(80);

// ---------------------------------------------------------------- MPU6050 (±4 g, ±500 °/s, DLPF 10 Hz)

constexpr uint8_t MPU = 0x68;

struct {
  bool ok = false;
  int16_t a[3] = {0, 0, 0};
  int16_t g[3] = {0, 0, 0};
  uint32_t last_init_ms = 0;
  uint32_t reads = 0;
  float rate = 0.0f;
} imu;

bool mpuWrite(uint8_t reg, uint8_t v) {
  Wire.beginTransmission(MPU);
  Wire.write(reg);
  Wire.write(v);
  return Wire.endTransmission() == 0;
}

bool mpuInit() {
  if (!mpuWrite(0x6B, 0x01)) return false;  // wake, clock from the X gyro PLL
  delay(5);
  // 10 Hz low-pass: the step vibration (hundreds of Hz) must not alias into the 100 Hz readings
  return mpuWrite(0x19, 0x00) && mpuWrite(0x1A, 0x05) && mpuWrite(0x1B, 0x08) && mpuWrite(0x1C, 0x08);
}

bool mpuRead() {
  Wire.beginTransmission(MPU);
  Wire.write(0x3B);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(static_cast<int>(MPU), 14, 1) != 14) return false;
  int16_t v[7];
  for (auto &x : v) x = static_cast<int16_t>((Wire.read() << 8) | Wire.read());
  for (int k = 0; k < 3; k++) {
    imu.a[k] = v[k];
    imu.g[k] = v[4 + k];
  }
  imu.reads++;
  return true;
}

// ---------------------------------------------------------------- end stops + weight homing

int a0_value = 0;
char endstop = 'n';  // 'n' none, 'A' (+x end), 'B' (-x end)
uint32_t endstop_ms = 0;

enum class Home : uint8_t { Idle, BackOff, SeekB, SeekA, ToCenter, Ok, Failed };
Home home = Home::Idle;
int32_t home_start = 0;

bool homing() { return home == Home::BackOff || home == Home::SeekB || home == Home::SeekA || home == Home::ToCenter; }
bool homed() { return home == Home::Ok; }
int32_t wCenter() { return travel / 2; }
int32_t wLo() { return cfg::WEIGHT_END_MARGIN_STEPS; }
int32_t wHi() { return travel - cfg::WEIGHT_END_MARGIN_STEPS; }

const char *homeName() {
  switch (home) {
    case Home::Idle: return "idle";
    case Home::Ok: return "ok";
    case Home::Failed: return "failed";
    default: return "homing";
  }
}

void sampleEndStops() {
  a0_value = analogRead(A0);
  endstop = a0_value >= cfg::ENDSTOP_A_MIN ? 'A' : a0_value >= cfg::ENDSTOP_B_MIN ? 'B' : 'n';
}

void startHoming() {
  weight.hardStop();
  weight.clearLimits();
  weight.setMaxSpeed(cfg::WEIGHT_MAX_SPEED);
  weight.setAccel(cfg::WEIGHT_ACCEL);
  home_start = weight.position();
  home = endstop == 'B' ? Home::BackOff : Home::SeekB;
}

void serviceHoming() {
  const uint32_t now = millis();
  if (now - endstop_ms >= (homing() ? cfg::ENDSTOP_HOMING_SAMPLE_MS : cfg::ENDSTOP_SAMPLE_MS)) {
    endstop_ms = now;
    sampleEndStops();
  }
  const float v = cfg::WEIGHT_HOMING_SPEED;
  switch (home) {
    case Home::BackOff:
      if (endstop != 'B') {
        weight.hardStop();
        home_start = weight.position();
        home = Home::SeekB;
      } else if (weight.position() - home_start > cfg::WEIGHT_BACKOFF_MAX_STEPS) {
        weight.hardStop();
        home = Home::Failed;
      } else {
        weight.setVelocity(v);
      }
      break;
    case Home::SeekB:
      if (endstop == 'B') {
        weight.hardStop();
        weight.setPosition(0);
        home = Home::SeekA;
      } else if (home_start - weight.position() > cfg::WEIGHT_TRAVEL_MAX_STEPS) {
        weight.hardStop();
        home = Home::Failed;
      } else {
        weight.setVelocity(-v);
      }
      break;
    case Home::SeekA:
      if (endstop == 'A') {
        weight.hardStop();
        travel = weight.position();
        if (travel < cfg::WEIGHT_TRAVEL_MIN_STEPS || travel > cfg::WEIGHT_TRAVEL_MAX_STEPS) {
          home = Home::Failed;
          break;
        }
        weight.setLimits(wLo(), wHi());
        weight.moveTo(wCenter());
        home = Home::ToCenter;
      } else if (weight.position() > cfg::WEIGHT_TRAVEL_MAX_STEPS) {
        weight.hardStop();
        home = Home::Failed;
      } else {
        weight.setVelocity(v);
      }
      break;
    case Home::ToCenter:
      if (weight.atTarget()) home = Home::Ok;
      break;
    case Home::Ok:
      // a pressed button now means lost steps: re-reference
      if (endstop == 'B') {
        if (weight.speed() < 0) weight.hardStop();
        weight.setPosition(0);
      } else if (endstop == 'A') {
        if (weight.speed() > 0) weight.hardStop();
        weight.setPosition(travel);
      }
      break;
    default:
      break;
  }
}

// Straight drive: feedforward plus a heading PI.
// Every hard-floor run curved right with the carriage centred, and shifting toward button B (−x)
// reduced that curve, so the carriage starts STEER_FF steps that way. The PI then trims around it.
// Gyro about the axle is the pendulum swing and is taken out; what is left along "up" is the turn.
// On this mounting a positive value is a right turn, and +x (button A) turns the path left.
constexpr float STEER_FF = -36.0f;  // full steps, button B. About 8 mm.
struct {
  float bias[3] = {0, 0, 0};
  float up[3] = {0, 0, 1};
  int n = 0;
  bool ready = false;
  float heading = 0;  // deg, + = right
  float yawF = 0;     // deg/s, low-passed
  float integ = 0;    // deg·s
  float cov[3][3] = {};
  float axle[3] = {1, 0, 0};
  float cmd = 0;  // full steps from centre, slew-limited
  uint32_t last_us = 0;
} steer;

void steerReset() {
  steer = {};
  steer.axle[0] = 1;
  steer.cmd = STEER_FF;
}

void steerGoto(float steps) {
  int32_t target = wCenter() + static_cast<int32_t>(lroundf(steps)) * static_cast<int32_t>(MS);
  weight.moveTo(constrain(target, wLo(), wHi()));
}

void steerOnSample(float t) {
  float a[3], g[3];
  for (int k = 0; k < 3; k++) {
    a[k] = imu.a[k] / ACC_LSB;
    g[k] = imu.g[k] / GYR_LSB;
  }
  const uint32_t now = micros();
  float dt = steer.last_us ? (now - steer.last_us) * 1e-6f : 0.01f;
  steer.last_us = now;
  dt = fminf(dt, 0.05f);

  if (t < QUIET_S - 0.05f) {
    for (int k = 0; k < 3; k++) {
      steer.bias[k] += g[k];
      steer.up[k] += a[k];
    }
    steer.n++;
    steerGoto(STEER_FF);
    return;
  }
  if (!steer.ready) {
    if (!steer.n) return;
    for (int k = 0; k < 3; k++) {
      steer.bias[k] /= steer.n;
      steer.up[k] /= steer.n;
    }
    norm3(steer.up);
    steer.ready = true;
  }
  float w[3];
  for (int k = 0; k < 3; k++) w[k] = g[k] - steer.bias[k];
  propagate(steer.up, w, dt);
  float an[3] = {a[0], a[1], a[2]};
  if (fabsf(norm3(an) - 1.0f) < 0.12f) {
    const float k = fminf(1.0f, dt / 2.0f);
    for (int c = 0; c < 3; c++) steer.up[c] += k * (an[c] - steer.up[c]);
    norm3(steer.up);
  }
  const float energy = dot3(w, w);
  if (energy > 400.0f) {
    const float a_ = fminf(1.0f, dt / 0.5f);
    for (int r = 0; r < 3; r++)
      for (int c = 0; c < 3; c++) steer.cov[r][c] += (w[r] * w[c] - steer.cov[r][c]) * a_;
    float m[3];
    for (int r = 0; r < 3; r++)
      m[r] = steer.cov[r][0] * steer.axle[0] + steer.cov[r][1] * steer.axle[1] + steer.cov[r][2] * steer.axle[2];
    if (norm3(m) > 0.5f) {
      if (m[0] < 0) {
        for (int k = 0; k < 3; k++) m[k] = -m[k];
      }
      for (int k = 0; k < 3; k++) steer.axle[k] = m[k];
    }
  }
  const float au = dot3(steer.axle, steer.up);
  const float yaw = (dot3(w, steer.up) - au * dot3(w, steer.axle)) / fmaxf(0.3f, 1.0f - au * au);
  // Slow on purpose: the pendulum swing leaks into this yaw, and a fast correction slams the
  // carriage into the stop and back. The carriage should creep to the side that cancels the curve.
  steer.yawF += (yaw - steer.yawF) * fminf(1.0f, dt / 0.8f);

  const float tEnd = test.kind == Kind::Hold ? QUIET_S + HOLD_DRIVE_S : QUIET_S + tUp() + test.C;
  const float stopAt = test.kind == Kind::Hold ? tEnd : tEnd + tUp();
  const float sps = main_motor.speed() / MS;
  if (t >= stopAt) {
    steer.cmd = 0;
    weight.moveTo(wCenter());
    return;
  }
  if (fabsf(sps) < 30.0f) {
    steerGoto(STEER_FF);
    return;
  }
  steer.heading += steer.yawF * dt;
  const float sign = sps >= 0 ? 1.0f : -1.0f;
  constexpr float LIM = 72.0f;
  const float fb = sign * (0.55f * steer.heading + 0.9f * steer.integ);
  const float raw = fb + STEER_FF;
  if (!(fabsf(raw) >= LIM && steer.heading * sign * raw > 0)) steer.integ += steer.heading * dt;
  steer.integ = constrain(steer.integ, -160.0f, 160.0f);
  const float goal = constrain(sign * (0.55f * steer.heading + 0.9f * steer.integ) + STEER_FF, -LIM, LIM);
  const float step = 22.0f * dt;
  steer.cmd += constrain(goal - steer.cmd, -step, step);
  steerGoto(steer.cmd);
}

// Hold the pendulum forward, where its weight pushes the ball the hardest. A fixed step rate
// swings it through that angle and the ball rolling throws it back. The step rate instead ramps
// for as long as the lean is short of the target, and the ramp narrows to ±250 steps/s² so a
// swing cannot be chased over the top. Near the top step rate the target eases down, so the
// pendulum is set down rather than dropped.
struct {
  float bias[3] = {};
  float up0[3] = {};
  float up[3] = {};
  int n = 0;
  bool ready = false;
  bool havePrev = false;
  float prev = 0;
  float rateF = 0;
  float cmd = 0;
  float vref = 0;   // shell rate the stick is asking for, rad/s
  float aRef = 0;   // feedforward angular acceleration, rad/s²
  float integ = 0;  // integrated shell-rate error, rad
  uint32_t last_us = 0;
} hold;

void holdReset() { hold = {}; }

void holdOnSample(float t) {
  float a[3], g[3];
  for (int k = 0; k < 3; k++) {
    a[k] = imu.a[k] / ACC_LSB;
    g[k] = imu.g[k] / GYR_LSB;
  }
  const uint32_t now = micros();
  float dt = hold.last_us ? (now - hold.last_us) * 1e-6f : 0.01f;
  hold.last_us = now;
  dt = fminf(dt, 0.05f);
  if (t < QUIET_S - 0.05f) {
    for (int k = 0; k < 3; k++) {
      hold.bias[k] += g[k];
      hold.up0[k] += a[k];
    }
    hold.n++;
    main_motor.setVelocity(0);
    return;
  }
  if (!hold.ready) {
    if (!hold.n) return;
    for (int k = 0; k < 3; k++) {
      hold.bias[k] /= hold.n;
      hold.up0[k] /= hold.n;
    }
    norm3(hold.up0);
    for (int k = 0; k < 3; k++) hold.up[k] = hold.up0[k];
    hold.ready = true;
  }
  float w[3];
  for (int k = 0; k < 3; k++) w[k] = g[k] - hold.bias[k];
  propagate(hold.up, w, dt);
  const float axle[3] = {1, 0, 0};  // sensor X is the axle
  const float pitch = angleAbout(hold.up0, hold.up, axle);
  float rate = 0;
  if (hold.havePrev && dt > 1e-4f) rate = constrain((pitch - hold.prev) / dt, -300.0f, 300.0f);
  hold.prev = pitch;
  hold.havePrev = true;
  hold.rateF += (rate - hold.rateF) * fminf(1.0f, dt / 0.08f);
  if (t >= QUIET_S + HOLD_DRIVE_S) {
    hold.cmd = 0;
    main_motor.setAccel(300.0f * MS);
    main_motor.setVelocity(0);
    return;
  }
  // 30° is the highest lean the motor can keep while its step rate is still rising.
  // Above ~850 steps/s there is little room left, so the target comes down to 15°.
  const float ease = constrain((hold.cmd - 850.0f) / 300.0f, 0.0f, 1.0f);
  const float target = 30.0f * (1.0f - ease) + 15.0f * ease;
  const float acc = constrain(18.0f * (target - pitch) - 7.0f * hold.rateF, -250.0f, 250.0f);
  hold.cmd = constrain(hold.cmd + acc * dt, -60.0f, 1050.0f);
  main_motor.setAccel(250.0f * MS);
  main_motor.setVelocity(hold.cmd * MS);
}

// Stick drive. The stick sets a shell speed. Feedforward is the lean the twin needs for the
// acceleration in progress (sin θ = 0.11032 * α̈, from Ap/Bp/K of the linearized pendulum).
// LQR holds that lean and the speed; it was designed at 100 Hz. The step rate is only limited
// by the motor, which has nothing left near 2000 steps/s on 11.1 V, so the stick stops at 1800.
// Letting go asks for a stop, and the feedforward lean reverses so the ball brakes.
// Gains for state [pitch error, pitch rate, speed error, speed-error integral], u in rad/s².
static constexpr float kLqr[4] = {24.9377f, 2.1846f, 7.5700f, 5.7081f};
static constexpr float kBpOverK = 0.11032f;
static constexpr float kSpsPerRad = 119.366f;
static constexpr float kStickSpsMax = 1800.0f;
int stick_x = 0, stick_y = 0;
uint32_t stick_ms = 0;
float stick_pitch = 0;

void stickOnSample() {
  float a[3], g[3];
  for (int k = 0; k < 3; k++) {
    a[k] = imu.a[k] / ACC_LSB;
    g[k] = imu.g[k] / GYR_LSB;
  }
  const uint32_t now = micros();
  float dt = hold.last_us ? (now - hold.last_us) * 1e-6f : 0.01f;
  hold.last_us = now;
  dt = fminf(dt, 0.05f);
  if (!hold.ready) {
    for (int k = 0; k < 3; k++) {
      hold.bias[k] = g[k];
      hold.up0[k] = a[k];
    }
    norm3(hold.up0);
    for (int k = 0; k < 3; k++) hold.up[k] = hold.up0[k];
    hold.ready = true;
    hold.havePrev = false;
  }
  float w[3];
  for (int k = 0; k < 3; k++) w[k] = g[k] - hold.bias[k];
  propagate(hold.up, w, dt);
  const float axle[3] = {1, 0, 0};
  const float pitch = angleAbout(hold.up0, hold.up, axle);
  stick_pitch = pitch;
  float rate = 0;
  if (hold.havePrev && dt > 1e-4f) rate = constrain((pitch - hold.prev) / dt, -300.0f, 300.0f);
  hold.prev = pitch;
  hold.havePrev = true;
  hold.rateF += (rate - hold.rateF) * fminf(1.0f, dt / 0.06f);

  const bool asked = abs(stick_y) >= 12;
  const float spsNow = main_motor.speed() / MS;
  if (homed()) {
    weight.setMaxSpeed(200.0f * MS);
    weight.setAccel(cfg::WEIGHT_ACCEL);
    if (!asked && abs(stick_x) < 12 && fabsf(spsNow) < 40.0f) weight.moveTo(wCenter());
    else steerGoto(constrain(STEER_FF + stick_x / 100.0f * 40.0f, -72.0f, 72.0f));
  }
  // Already stopped: keep the attitude fresh and don't chase sensor noise.
  if (!asked && fabsf(hold.vref) < 0.15f && fabsf(spsNow) < 30.0f && fabsf(pitch) < 8.0f) {
    hold.cmd = 0;
    hold.vref = 0;
    hold.aRef = 0;
    hold.integ = 0;
    for (int k = 0; k < 3; k++) {
      hold.bias[k] = g[k];
      hold.up0[k] = a[k];
    }
    norm3(hold.up0);
    for (int k = 0; k < 3; k++) hold.up[k] = hold.up0[k];
    hold.havePrev = false;
    hold.rateF = 0;
    stick_pitch = 0;
    main_motor.setVelocity(0);
    return;
  }
  const float th = pitch * (PI / 180.0f);
  const float thd = hold.rateF * (PI / 180.0f);
  const float vMax = kStickSpsMax / kSpsPerRad;
  const float target = asked ? stick_y / 100.0f * vMax : 0.0f;
  const float aDrive = sinf(24.0f * PI / 180.0f) / kBpOverK;
  const float aBrake = sinf(36.0f * PI / 180.0f) / kBpOverK;
  const float aLim = fabsf(target) < fabsf(hold.vref) - 0.05f ? aBrake : aDrive;
  const float aWant = constrain((target - hold.vref) / 0.30f, -aLim, aLim);
  hold.aRef += constrain(aWant - hold.aRef, -16.0f * dt, 16.0f * dt);
  hold.vref += hold.aRef * dt;
  if (!asked && fabsf(hold.vref) < 0.12f) hold.vref = 0;
  const float thFf = asinf(constrain(kBpOverK * hold.aRef, -0.92f, 0.92f));
  const float v = spsNow / kSpsPerRad;
  const float eTh = constrain(th - thFf, -0.9f, 0.9f);
  const float ev = v - hold.vref;
  const float u = hold.aRef + constrain(-(kLqr[0] * eTh + kLqr[1] * thd + kLqr[2] * ev + kLqr[3] * hold.integ), -6.0f, 6.0f);
  if (fabsf(spsNow) < kStickSpsMax - 50.0f) hold.integ = constrain(hold.integ + ev * dt, -1.2f, 1.2f);
  const float goal = constrain(spsNow + u * kSpsPerRad * dt, -kStickSpsMax, kStickSpsMax);
  hold.cmd = goal;
  main_motor.setAccel((fabsf(u * kSpsPerRad) + 80.0f) * MS);
  main_motor.setVelocity(goal * MS);
}

// Sets the motors for test time t and the instruction shown on the page.
void script(float t) {
  switch (test.kind) {
    case Kind::Rest:
      test.phase = "Keep the ball still";
      break;
    case Kind::Rock:
      test.phase = t < 1.0f ? "Keep still" : "Roll the ball ~5 cm, hold 1 s, let go. Then hands off.";
      break;
    case Kind::Weight:
      weight.moveTo(t < 1.0f ? wCenter() : t < 5.0f ? wLo() : t < 9.0f ? wHi() : wCenter());
      test.phase = t < 1.0f ? "Still" : t < 5.0f ? "Weight to -x end (button B side)" : t < 9.0f ? "Weight to +x end (button A side)" : "Weight back to the centre";
      break;
    case Kind::Drive: {
      const float tEnd = QUIET_S + tUp() + test.C;
      main_motor.setVelocity(t >= QUIET_S && t < tEnd ? test.dir * test.V * MS : 0.0f);
      test.phase = t < QUIET_S ? "Still" : t < QUIET_S + tUp() ? "Speeding up, holding heading" : t < tEnd ? "Cruising, holding heading" : t < tEnd + tUp() ? "Slowing down" : "Stopped, measuring the swing";
      break;
    }
    case Kind::Hold:
      test.phase = t < QUIET_S ? "Still" : t < QUIET_S + 1.2f ? "Bringing the pendulum forward" : t < QUIET_S + HOLD_DRIVE_S ? "Holding the push" : "Stopped, pendulum settling";
      break;
    case Kind::Turn: {
      const float t1 = turnStart();
      main_motor.setVelocity(t >= QUIET_S && t < t1 + test.D + 2.0f ? test.V * MS : 0.0f);
      weight.moveTo(t >= t1 && t < t1 + test.D ? (test.side > 0 ? wHi() : wLo()) : wCenter());
      test.phase = t < QUIET_S ? "Still" : t < t1 ? "Straight" : t < t1 + test.D ? "Turning" : t < t1 + test.D + 2.0f ? "Straight again" : "Stopping";
      break;
    }
    default:
      break;
  }
}

void finishTest(bool aborted) {
  main_motor.setVelocity(0);
  test.pulses = lroundf((main_motor.position() - test.pulses) / MS);
  if (homed()) weight.moveTo(wCenter());
  if (aborted || n_samples < 50) {
    addResult(header() + ",\"aborted\":true}");
  } else {
    switch (test.kind) {
      case Kind::Rest: addResult(analyzeRest()); break;
      case Kind::Rock: addResult(analyzeRock()); break;
      case Kind::Weight: addResult(analyzeWeight()); break;
      case Kind::Drive: addResult(analyzeDrive()); break;
      case Kind::Hold: addResult(analyzeHold()); break;
      case Kind::Turn: addResult(analyzeTurn()); break;
      default: break;
    }
  }
  test.kind = Kind::None;
  test.phase = "";
}

String startTest() {
  if (test.kind != Kind::None) return "a test is already running";
  if (!imu.ok) return "MPU6050 not found";
  stick_x = stick_y = 0;
  hold.cmd = 0;
  hold.vref = 0;
  hold.aRef = 0;
  hold.integ = 0;
  main_motor.setVelocity(0);
  const String k = server.arg("test");
  auto f = [](const char *name, float lo, float hi, float d) {
    return server.hasArg(name) ? constrain(server.arg(name).toFloat(), lo, hi) : d;
  };
  test.A = f("A", 50, 3000, 250);
  test.V = f("V", 50, 2000, 400);
  test.C = f("C", 0, 8, 4);
  test.dir = f("dir", -1, 1, 1) < 0 ? -1 : 1;
  test.side = f("side", -1, 1, 1) < 0 ? -1 : 1;
  test.D = f("D", 2, 10, 6);
  test.floor = server.hasArg("floor") ? server.arg("floor") : String("hard");
  Kind kind;
  float T;
  if (k == "rest") {
    kind = Kind::Rest, T = 10;
  } else if (k == "rock") {
    kind = Kind::Rock, T = 15;
  } else if (k == "weight") {
    kind = Kind::Weight, T = 13;
  } else if (k == "drive") {
    kind = Kind::Drive, T = QUIET_S + 2 * tUp() + test.C + 5;
  } else if (k == "turn") {
    kind = Kind::Turn, T = turnStart() + test.D + 2 + tUp() + 2;
  } else if (k == "hold") {
    kind = Kind::Hold, T = QUIET_S + HOLD_DRIVE_S + 4;
  } else {
    return "unknown test";
  }
  if ((kind == Kind::Weight || kind == Kind::Turn || kind == Kind::Drive || kind == Kind::Hold) && !homed()) return "weight not homed yet";
  if (T > 60) return "test would take longer than 60 s, raise the acceleration";
  main_motor.setAccel(test.A * MS);
  weight.setMaxSpeed(kind == Kind::Drive || kind == Kind::Hold ? 120.0f * MS : cfg::WEIGHT_MAX_SPEED);
  weight.setAccel(cfg::WEIGHT_ACCEL);
  if (kind == Kind::Drive || kind == Kind::Hold) steerReset();
  if (kind == Kind::Hold) holdReset();
  test.T = T;
  const uint32_t ms = static_cast<uint32_t>(ceilf(T * 1000.0f / (kMaxSamples - 5)));
  sample_us = (ms < 10 ? 10 : ms) * 1000;
  n_samples = 0;
  test.pulses = main_motor.position();
  test.t0_ms = millis();
  test.kind = kind;
  return "";
}

// ---------------------------------------------------------------- loop services

void serviceImu() {
  static uint32_t next_us = 0;
  static uint32_t rate_ms = 0, rate_reads = 0;
  const uint32_t now = micros();
  if (!imu.ok) {
    if (millis() - imu.last_init_ms > 2000) {
      imu.last_init_ms = millis();
      imu.ok = mpuInit();
    }
    return;
  }
  const uint32_t step = test.kind == Kind::None ? 10000 : sample_us;
  if (static_cast<int32_t>(now - next_us) < 0) return;
  next_us = static_cast<int32_t>(now - next_us) > static_cast<int32_t>(3 * step) ? now + step : next_us + step;
  if (!mpuRead()) {
    imu.ok = false;
    imu.last_init_ms = millis();
    if (test.kind != Kind::None) finishTest(true);
    hold.cmd = 0;
    hold.vref = 0;
    hold.aRef = 0;
    hold.integ = 0;
    main_motor.setVelocity(0);
    return;
  }
  if (millis() - rate_ms >= 1000) {
    imu.rate = (imu.reads - rate_reads) * 1000.0f / (millis() - rate_ms);
    rate_reads = imu.reads;
    rate_ms = millis();
  }
  if (test.kind != Kind::None && n_samples < kMaxSamples) {
    Sample &s = buf[n_samples++];
    s.t_ms = static_cast<uint16_t>(millis() - test.t0_ms);
    for (int k = 0; k < 3; k++) {
      s.a[k] = imu.a[k];
      s.g[k] = imu.g[k];
    }
    s.sps = static_cast<int16_t>(lroundf(main_motor.speed() / MS));
    s.wpos = homed() ? static_cast<int16_t>((weight.position() - wCenter()) / static_cast<int32_t>(MS)) : 0;
    const float tSample = (millis() - test.t0_ms) * 1e-3f;
    if (test.kind == Kind::Hold) holdOnSample(tSample);
    if (test.kind == Kind::Drive || test.kind == Kind::Hold) steerOnSample(tSample);
  } else if (imu.ok) {
    stickOnSample();
  }
}

void serviceTest() {
  if (test.kind == Kind::None) return;
  const float t = (millis() - test.t0_ms) * 1e-3f;
  if (t >= test.T || n_samples >= kMaxSamples) {
    finishTest(false);
    return;
  }
  script(t);
}

void updateSteppers() {
  static uint32_t last_us = micros();
  const uint32_t now = micros();
  const float dt = fminf((now - last_us) * 1e-6f, 0.05f);
  last_us = now;
  main_motor.update(dt);
  weight.update(dt);
}

// ---------------------------------------------------------------- HTTP

String statusJson() {
  const float a[3] = {imu.a[0] / ACC_LSB, imu.a[1] / ACC_LSB, imu.a[2] / ACC_LSB};
  const float g[3] = {imu.g[0] / GYR_LSB - rest_bias[0], imu.g[1] / GYR_LSB - rest_bias[1], imu.g[2] / GYR_LSB - rest_bias[2]};
  float u[3] = {a[0], a[1], a[2]};
  norm3(u);
  String j = "{\"imu\":";
  j += imu.ok ? "true" : "false";
  j += ",\"imuRate\":" + num(imu.rate, 0);
  j += ",\"home\":\"" + String(homeName()) + "\",\"travel\":" + String(travel);
  j += ",\"weightMm\":" + num(homed() ? (weight.position() - wCenter()) / MS * WS_MM_PER_STEP : 0, 1);
  j += ",\"mainSps\":" + num(main_motor.speed() / MS, 0);
  j += ",\"acc\":" + vec(a) + ",\"gyro\":" + vec(g, 1);
  j += ",\"pitchRaw\":" + num(atan2f(-a[0], a[2]) * RAD_TO_DEG, 1) + ",\"rollRaw\":" + num(atan2f(a[1], fabsf(a[2])) * RAD_TO_DEG, 1);
  j += ",\"haveRest\":";
  j += have_rest ? "true" : "false";
  if (have_rest) j += ",\"tiltFromRest\":" + num(acosf(constrain(dot3(u, rest_up), -1.0f, 1.0f)) * RAD_TO_DEG, 1);
  j += ",\"stickX\":" + String(stick_x) + ",\"stickY\":" + String(stick_y);
  j += ",\"lean\":" + num(stick_pitch, 1);
  j += ",\"running\":\"" + String(kindName(test.kind)) + "\",\"phase\":\"" + String(test.phase) + "\"";
  j += ",\"t\":" + num(test.kind == Kind::None ? 0 : (millis() - test.t0_ms) * 1e-3f, 1) + ",\"T\":" + num(test.T, 1);
  j += ",\"seq\":" + String(result_seq) + ",\"heap\":" + String(ESP.getFreeHeap()) + "}";
  return j;
}

void sendJson(const String &j) {
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json", j);
}

void setupRoutes() {
  server.on("/", HTTP_GET, []() {
    server.sendHeader("Cache-Control", "no-store");
    server.send_P(200, "text/html", PAGE_HTML);
  });
  server.on("/api/status", HTTP_GET, []() { sendJson(statusJson()); });
  server.on("/api/start", HTTP_ANY, []() {
    const String err = startTest();
    sendJson(err.length() ? "{\"error\":\"" + err + "\"}" : String("{\"ok\":true}"));
  });
  server.on("/api/stop", HTTP_ANY, []() {
    stick_x = stick_y = 0;
    hold.cmd = 0;
    hold.vref = 0;
    hold.aRef = 0;
    hold.integ = 0;
    if (test.kind != Kind::None) finishTest(true);
    main_motor.setVelocity(0);
    if (homed()) weight.moveTo(wCenter());
    sendJson("{\"ok\":true}");
  });
  server.on("/api/stick", HTTP_ANY, []() {
    if (test.kind != Kind::None) {
      sendJson("{\"error\":\"a test is running\"}");
      return;
    }
    if (!imu.ok) {
      sendJson("{\"error\":\"MPU6050 not found\"}");
      return;
    }
    stick_x = constrain(server.arg("x").toInt(), -100, 100);
    stick_y = constrain(server.arg("y").toInt(), -100, 100);
    stick_ms = millis();
    sendJson("{\"ok\":true}");
  });
  server.on("/api/home", HTTP_ANY, []() {
    if (test.kind == Kind::None) startHoming();
    sendJson("{\"ok\":true}");
  });
  server.on("/api/results", HTTP_GET, []() {
    String j = "[";
    for (int i = 0; i < history_n; i++) {
      if (i) j += ",";
      j += history[i];
    }
    sendJson(j + "]");
  });
  server.on("/api/csv", HTTP_GET, []() {
    if (test.kind != Kind::None) {
      server.send(409, "text/plain", "test running");
      return;
    }
    server.sendHeader("Content-Disposition", "attachment; filename=calib_last.csv");
    server.setContentLength(CONTENT_LENGTH_UNKNOWN);
    server.send(200, "text/csv", "");
    String chunk = "t_s,ax_g,ay_g,az_g,gx_dps,gy_dps,gz_dps,main_sps,weight_steps\n";
    for (size_t i = 0; i < n_samples; i++) {
      const Sample &s = buf[i];
      chunk += String(s.t_ms * 1e-3f, 3);
      for (int k = 0; k < 3; k++) chunk += "," + String(s.a[k] / ACC_LSB, 4);
      for (int k = 0; k < 3; k++) chunk += "," + String(s.g[k] / GYR_LSB, 2);
      chunk += "," + String(s.sps) + "," + String(s.wpos) + "\n";
      if (chunk.length() > 1200) {
        server.sendContent(chunk);
        chunk = "";
      }
    }
    server.sendContent(chunk);
    server.sendContent("");
  });
  server.onNotFound([]() { server.send(404, "text/plain", "not found"); });
}

void setup() {
  Serial.begin(cfg::SERIAL_BAUD, SERIAL_8N1, SERIAL_TX_ONLY);
  // side-motor drivers: keep STEP low so they stay put
  for (uint8_t p : {cfg::PINS_ARM_Z.step, cfg::PINS_ARM_A.step}) {
    pinMode(p, OUTPUT);
    digitalWrite(p, LOW);
  }
  main_motor.begin();
  weight.begin();
  stepper_timer::start({&main_motor, &weight});

  Wire.begin(cfg::PIN_I2C_SDA, cfg::PIN_I2C_SCL);
  Wire.setClock(cfg::I2C_CLOCK_HZ);
  Wire.setClockStretchLimit(1000);
  imu.ok = mpuInit();
  imu.last_init_ms = millis();

  WiFi.persistent(false);
  WiFi.mode(WIFI_AP);
  WiFi.softAP(AP_SSID);
  setupRoutes();
  server.begin();
  Serial.printf("[calib] AP \"%s\" at http://%s, imu %s\n", AP_SSID, WiFi.softAPIP().toString().c_str(), imu.ok ? "ok" : "missing");

  sampleEndStops();
  startHoming();
}

void loop() {
  server.handleClient();
  if (stick_ms && millis() - stick_ms > 400) {
    stick_x = stick_y = 0;
    stick_ms = 0;
  }
  serviceImu();
  serviceHoming();
  serviceTest();
  updateSteppers();
}
