#include <Arduino.h>
#include <ESP8266WebServer.h>
#include <ESP8266WiFi.h>
#include <Wire.h>
#include <math.h>

#include "config.h"
#include "index_html.h"
#include "steppers.h"

Stepper main_motor(cfg::PINS_MAIN, cfg::MAIN_FORWARD_DIR_HIGH, cfg::MAIN_MAX_SPEED, cfg::MAIN_ACCEL);
Stepper weight(cfg::PINS_WEIGHT, cfg::WEIGHT_PLUS_X_DIR_HIGH, cfg::WEIGHT_MAX_SPEED, cfg::WEIGHT_ACCEL);
Stepper arm_z(cfg::PINS_ARM_Z, cfg::ARM_Z_POSITIVE_DIR_HIGH, cfg::ARM_MAX_SPEED, cfg::ARM_ACCEL);
Stepper arm_a(cfg::PINS_ARM_A, cfg::ARM_A_POSITIVE_DIR_HIGH, cfg::ARM_MAX_SPEED, cfg::ARM_ACCEL);
ESP8266WebServer server(80);

int16_t cmd_drive = 0;  // -100..100, + = forward
int16_t cmd_steer = 0;  // -100..100, + = right
uint32_t last_control_cmd_ms = 0;
float arm_z_target_deg = 0.0f;
float arm_a_target_deg = 0.0f;

// Tunable from /api/pitch-limit (defaults in config.h). Reduce drive when pitch passes ±threshold.
float g_pitch_limit_kp = cfg::FB_PITCH_LIMIT_PID_KP_DEFAULT;
float g_pitch_limit_ki = cfg::FB_PITCH_LIMIT_PID_KI_DEFAULT;
float g_pitch_limit_kd = cfg::FB_PITCH_LIMIT_PID_KD_DEFAULT;
float g_pitch_limit_thresh_deg = cfg::FB_PITCH_LIMIT_DEG_DEFAULT;
int16_t g_fb_max_pct = cfg::FB_MAX_SPEED_DEFAULT_PERCENT;

bool g_roll_pid_enabled = cfg::ROLL_PID_DEFAULT_ENABLED;
float g_roll_kp = cfg::PID_KP_DEFAULT;
float g_roll_ki = cfg::PID_KI_DEFAULT;
float g_roll_kd = cfg::PID_KD_DEFAULT;
float g_roll_setpoint_max_deg = cfg::ROLL_SETPOINT_MAX_DEG;
float g_roll_limit_thresh_deg = cfg::ROLL_LIMIT_THRESH_DEG_DEFAULT;
float g_roll_limit_kp = cfg::ROLL_LIMIT_PID_KP_DEFAULT;
float g_roll_limit_ki = cfg::ROLL_LIMIT_PID_KI_DEFAULT;
float g_roll_limit_kd = cfg::ROLL_LIMIT_PID_KD_DEFAULT;

struct PidState {
  float i = 0.0f;
  float e_prev = 0.0f;
  uint32_t last_ms = 0;

  void reset() {
    i = 0.0f;
    e_prev = 0.0f;
    last_ms = 0;
  }

  // Seconds since the previous call, clamped to sane values.
  float dt() {
    const uint32_t now = millis();
    float d = 0.02f;
    if (last_ms != 0) {
      d = static_cast<float>(now - last_ms) * 0.001f;
      if (d < 0.001f) d = 0.001f;
      if (d > 0.25f) d = 0.02f;
    }
    last_ms = now;
    return d;
  }
};

PidState g_fb_pitch_pid;
PidState g_roll_pid;
PidState g_roll_limit_pid;

// ---------------------------------------------------------------- end stops (A0 ladder)

enum class EndStop : uint8_t { None, A, B };

struct {
  int a0 = 0;
  EndStop state = EndStop::None;
  uint32_t last_ms = 0;
} endstops;

const char *endStopName(EndStop e) {
  switch (e) {
    case EndStop::A: return "A";
    case EndStop::B: return "B";
    default: return "none";
  }
}

void sampleEndStops() {
  endstops.a0 = analogRead(A0);
  if (endstops.a0 >= cfg::ENDSTOP_A_MIN) {
    endstops.state = EndStop::A;
  } else if (endstops.a0 >= cfg::ENDSTOP_B_MIN) {
    endstops.state = EndStop::B;
  } else {
    endstops.state = EndStop::None;
  }
}

// ---------------------------------------------------------------- weight-shift homing
// Position 0 = where button B (-x) triggers; weight_travel = where button A (+x) triggers.

enum class HomeState : uint8_t { Idle, BackOff, SeekB, SeekA, ToCenter, Ok, Failed };

HomeState home_state = HomeState::Idle;
int32_t home_start_pos = 0;
int32_t weight_travel = 0;

bool homingActive();

void serviceEndStops() {
  const uint32_t now = millis();
  const uint32_t interval = homingActive() ? cfg::ENDSTOP_HOMING_SAMPLE_MS : cfg::ENDSTOP_SAMPLE_MS;
  if (now - endstops.last_ms < interval) return;
  endstops.last_ms = now;
  sampleEndStops();
}

const char *homeStateName() {
  switch (home_state) {
    case HomeState::Idle: return "idle";
    case HomeState::Ok: return "ok";
    case HomeState::Failed: return "failed";
    default: return "homing";
  }
}

bool weightHomed() { return home_state == HomeState::Ok; }

bool homingActive() {
  return home_state == HomeState::BackOff || home_state == HomeState::SeekB ||
         home_state == HomeState::SeekA || home_state == HomeState::ToCenter;
}

int32_t weightCenter() { return weight_travel / 2; }

void startHoming() {
  weight.hardStop();
  weight.clearLimits();
  home_start_pos = weight.position();
  home_state = endstops.state == EndStop::B ? HomeState::BackOff : HomeState::SeekB;
  Serial.println(F("[home] starting"));
}

void failHoming(const __FlashStringHelper *why) {
  weight.hardStop();
  home_state = HomeState::Failed;
  Serial.print(F("[home] FAILED: "));
  Serial.println(why);
}

void serviceHoming() {
  const EndStop es = endstops.state;
  switch (home_state) {
    case HomeState::BackOff:
      if (es != EndStop::B) {
        weight.hardStop();
        home_start_pos = weight.position();
        home_state = HomeState::SeekB;
      } else if (weight.position() - home_start_pos > cfg::WEIGHT_BACKOFF_MAX_STEPS) {
        failHoming(F("button B stays pressed"));
      } else {
        weight.setVelocity(cfg::WEIGHT_HOMING_SPEED);
      }
      break;

    case HomeState::SeekB:
      if (es == EndStop::B) {
        weight.hardStop();
        weight.setPosition(0);
        home_state = HomeState::SeekA;
      } else if (home_start_pos - weight.position() > cfg::WEIGHT_TRAVEL_MAX_STEPS) {
        failHoming(F("button B never pressed"));
      } else {
        weight.setVelocity(-cfg::WEIGHT_HOMING_SPEED);
      }
      break;

    case HomeState::SeekA:
      if (es == EndStop::A) {
        weight.hardStop();
        weight_travel = weight.position();
        if (weight_travel < cfg::WEIGHT_TRAVEL_MIN_STEPS || weight_travel > cfg::WEIGHT_TRAVEL_MAX_STEPS) {
          failHoming(F("travel between buttons out of range"));
          break;
        }
        weight.setLimits(cfg::WEIGHT_END_MARGIN_STEPS, weight_travel - cfg::WEIGHT_END_MARGIN_STEPS);
        weight.moveTo(weightCenter());
        home_state = HomeState::ToCenter;
      } else if (weight.position() > cfg::WEIGHT_TRAVEL_MAX_STEPS) {
        failHoming(F("button A never pressed"));
      } else {
        weight.setVelocity(cfg::WEIGHT_HOMING_SPEED);
      }
      break;

    case HomeState::ToCenter:
      if (weight.atTarget()) {
        home_state = HomeState::Ok;
        Serial.printf("[home] ok, travel=%d steps (nominal %d)\n", weight_travel,
                      cfg::WEIGHT_TRAVEL_NOMINAL_STEPS);
      }
      break;

    default:
      break;
  }
}

// After homing, a pressed button means the carriage lost steps: stop moving into it and re-reference.
void serviceWeightEndStops() {
  if (!weightHomed()) return;
  if (endstops.state == EndStop::B) {
    if (weight.speed() < 0.0f) weight.hardStop();
    weight.setPosition(0);
  } else if (endstops.state == EndStop::A) {
    if (weight.speed() > 0.0f) weight.hardStop();
    weight.setPosition(weight_travel);
  }
}

// ---------------------------------------------------------------- MPU6050

struct ImuState {
  float pitch_deg = 0.0f;
  float roll_deg = 0.0f;
  bool angle_valid = false;
  bool filter_initialized = false;
  bool initialized = false;
  uint32_t last_init_attempt_ms = 0;
  uint32_t last_read_ms = 0;
} imu_state;

constexpr uint8_t MPU6050_ADDR = 0x68;
constexpr uint8_t MPU6050_REG_PWR_MGMT_1 = 0x6B;
constexpr uint8_t MPU6050_REG_CONFIG = 0x1A;
constexpr uint8_t MPU6050_REG_ACCEL_XOUT_H = 0x3B;
constexpr float RAD_TO_DEG_F = 57.2957795f;

float normalizeSignedAngleDeg(float deg) {
  while (deg <= -180.0f) deg += 360.0f;
  while (deg > 180.0f) deg -= 360.0f;
  return deg;
}

bool writeMpuRegister(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(MPU6050_ADDR);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}

bool initMpu6050() {
  if (!writeMpuRegister(MPU6050_REG_PWR_MGMT_1, 0x00)) return false;
  delay(2);
  if (!writeMpuRegister(MPU6050_REG_CONFIG, cfg::MPU_DLPF_CFG & 0x07)) return false;
  delay(2);
  return true;
}

bool readMpu6050Attitude() {
  Wire.beginTransmission(MPU6050_ADDR);
  Wire.write(MPU6050_REG_ACCEL_XOUT_H);
  if (Wire.endTransmission(false) != 0) return false;

  constexpr uint8_t need = 6;
  if (Wire.requestFrom(static_cast<int>(MPU6050_ADDR), static_cast<int>(need), 1) != need) return false;
  const int16_t ax_raw = (static_cast<int16_t>(Wire.read()) << 8) | Wire.read();
  const int16_t ay_raw = (static_cast<int16_t>(Wire.read()) << 8) | Wire.read();
  const int16_t az_raw = (static_cast<int16_t>(Wire.read()) << 8) | Wire.read();

  const float ax = static_cast<float>(ax_raw);
  const float ay = static_cast<float>(ay_raw);
  const float az = static_cast<float>(az_raw);
  const float pitch_new = normalizeSignedAngleDeg(atan2f(-ax, az) * RAD_TO_DEG_F + cfg::PITCH_ZERO_OFFSET_DEG);
  const float roll_new = normalizeSignedAngleDeg(atan2f(ay, fabsf(az)) * RAD_TO_DEG_F + cfg::ROLL_ZERO_OFFSET_DEG);

  if (!imu_state.filter_initialized) {
    imu_state.pitch_deg = pitch_new;
    imu_state.roll_deg = roll_new;
    imu_state.filter_initialized = true;
  } else {
    const float a = constrain(cfg::IMU_FILTER_ALPHA, 0.0f, 1.0f);
    imu_state.pitch_deg =
        normalizeSignedAngleDeg(imu_state.pitch_deg + a * normalizeSignedAngleDeg(pitch_new - imu_state.pitch_deg));
    imu_state.roll_deg =
        normalizeSignedAngleDeg(imu_state.roll_deg + a * normalizeSignedAngleDeg(roll_new - imu_state.roll_deg));
  }
  imu_state.angle_valid = true;
  return true;
}

void serviceImu() {
  const uint32_t now_ms = millis();
  if (!imu_state.initialized) {
    // Don't keep slamming the bus if the chip isn't there.
    if (now_ms - imu_state.last_init_attempt_ms < 2000) return;
    imu_state.last_init_attempt_ms = now_ms;
    if (initMpu6050()) {
      imu_state.initialized = true;
      Serial.println(F("[imu] MPU6050 ready"));
    }
    return;
  }

  if (now_ms - imu_state.last_read_ms < cfg::IMU_READ_INTERVAL_MS) return;
  imu_state.last_read_ms = now_ms;
  if (!readMpu6050Attitude()) {
    Serial.println(F("[imu] read FAILED, will reinit"));
    imu_state.initialized = false;
    imu_state.angle_valid = false;
    imu_state.last_init_attempt_ms = now_ms;
    return;
  }

  static uint32_t last_print_ms = 0;
  if (cfg::SERIAL_ANGLE_INTERVAL_MS != 0 && now_ms - last_print_ms >= cfg::SERIAL_ANGLE_INTERVAL_MS) {
    last_print_ms = now_ms;
    Serial.printf("[imu] pitch=%d roll=%d\n", static_cast<int>(lroundf(imu_state.pitch_deg)),
                  static_cast<int>(lroundf(imu_state.roll_deg)));
  }
}

// ---------------------------------------------------------------- control

void resetRollPid() {
  g_roll_pid.reset();
  g_roll_limit_pid.reset();
}

float rollSetpointDeg() { return (static_cast<float>(cmd_steer) / 100.0f) * g_roll_setpoint_max_deg; }

// Limit PID: 0 = no reduction, up to `out_max` when the measured angle passes the threshold.
float limitReduction(PidState &pid, float e, float kp, float ki, float kd, float i_max, float out_max) {
  const float dt = pid.dt();
  if (e <= 0.0f) {
    pid.e_prev = e;
    pid.i *= 0.88f;
    if (pid.i < 1e-4f) pid.i = 0.0f;
    return 0.0f;
  }
  const float de = constrain((e - pid.e_prev) / dt, -400.0f, 400.0f);
  pid.e_prev = e;
  pid.i = constrain(pid.i + e * dt, 0.0f, i_max);
  return constrain(kp * e + ki * pid.i + kd * de, 0.0f, out_max);
}

float computeRollLimitReduction(float sp_deg) {
  if (!imu_state.angle_valid) return 0.0f;
  float e = 0.0f;
  const float r = imu_state.roll_deg;
  if (sp_deg > 0.5f && r > g_roll_limit_thresh_deg) {
    e = r - g_roll_limit_thresh_deg;
  } else if (sp_deg < -0.5f && r < -g_roll_limit_thresh_deg) {
    e = -g_roll_limit_thresh_deg - r;
  }
  return limitReduction(g_roll_limit_pid, e, g_roll_limit_kp, g_roll_limit_ki, g_roll_limit_kd,
                        cfg::ROLL_LIMIT_PID_I_MAX, cfg::ROLL_LIMIT_PID_OUT_MAX);
}

// PID on roll angle -> signed weight-shift speed command in [-PID_OUTPUT_MAX, PID_OUTPUT_MAX].
float computeRollPidOutput() {
  if (!imu_state.angle_valid || cmd_steer == 0) {
    resetRollPid();
    return 0.0f;
  }
  const float sp = rollSetpointDeg();
  const float e = normalizeSignedAngleDeg(sp - imu_state.roll_deg);
  const float dt = g_roll_pid.dt();
  const float de = constrain((e - g_roll_pid.e_prev) / dt, -400.0f, 400.0f);
  g_roll_pid.e_prev = e;
  g_roll_pid.i = constrain(g_roll_pid.i + e * dt, -cfg::PID_INTEGRAL_MAX, cfg::PID_INTEGRAL_MAX);

  float out = g_roll_kp * e + g_roll_ki * g_roll_pid.i + g_roll_kd * de;
  out = constrain(out, -cfg::PID_OUTPUT_MAX, cfg::PID_OUTPUT_MAX);
  out *= constrain(1.0f - computeRollLimitReduction(sp), 0.0f, 1.0f);
  return fabsf(out) < cfg::PID_OUTPUT_DEADBAND ? 0.0f : out;
}

// Drive command scaled by fb_max; when pitch passes ±threshold in the drive direction, a PID on the
// overshoot angle reduces it so the pendulum doesn't swing up too far.
float computeDriveCommand() {
  if (cmd_drive == 0) {
    g_fb_pitch_pid.reset();
    return 0.0f;
  }
  const float drive = static_cast<float>(cmd_drive);
  float e = 0.0f;
  if (imu_state.angle_valid) {
    const float p = imu_state.pitch_deg;
    if (drive > 0.0f && p < -g_pitch_limit_thresh_deg) {
      e = -g_pitch_limit_thresh_deg - p;
    } else if (drive < 0.0f && p > g_pitch_limit_thresh_deg) {
      e = p - g_pitch_limit_thresh_deg;
    }
  }
  const float reduction = limitReduction(g_fb_pitch_pid, e, g_pitch_limit_kp, g_pitch_limit_ki,
                                         g_pitch_limit_kd, cfg::FB_PITCH_LIMIT_PID_I_MAX,
                                         cfg::FB_PITCH_LIMIT_PID_OUT_MAX);
  const float fb_scale = constrain(static_cast<float>(g_fb_max_pct), 0.0f, 100.0f) * 0.01f;
  return constrain(drive * fb_scale * (1.0f - reduction), static_cast<float>(cfg::CMD_MIN),
                   static_cast<float>(cfg::CMD_MAX));
}

int32_t weightTargetFromSteer() {
  const int32_t steer = cfg::STEER_RIGHT_IS_PLUS_X ? cmd_steer : -cmd_steer;
  const int32_t half = weightCenter() - cfg::WEIGHT_END_MARGIN_STEPS;
  return weightCenter() + steer * half / 100;
}

int32_t armDegToSteps(float deg) { return static_cast<int32_t>(lroundf(deg * cfg::ARM_STEPS_PER_DEG)); }
float armStepsToDeg(int32_t steps) { return static_cast<float>(steps) / cfg::ARM_STEPS_PER_DEG; }

void serviceControl() {
  static uint32_t last_ms = 0;
  const uint32_t now = millis();
  if (now - last_ms < cfg::CONTROL_INTERVAL_MS) return;
  last_ms = now;

  if (cfg::CONTROL_TIMEOUT_MS != 0 && now - last_control_cmd_ms > cfg::CONTROL_TIMEOUT_MS) {
    cmd_drive = 0;
    cmd_steer = 0;
  }

  main_motor.setVelocity(computeDriveCommand() / 100.0f * cfg::MAIN_MAX_SPEED);

  if (weightHomed()) {
    if (g_roll_pid_enabled) {
      weight.setVelocity(cfg::ROLL_PID_SIGN * computeRollPidOutput() / cfg::PID_OUTPUT_MAX * cfg::WEIGHT_MAX_SPEED);
    } else {
      weight.moveTo(weightTargetFromSteer());
    }
  }

  arm_z.moveTo(armDegToSteps(arm_z_target_deg));
  arm_a.moveTo(armDegToSteps(arm_a_target_deg));
}

void updateSteppers() {
  static uint32_t last_us = micros();
  const uint32_t now = micros();
  const float dt = fminf(static_cast<float>(now - last_us) * 1e-6f, 0.05f);
  last_us = now;
  main_motor.update(dt);
  weight.update(dt);
  arm_z.update(dt);
  arm_a.update(dt);
}

void stopAll() {
  cmd_drive = 0;
  cmd_steer = 0;
  main_motor.stop();
  arm_z_target_deg = armStepsToDeg(arm_z.position());
  arm_a_target_deg = armStepsToDeg(arm_a.position());
  if (homingActive()) {
    weight.hardStop();
    home_state = HomeState::Idle;
  }
  g_fb_pitch_pid.reset();
  resetRollPid();
}

// ---------------------------------------------------------------- HTTP

String makeStatusJson() {
  String j = "{";
  j += "\"drive\":";       j += cmd_drive;
  j += ",\"steer\":";      j += cmd_steer;
  j += ",\"mainSpeed\":";  j += static_cast<int>(lroundf(main_motor.speed()));
  j += ",\"homeState\":\""; j += homeStateName(); j += '"';
  j += ",\"homed\":";      j += weightHomed() ? "true" : "false";
  j += ",\"travel\":";     j += weight_travel;
  j += ",\"weightPos\":";  j += weightHomed() ? weight.position() - weightCenter() : 0;
  j += ",\"endstop\":\"";  j += endStopName(endstops.state); j += '"';
  j += ",\"inputs\":{\"a0\":"; j += endstops.a0; j += '}';
  j += ",\"armZ\":";       j += String(armStepsToDeg(arm_z.position()), 1);
  j += ",\"armA\":";       j += String(armStepsToDeg(arm_a.position()), 1);
  j += ",\"armZTarget\":"; j += String(arm_z_target_deg, 1);
  j += ",\"armATarget\":"; j += String(arm_a_target_deg, 1);
  j += ",\"armLimit\":";   j += String(cfg::ARM_ANGLE_LIMIT_DEG, 0);
  j += ",\"angleValid\":"; j += imu_state.angle_valid ? "true" : "false";
  j += ",\"pitchDeg\":";   j += static_cast<int>(lroundf(imu_state.pitch_deg));
  j += ",\"rollDeg\":";    j += static_cast<int>(lroundf(imu_state.roll_deg));
  j += ",\"plKp\":";       j += String(g_pitch_limit_kp, 5);
  j += ",\"plKi\":";       j += String(g_pitch_limit_ki, 5);
  j += ",\"plKd\":";       j += String(g_pitch_limit_kd, 5);
  j += ",\"plTh\":";       j += String(g_pitch_limit_thresh_deg, 2);
  j += ",\"fbMax\":";      j += g_fb_max_pct;
  j += ",\"rollPidEn\":";  j += g_roll_pid_enabled ? "true" : "false";
  j += ",\"rollKp\":";     j += String(g_roll_kp, 5);
  j += ",\"rollKi\":";     j += String(g_roll_ki, 5);
  j += ",\"rollKd\":";     j += String(g_roll_kd, 5);
  j += ",\"rollSpMax\":";  j += String(g_roll_setpoint_max_deg, 2);
  j += ",\"rollTh\":";     j += String(g_roll_limit_thresh_deg, 2);
  j += ",\"rollSp\":";     j += String(rollSetpointDeg(), 2);
  j += ",\"rlKp\":";       j += String(g_roll_limit_kp, 5);
  j += ",\"rlKi\":";       j += String(g_roll_limit_ki, 5);
  j += ",\"rlKd\":";       j += String(g_roll_limit_kd, 5);
  j += "}";
  return j;
}

void sendStatus() { server.send(200, "application/json", makeStatusJson()); }

float argFloat(const char *name, float lo, float hi, float fallback) {
  return server.hasArg(name) ? constrain(server.arg(name).toFloat(), lo, hi) : fallback;
}

void handleControl() {
  if (server.hasArg("drive")) cmd_drive = constrain(server.arg("drive").toInt(), cfg::CMD_MIN, cfg::CMD_MAX);
  if (server.hasArg("steer")) cmd_steer = constrain(server.arg("steer").toInt(), cfg::CMD_MIN, cfg::CMD_MAX);
  last_control_cmd_ms = millis();
  sendStatus();
}

// ?z=<deg>&a=<deg> sets absolute arm targets; ?zero=1 makes the current arm positions 0°.
void handleArms() {
  if (server.arg("zero") == "1") {
    arm_z.setPosition(0);
    arm_a.setPosition(0);
    arm_z_target_deg = 0.0f;
    arm_a_target_deg = 0.0f;
  }
  const float lim = cfg::ARM_ANGLE_LIMIT_DEG;
  arm_z_target_deg = argFloat("z", -lim, lim, arm_z_target_deg);
  arm_a_target_deg = argFloat("a", -lim, lim, arm_a_target_deg);
  sendStatus();
}

void handleHome() {
  startHoming();
  sendStatus();
}

void handleStop() {
  stopAll();
  sendStatus();
}

void handlePitchLimit() {
  if (server.method() == HTTP_POST) {
    g_pitch_limit_kp = argFloat("kp", 0.0f, 5.0f, g_pitch_limit_kp);
    g_pitch_limit_ki = argFloat("ki", 0.0f, 2.0f, g_pitch_limit_ki);
    g_pitch_limit_kd = argFloat("kd", 0.0f, 2.0f, g_pitch_limit_kd);
    g_pitch_limit_thresh_deg = argFloat("th", 30.0f, 150.0f, g_pitch_limit_thresh_deg);
    if (server.hasArg("fbMax")) g_fb_max_pct = constrain(server.arg("fbMax").toInt(), 0, 100);
    g_fb_pitch_pid.reset();
  }
  sendStatus();
}

void handleRollPid() {
  if (server.method() == HTTP_POST) {
    if (server.hasArg("en")) g_roll_pid_enabled = server.arg("en").toInt() != 0;
    g_roll_kp = argFloat("kp", 0.0f, 50.0f, g_roll_kp);
    g_roll_ki = argFloat("ki", 0.0f, 10.0f, g_roll_ki);
    g_roll_kd = argFloat("kd", 0.0f, 10.0f, g_roll_kd);
    g_roll_setpoint_max_deg = argFloat("spMax", 5.0f, 90.0f, g_roll_setpoint_max_deg);
    g_roll_limit_thresh_deg = argFloat("rTh", 5.0f, 90.0f, g_roll_limit_thresh_deg);
    g_roll_limit_kp = argFloat("rlKp", 0.0f, 5.0f, g_roll_limit_kp);
    g_roll_limit_ki = argFloat("rlKi", 0.0f, 2.0f, g_roll_limit_ki);
    g_roll_limit_kd = argFloat("rlKd", 0.0f, 2.0f, g_roll_limit_kd);
    resetRollPid();
  }
  sendStatus();
}

void setupRoutes() {
  server.on("/", HTTP_GET, []() {
    server.sendHeader("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0");
    server.send_P(200, "text/html", INDEX_HTML);
  });
  server.on("/api/status", HTTP_GET, sendStatus);
  server.on("/api/control", HTTP_ANY, handleControl);
  server.on("/api/arms", HTTP_ANY, handleArms);
  server.on("/api/home", HTTP_ANY, handleHome);
  server.on("/api/stop", HTTP_ANY, handleStop);
  server.on("/api/pitch-limit", HTTP_ANY, handlePitchLimit);
  server.on("/api/roll-pid", HTTP_ANY, handleRollPid);
  server.onNotFound([]() { server.send(404, "application/json", "{\"error\":\"not_found\"}"); });
}

// ---------------------------------------------------------------- setup / loop

void scanI2c() {
  uint8_t found = 0;
  for (uint8_t addr = 1; addr < 127; ++addr) {
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() == 0) {
      Serial.printf("[i2c] device at 0x%02X\n", addr);
      found++;
    }
    yield();
  }
  Serial.printf("[i2c] scan done, %u device(s)\n", found);
}

void setup() {
  Serial.begin(cfg::SERIAL_BAUD, SERIAL_8N1, SERIAL_TX_ONLY);
  delay(100);

  main_motor.begin();
  weight.begin();
  arm_z.begin();
  arm_a.begin();
  stepper_timer::start({&main_motor, &weight, &arm_z, &arm_a});

  Wire.begin(cfg::PIN_I2C_SDA, cfg::PIN_I2C_SCL);
  Wire.setClock(cfg::I2C_CLOCK_HZ);
  Wire.setClockStretchLimit(1000);
  scanI2c();
  imu_state.last_init_attempt_ms = millis();
  if (initMpu6050()) {
    imu_state.initialized = true;
    Serial.println(F("[imu] MPU6050 ready"));
  } else {
    Serial.println(F("[imu] MPU6050 init failed (will retry, check wiring)"));
  }

  WiFi.persistent(false);
  WiFi.mode(WIFI_AP);
  if (WiFi.softAP(cfg::AP_SSID)) {
    Serial.printf("[wifi] AP \"%s\" at http://%s\n", cfg::AP_SSID, WiFi.softAPIP().toString().c_str());
  } else {
    Serial.println(F("[wifi] AP start FAILED"));
  }
  setupRoutes();
  server.begin();

  sampleEndStops();
  if (cfg::HOME_ON_STARTUP) startHoming();
}

void loop() {
  server.handleClient();
  serviceEndStops();
  serviceImu();
  serviceHoming();
  serviceWeightEndStops();
  serviceControl();
  updateSteppers();

  static uint32_t clients_ms = 0;
  static uint8_t last_clients = 0xFF;
  if (millis() - clients_ms >= 1000) {
    clients_ms = millis();
    const uint8_t n = WiFi.softAPgetStationNum();
    if (n != last_clients) {
      if (last_clients != 0xFF) Serial.printf("[wifi] clients: %u\n", n);
      last_clients = n;
    }
  }
}
