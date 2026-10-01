#include <Arduino.h>
#include <ESP8266WebServer.h>
#include <ESP8266WiFi.h>
#include <Wire.h>
#include <math.h>

#include "config.h"
#include "motor_control.h"
#include "index_html.h"

StepDirMotor stepper_x(cfg::PIN_STEPPER_STEP, cfg::PIN_STEPPER_DIR);
Bts7960Motor fb_motor(cfg::PIN_BTS7960_RPWM, cfg::PIN_BTS7960_LPWM);
ESP8266WebServer server(80);

int16_t cmd_step = 0;
int16_t cmd_lr = 0;

// Tunable from /api/pitch-limit (defaults in config.h). Reduce forward/back drive when pitch passes ±threshold.
float g_pitch_limit_kp = cfg::FB_PITCH_LIMIT_PID_KP_DEFAULT;
float g_pitch_limit_ki = cfg::FB_PITCH_LIMIT_PID_KI_DEFAULT;
float g_pitch_limit_kd = cfg::FB_PITCH_LIMIT_PID_KD_DEFAULT;
float g_pitch_limit_thresh_deg = cfg::FB_PITCH_LIMIT_DEG_DEFAULT;
int16_t g_fb_max_pct = cfg::FB_MAX_SPEED_DEFAULT_PERCENT;

struct FbPitchLimitPid {
  float i = 0.0f;
  float e_prev = 0.0f;
  uint32_t last_ms = 0;
} g_fb_pitch_pid;

bool g_roll_pid_enabled = cfg::ROLL_PID_DEFAULT_ENABLED;
float g_roll_kp = cfg::PID_KP_DEFAULT;
float g_roll_ki = cfg::PID_KI_DEFAULT;
float g_roll_kd = cfg::PID_KD_DEFAULT;
float g_roll_setpoint_max_deg = cfg::ROLL_SETPOINT_MAX_DEG;
float g_roll_limit_thresh_deg = cfg::ROLL_LIMIT_THRESH_DEG_DEFAULT;
float g_roll_limit_kp = cfg::ROLL_LIMIT_PID_KP_DEFAULT;
float g_roll_limit_ki = cfg::ROLL_LIMIT_PID_KI_DEFAULT;
float g_roll_limit_kd = cfg::ROLL_LIMIT_PID_KD_DEFAULT;

struct RollPid {
  float i = 0.0f;
  float e_prev = 0.0f;
  uint32_t last_ms = 0;
} g_roll_pid;

struct RollLimitPid {
  float i = 0.0f;
  float e_prev = 0.0f;
  uint32_t last_ms = 0;
} g_roll_limit_pid;

float g_roll_pid_pulse_accum = 0.0f;

bool calibrating = false;
bool step_position_calibrated = false;
uint32_t step_travel_total_steps = 0;
int32_t step_position_steps = 0;  // 0 = calibrated center; +right, -left
int32_t step_target_steps = 0;
uint32_t last_calib_total = 0;
uint32_t last_calib_center = 0;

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

bool readMpu6050Attitude();

bool initMpu6050() {
  Wire.beginTransmission(MPU6050_ADDR);
  Wire.write(MPU6050_REG_PWR_MGMT_1);
  Wire.write(0x00);
  if (Wire.endTransmission() != 0) {
    return false;
  }
  delay(2);

  Wire.beginTransmission(MPU6050_ADDR);
  Wire.write(MPU6050_REG_CONFIG);
  Wire.write(cfg::MPU_DLPF_CFG & 0x07);
  if (Wire.endTransmission() != 0) {
    return false;
  }
  delay(2);
  return true;
}

void serviceImu() {
  const uint32_t now_ms = millis();
  static uint32_t last_print_ms = 0;
  static bool last_print_was_init_fail = false;

  if (!imu_state.initialized) {
    // Don't keep slamming the bus if the chip isn't there — retry every 2 s.
    if (now_ms - imu_state.last_init_attempt_ms < 2000 && imu_state.last_init_attempt_ms != 0) {
      // Periodic console print so the user sees the IMU is offline.
      if (now_ms - last_print_ms >= 500) {
        last_print_ms = now_ms;
        Serial.println(F("[imu] not initialized (retry pending)"));
        last_print_was_init_fail = true;
      }
      return;
    }
    imu_state.last_init_attempt_ms = now_ms;
    if (initMpu6050()) {
      imu_state.initialized = true;
      Serial.println(F("[imu] MPU6050 ready"));
    } else {
      Serial.println(F("[imu] init attempt FAILED"));
    }
    return;
  }

  if (now_ms - imu_state.last_read_ms < 20) {
    // Still print roll/pitch on a slower cadence even between reads.
    if (now_ms - last_print_ms >= 200) {
      last_print_ms = now_ms;
      if (imu_state.angle_valid) {
        Serial.print(F("[imu] pitch="));
        Serial.print(static_cast<int>(lroundf(imu_state.pitch_deg)));
        Serial.print(F(" roll="));
        Serial.println(static_cast<int>(lroundf(imu_state.roll_deg)));
      } else {
        Serial.println(F("[imu] no valid angle yet"));
      }
      last_print_was_init_fail = false;
    }
    return;
  }
  imu_state.last_read_ms = now_ms;
  if (!readMpu6050Attitude()) {
    Serial.println(F("[imu] read FAILED, will reinit"));
    imu_state.initialized = false;
    imu_state.angle_valid = false;
    imu_state.last_init_attempt_ms = now_ms;
    return;
  }

  if (now_ms - last_print_ms >= 200) {
    last_print_ms = now_ms;
    Serial.print(F("[imu] pitch="));
    Serial.print(static_cast<int>(lroundf(imu_state.pitch_deg)));
    Serial.print(F(" roll="));
    Serial.println(static_cast<int>(lroundf(imu_state.roll_deg)));
    last_print_was_init_fail = false;
  }
  (void)last_print_was_init_fail;
}

bool readMpu6050Attitude() {
  Wire.beginTransmission(MPU6050_ADDR);
  Wire.write(MPU6050_REG_ACCEL_XOUT_H);
  if (Wire.endTransmission(false) != 0) {
    imu_state.angle_valid = false;
    return false;
  }
  constexpr uint8_t need = 14;
  const uint8_t got =
      Wire.requestFrom(static_cast<int>(MPU6050_ADDR), static_cast<int>(need), static_cast<int>(true));
  if (got != need) {
    imu_state.angle_valid = false;
    return false;
  }

  const int16_t ax_raw = (static_cast<int16_t>(Wire.read()) << 8) | Wire.read();
  const int16_t ay_raw = (static_cast<int16_t>(Wire.read()) << 8) | Wire.read();
  const int16_t az_raw = (static_cast<int16_t>(Wire.read()) << 8) | Wire.read();
  (void)Wire.read();
  (void)Wire.read();
  (void)Wire.read();
  (void)Wire.read();
  (void)Wire.read();
  (void)Wire.read();
  (void)Wire.read();
  (void)Wire.read();
  (void)Wire.read();
  (void)Wire.read();

  const float ax = static_cast<float>(ax_raw);
  const float ay = static_cast<float>(ay_raw);
  const float az = static_cast<float>(az_raw);

  const float pitch_acc = atan2f(-ax, az) * RAD_TO_DEG_F;
  const float roll_acc = atan2f(ay, fabsf(az)) * RAD_TO_DEG_F;

  const float pitch_new = normalizeSignedAngleDeg(pitch_acc + cfg::PITCH_ZERO_OFFSET_DEG);
  const float roll_new = normalizeSignedAngleDeg(roll_acc + cfg::ROLL_ZERO_OFFSET_DEG);

  if (!imu_state.filter_initialized) {
    imu_state.pitch_deg = pitch_new;
    imu_state.roll_deg = roll_new;
    imu_state.filter_initialized = true;
  } else {
    const float a = constrain(cfg::IMU_FILTER_ALPHA, 0.0f, 1.0f);
    const float dpitch = normalizeSignedAngleDeg(pitch_new - imu_state.pitch_deg);
    const float droll = normalizeSignedAngleDeg(roll_new - imu_state.roll_deg);
    imu_state.pitch_deg = normalizeSignedAngleDeg(imu_state.pitch_deg + a * dpitch);
    imu_state.roll_deg = normalizeSignedAngleDeg(imu_state.roll_deg + a * droll);
  }
  imu_state.angle_valid = true;
  return true;
}

bool limitTriggered() {
  const int v = digitalRead(cfg::PIN_LIMIT_SENSE);
  return cfg::LIMIT_SENSE_ACTIVE_LOW ? (v == LOW) : (v == HIGH);
}

static void configureLimitPin() {
  if (cfg::PIN_LIMIT_SENSE == 16) {
    pinMode(cfg::PIN_LIMIT_SENSE, cfg::LIMIT_SENSE_ACTIVE_LOW ? INPUT : INPUT_PULLDOWN_16);
  } else {
    pinMode(cfg::PIN_LIMIT_SENSE, cfg::LIMIT_SENSE_ACTIVE_LOW ? INPUT_PULLUP : INPUT);
  }
}

void resetFbPitchPid() {
  g_fb_pitch_pid.i = 0.0f;
  g_fb_pitch_pid.e_prev = 0.0f;
  g_fb_pitch_pid.last_ms = 0;
}

void resetRollPid() {
  g_roll_pid.i = 0.0f;
  g_roll_pid.e_prev = 0.0f;
  g_roll_pid.last_ms = 0;
  g_roll_limit_pid.i = 0.0f;
  g_roll_limit_pid.e_prev = 0.0f;
  g_roll_limit_pid.last_ms = 0;
  g_roll_pid_pulse_accum = 0.0f;
}

void stopAllMotors() {
  cmd_step = 0;
  cmd_lr = 0;
  step_target_steps = step_position_steps;
  stepper_x.stop();
  resetFbPitchPid();
  resetRollPid();
  fb_motor.stop();
}

float rollSetpointDeg() {
  return (static_cast<float>(cmd_step) / 100.0f) * g_roll_setpoint_max_deg;
}

float computeRollLimitReduction(float sp_deg) {
  if (!imu_state.angle_valid) {
    return 0.0f;
  }

  float e = 0.0f;
  const float r = imu_state.roll_deg;
  if (sp_deg > 0.5f && r > g_roll_limit_thresh_deg) {
    e = r - g_roll_limit_thresh_deg;
  } else if (sp_deg < -0.5f && r < -g_roll_limit_thresh_deg) {
    e = g_roll_limit_thresh_deg - r;
  }

  const uint32_t now = millis();
  float dt = 0.02f;
  if (g_roll_limit_pid.last_ms != 0) {
    const uint32_t d = now - g_roll_limit_pid.last_ms;
    dt = static_cast<float>(d) * 0.001f;
    if (dt < 0.001f) {
      dt = 0.001f;
    }
    if (dt > 0.25f) {
      dt = 0.02f;
    }
  }
  g_roll_limit_pid.last_ms = now;

  float reduction = 0.0f;
  if (e > 0.0f) {
    float de = (e - g_roll_limit_pid.e_prev) / dt;
    de = constrain(de, -400.0f, 400.0f);
    g_roll_limit_pid.e_prev = e;
    g_roll_limit_pid.i += e * dt;
    g_roll_limit_pid.i = constrain(g_roll_limit_pid.i, 0.0f, cfg::ROLL_LIMIT_PID_I_MAX);
    reduction = g_roll_limit_kp * e + g_roll_limit_ki * g_roll_limit_pid.i + g_roll_limit_kd * de;
    reduction = constrain(reduction, 0.0f, cfg::ROLL_LIMIT_PID_OUT_MAX);
  } else {
    g_roll_limit_pid.e_prev = e;
    g_roll_limit_pid.i *= 0.88f;
    if (g_roll_limit_pid.i < 1e-4f) {
      g_roll_limit_pid.i = 0.0f;
    }
  }
  return reduction;
}

// PID on roll angle -> signed step rate command in [-PID_OUTPUT_MAX, PID_OUTPUT_MAX].
float computeRollPidOutput() {
  if (!imu_state.angle_valid) {
    resetRollPid();
    return 0.0f;
  }

  const float sp = rollSetpointDeg();
  if (cmd_step == 0) {
    resetRollPid();
    return 0.0f;
  }

  float e = normalizeSignedAngleDeg(sp - imu_state.roll_deg);

  const uint32_t now = millis();
  float dt = 0.02f;
  if (g_roll_pid.last_ms != 0) {
    const uint32_t d = now - g_roll_pid.last_ms;
    dt = static_cast<float>(d) * 0.001f;
    if (dt < 0.001f) {
      dt = 0.001f;
    }
    if (dt > 0.25f) {
      dt = 0.02f;
    }
  }
  g_roll_pid.last_ms = now;

  float de = (e - g_roll_pid.e_prev) / dt;
  de = constrain(de, -400.0f, 400.0f);
  g_roll_pid.e_prev = e;
  g_roll_pid.i += e * dt;
  g_roll_pid.i = constrain(g_roll_pid.i, -cfg::PID_INTEGRAL_MAX, cfg::PID_INTEGRAL_MAX);

  float out = g_roll_kp * e + g_roll_ki * g_roll_pid.i + g_roll_kd * de;
  out = constrain(out, -cfg::PID_OUTPUT_MAX, cfg::PID_OUTPUT_MAX);

  const float reduction = computeRollLimitReduction(sp);
  out *= constrain(1.0f - reduction, 0.0f, 1.0f);
  return out;
}

static bool pulseStepperOne(bool move_right) {
  const int32_t half = static_cast<int32_t>(step_travel_total_steps / 2);
  if (limitTriggered()) {
    if (move_right && step_position_steps >= half - 1) {
      step_position_steps = half;
      return false;
    }
    if (!move_right && step_position_steps <= -half + 1) {
      step_position_steps = -half;
      return false;
    }
  }
  stepper_x.setDirection(move_right);
  if (stepper_x.pulseOnceBlocking(cfg::STEPPER_UI_FIXED_HALF_PERIOD_US, false)) {
    step_position_steps += move_right ? 1 : -1;
    if (step_position_steps > half)  step_position_steps = half;
    if (step_position_steps < -half) step_position_steps = -half;
    return true;
  }
  return false;
}

void serviceRollControl() {
  if (!g_roll_pid_enabled || calibrating || !step_position_calibrated) {
    return;
  }

  const float pid_out = computeRollPidOutput();
  if (fabsf(pid_out) < cfg::PID_OUTPUT_DEADBAND) {
    g_roll_pid_pulse_accum = 0.0f;
    return;
  }

  g_roll_pid_pulse_accum += fabsf(pid_out) * (1.0f / cfg::PID_OUTPUT_MAX);
  const uint8_t max_pulses = 4;
  uint8_t n = 0;
  while (g_roll_pid_pulse_accum >= 1.0f && n < max_pulses) {
    const bool move_right = pid_out > 0.0f;
    if (!pulseStepperOne(move_right)) {
      break;
    }
    g_roll_pid_pulse_accum -= 1.0f;
    n++;
  }
}

// Forward/back (cmd_lr): scale by fb_max; when pitch past ±threshold in the drive direction,
// PID on overshoot angle reduces command so the ball eases off near vertical.
int16_t computeFbMotorCommand() {
  if (cmd_lr == 0) {
    resetFbPitchPid();
    return 0;
  }

  const float fb_scale = constrain(static_cast<float>(g_fb_max_pct), 0.0f, 100.0f) * 0.01f;
  const float lr_f = static_cast<float>(cmd_lr);

  float e = 0.0f;
  if (imu_state.angle_valid) {
    const float p = imu_state.pitch_deg;
    // Forward (lr>0): pitch runs ~0° toward −90°; limit when past −threshold.
    // Backward (lr<0): mirror ~0° toward +90°; limit when past +threshold.
    if (lr_f > 0.0f && p < -g_pitch_limit_thresh_deg) {
      e = -g_pitch_limit_thresh_deg - p;
    } else if (lr_f < 0.0f && p > g_pitch_limit_thresh_deg) {
      e = p - g_pitch_limit_thresh_deg;
    }
  }

  const uint32_t now = millis();
  float dt = 0.02f;
  if (g_fb_pitch_pid.last_ms != 0) {
    const uint32_t d = now - g_fb_pitch_pid.last_ms;
    dt = static_cast<float>(d) * 0.001f;
    if (dt < 0.001f) {
      dt = 0.001f;
    }
    if (dt > 0.25f) {
      dt = 0.02f;
    }
  }
  g_fb_pitch_pid.last_ms = now;

  float reduction = 0.0f;
  if (e > 0.0f) {
    float de = (e - g_fb_pitch_pid.e_prev) / dt;
    de = constrain(de, -400.0f, 400.0f);
    g_fb_pitch_pid.e_prev = e;
    g_fb_pitch_pid.i += e * dt;
    g_fb_pitch_pid.i = constrain(g_fb_pitch_pid.i, 0.0f, cfg::FB_PITCH_LIMIT_PID_I_MAX);
    reduction = g_pitch_limit_kp * e + g_pitch_limit_ki * g_fb_pitch_pid.i + g_pitch_limit_kd * de;
    reduction = constrain(reduction, 0.0f, cfg::FB_PITCH_LIMIT_PID_OUT_MAX);
  } else {
    g_fb_pitch_pid.e_prev = e;
    g_fb_pitch_pid.i *= 0.88f;
    if (g_fb_pitch_pid.i < 1e-4f) {
      g_fb_pitch_pid.i = 0.0f;
    }
  }

  const float scale = constrain(1.0f - reduction, 0.0f, 1.0f);
  const float out = lr_f * fb_scale * scale;
  return static_cast<int16_t>(
      lroundf(constrain(out, static_cast<float>(cfg::CMD_MIN), static_cast<float>(cfg::CMD_MAX))));
}

void serviceFbMotor() { fb_motor.setCommand(computeFbMotorCommand()); }

// Joystick X (-100..100) -> position target as percent of calibrated half-travel.
// Stepper rests once it reaches that position.
void applyStepperFromCmd() {
  if (calibrating || !step_position_calibrated) {
    step_target_steps = step_position_steps;
    return;
  }
  const int32_t half = static_cast<int32_t>(step_travel_total_steps / 2);
  int32_t t = (static_cast<int32_t>(cmd_step) * half) / 100;
  if (t > half)  t = half;
  if (t < -half) t = -half;
  step_target_steps = t;
}

// Drive one pulse per call toward the target. Non-blocking from the user's perspective,
// but each call costs ~2 * half-period µs.
void servicePositionControl() {
  if (calibrating || !step_position_calibrated) {
    return;
  }
  if (step_position_steps == step_target_steps) {
    return;
  }
  const bool move_right = step_target_steps > step_position_steps;
  const int32_t half = static_cast<int32_t>(step_travel_total_steps / 2);

  if (limitTriggered()) {
    // Single shared limit line: trust position to know which end fired.
    if (move_right && step_position_steps >= half - 1) {
      step_position_steps = half;
      step_target_steps = half;
      return;
    }
    if (!move_right && step_position_steps <= -half + 1) {
      step_position_steps = -half;
      step_target_steps = -half;
      return;
    }
  }

  stepper_x.setDirection(move_right);
  if (stepper_x.pulseOnceBlocking(cfg::STEPPER_UI_FIXED_HALF_PERIOD_US, false)) {
    step_position_steps += move_right ? 1 : -1;
    if (step_position_steps > half)  step_position_steps = half;
    if (step_position_steps < -half) step_position_steps = -half;
  }
}

// Blocking calibration with yield() + server.handleClient() interleaved so the WiFi/HTTP
// stack stays alive while the motor sweeps. Total time ~1 s for typical travel.
static bool pulseStep() {
  if (!stepper_x.pulseOnceBlocking(cfg::CALIBRATE_HALF_PERIOD_US, false)) {
    return false;
  }
  yield();
  return true;
}

static bool moveAwayFromLimit() {
  if (!limitTriggered()) {
    return true;
  }
  // 1R, 2L, 3R, ... pattern until released.
  for (uint32_t k = 1; k < 200 && limitTriggered(); ++k) {
    const bool go_right = (k % 2u) == 1u;
    stepper_x.setDirection(go_right);
    for (uint32_t i = 0; i < k && limitTriggered(); ++i) {
      if (!pulseStep()) return false;
      server.handleClient();
    }
    if (!limitTriggered()) {
      return true;
    }
  }
  return !limitTriggered();
}

static bool moveUntilLimit(bool right, uint32_t max_steps, uint32_t* counted) {
  stepper_x.setDirection(right);
  uint32_t n = 0;
  while (n < max_steps && !limitTriggered()) {
    if (!pulseStep()) return false;
    n++;
    if ((n & 0x1F) == 0) server.handleClient();
  }
  if (counted) *counted = n;
  return limitTriggered();
}

static bool moveSteps(bool right, uint32_t steps) {
  stepper_x.setDirection(right);
  for (uint32_t i = 0; i < steps; ++i) {
    if (!pulseStep()) return false;
    if ((i & 0x1F) == 0) server.handleClient();
  }
  return true;
}

bool calibrateStepper(uint32_t* total_out, uint32_t* center_out) {
  calibrating = true;
  stopAllMotors();
  delay(50);

  if (!moveAwayFromLimit()) {
    calibrating = false;
    return false;
  }

  uint32_t to_first = 0;
  if (!moveUntilLimit(false, cfg::CALIBRATE_MAX_STEPS_TO_SWITCH, &to_first)) {
    calibrating = false;
    return false;
  }

  // Walk off the limit, then count travel until the other limit fires.
  stepper_x.setDirection(true);
  uint32_t guard = 0;
  while (limitTriggered()) {
    if (!pulseStep()) { calibrating = false; return false; }
    if (++guard > cfg::CALIBRATE_MAX_STEPS_TO_SWITCH) { calibrating = false; return false; }
  }

  uint32_t span = 0;
  while (!limitTriggered()) {
    if (!pulseStep()) { calibrating = false; return false; }
    if (++span > cfg::CALIBRATE_MAX_STEPS_TO_SWITCH) { calibrating = false; return false; }
    if ((span & 0x1F) == 0) server.handleClient();
  }

  const uint32_t half = span / 2;
  if (!moveSteps(false, half)) {
    calibrating = false;
    return false;
  }

  stepper_x.stop();
  step_travel_total_steps = span;
  step_position_steps = 0;
  step_target_steps = 0;
  cmd_step = 0;
  step_position_calibrated = true;
  if (total_out)  *total_out  = span;
  if (center_out) *center_out = half;
  calibrating = false;
  return true;
}

String makeStatusJson() {
  String j = "{";
  j += "\"step\":";       j += cmd_step;
  j += ",\"lr\":";        j += cmd_lr;
  j += ",\"calibrating\":"; j += (calibrating ? "true" : "false");
  j += ",\"calibrated\":";  j += (step_position_calibrated ? "true" : "false");
  j += ",\"totalSteps\":";  j += step_travel_total_steps;
  j += ",\"stepPos\":";     j += step_position_steps;
  j += ",\"stepTarget\":";  j += step_target_steps;
  j += ",\"angleValid\":";  j += (imu_state.angle_valid ? "true" : "false");
  j += ",\"pitchDeg\":";    j += static_cast<int>(lroundf(imu_state.pitch_deg));
  j += ",\"rollDeg\":";     j += static_cast<int>(lroundf(imu_state.roll_deg));
  j += ",\"plKp\":";        j += String(g_pitch_limit_kp, 5);
  j += ",\"plKi\":";        j += String(g_pitch_limit_ki, 5);
  j += ",\"plKd\":";        j += String(g_pitch_limit_kd, 5);
  j += ",\"plTh\":";        j += String(g_pitch_limit_thresh_deg, 2);
  j += ",\"fbMax\":";       j += g_fb_max_pct;
  j += ",\"rollPidEn\":";   j += (g_roll_pid_enabled ? "true" : "false");
  j += ",\"rollKp\":";      j += String(g_roll_kp, 5);
  j += ",\"rollKi\":";      j += String(g_roll_ki, 5);
  j += ",\"rollKd\":";      j += String(g_roll_kd, 5);
  j += ",\"rollSpMax\":";   j += String(g_roll_setpoint_max_deg, 2);
  j += ",\"rollTh\":";      j += String(g_roll_limit_thresh_deg, 2);
  j += ",\"rollSp\":";      j += String(rollSetpointDeg(), 2);
  j += ",\"rlKp\":";        j += String(g_roll_limit_kp, 5);
  j += ",\"rlKi\":";        j += String(g_roll_limit_ki, 5);
  j += ",\"rlKd\":";        j += String(g_roll_limit_kd, 5);
  j += "}";
  return j;
}

String makePitchLimitJson() {
  String j = "{\"plKp\":";
  j += String(g_pitch_limit_kp, 5);
  j += ",\"plKi\":";
  j += String(g_pitch_limit_ki, 5);
  j += ",\"plKd\":";
  j += String(g_pitch_limit_kd, 5);
  j += ",\"plTh\":";
  j += String(g_pitch_limit_thresh_deg, 2);
  j += ",\"fbMax\":";
  j += g_fb_max_pct;
  j += "}";
  return j;
}

String makeRollPidJson() {
  String j = "{\"rollPidEn\":";
  j += (g_roll_pid_enabled ? "true" : "false");
  j += ",\"rollKp\":";
  j += String(g_roll_kp, 5);
  j += ",\"rollKi\":";
  j += String(g_roll_ki, 5);
  j += ",\"rollKd\":";
  j += String(g_roll_kd, 5);
  j += ",\"rollSpMax\":";
  j += String(g_roll_setpoint_max_deg, 2);
  j += ",\"rollTh\":";
  j += String(g_roll_limit_thresh_deg, 2);
  j += ",\"rlKp\":";
  j += String(g_roll_limit_kp, 5);
  j += ",\"rlKi\":";
  j += String(g_roll_limit_ki, 5);
  j += ",\"rlKd\":";
  j += String(g_roll_limit_kd, 5);
  j += "}";
  return j;
}

void handleRollPid() {
  if (server.method() == HTTP_POST) {
    if (server.hasArg("en")) {
      g_roll_pid_enabled = (server.arg("en").toInt() != 0);
    }
    if (server.hasArg("kp")) {
      g_roll_kp = constrain(server.arg("kp").toFloat(), 0.0f, 50.0f);
    }
    if (server.hasArg("ki")) {
      g_roll_ki = constrain(server.arg("ki").toFloat(), 0.0f, 10.0f);
    }
    if (server.hasArg("kd")) {
      g_roll_kd = constrain(server.arg("kd").toFloat(), 0.0f, 10.0f);
    }
    if (server.hasArg("spMax")) {
      g_roll_setpoint_max_deg = constrain(server.arg("spMax").toFloat(), 5.0f, 90.0f);
    }
    if (server.hasArg("rTh")) {
      g_roll_limit_thresh_deg = constrain(server.arg("rTh").toFloat(), 5.0f, 90.0f);
    }
    if (server.hasArg("rlKp")) {
      g_roll_limit_kp = constrain(server.arg("rlKp").toFloat(), 0.0f, 5.0f);
    }
    if (server.hasArg("rlKi")) {
      g_roll_limit_ki = constrain(server.arg("rlKi").toFloat(), 0.0f, 2.0f);
    }
    if (server.hasArg("rlKd")) {
      g_roll_limit_kd = constrain(server.arg("rlKd").toFloat(), 0.0f, 2.0f);
    }
    resetRollPid();
  }
  server.send(200, "application/json", makeRollPidJson());
}

void handlePitchLimit() {
  if (server.method() == HTTP_POST) {
    if (server.hasArg("kp")) {
      g_pitch_limit_kp = constrain(server.arg("kp").toFloat(), 0.0f, 5.0f);
    }
    if (server.hasArg("ki")) {
      g_pitch_limit_ki = constrain(server.arg("ki").toFloat(), 0.0f, 2.0f);
    }
    if (server.hasArg("kd")) {
      g_pitch_limit_kd = constrain(server.arg("kd").toFloat(), 0.0f, 2.0f);
    }
    if (server.hasArg("th")) {
      g_pitch_limit_thresh_deg = constrain(server.arg("th").toFloat(), 30.0f, 150.0f);
    }
    if (server.hasArg("fbMax")) {
      g_fb_max_pct = static_cast<int16_t>(constrain(server.arg("fbMax").toInt(), 0, 100));
    }
    resetFbPitchPid();
  }
  server.send(200, "application/json", makePitchLimitJson());
}

void handleControl() {
  if (calibrating) {
    server.send(409, "application/json", "{\"error\":\"calibrating\"}");
    return;
  }
  if (server.hasArg("step")) {
    cmd_step = constrain(server.arg("step").toInt(), cfg::CMD_MIN, cfg::CMD_MAX);
  }
  if (server.hasArg("lr")) {
    cmd_lr = constrain(server.arg("lr").toInt(), cfg::CMD_MIN, cfg::CMD_MAX);
  }
  if (!g_roll_pid_enabled) {
    applyStepperFromCmd();
  }
  serviceFbMotor();
  server.send(200, "application/json", makeStatusJson());
}

void handleCalibrate() {
  if (!(server.method() == HTTP_POST || server.method() == HTTP_GET)) {
    server.send(405, "text/plain", "use GET or POST");
    return;
  }
  if (calibrating) {
    server.send(409, "application/json", "{\"error\":\"calibrating\"}");
    return;
  }
  Serial.println(F("[calib] starting"));
  uint32_t total = 0;
  uint32_t center = 0;
  const bool ok = calibrateStepper(&total, &center);
  if (!ok) {
    Serial.println(F("[calib] FAILED"));
    server.send(500, "application/json", "{\"error\":\"calibration_failed\"}");
    return;
  }
  last_calib_total = total;
  last_calib_center = center;
  Serial.print(F("[calib] done total="));
  Serial.print(total);
  Serial.print(F(" center="));
  Serial.println(center);

  String j = "{\"ok\":true,\"totalSteps\":";
  j += total;
  j += ",\"centerSteps\":";
  j += center;
  j += "}";
  server.send(200, "application/json", j);
}

void handleStop() {
  stopAllMotors();
  server.send(200, "application/json", makeStatusJson());
}

void sendIndexHtml() {
  server.sendHeader("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0");
  server.send_P(200, "text/html", INDEX_HTML);
}

void setupRoutes() {
  server.on("/", HTTP_GET, sendIndexHtml);
  server.on("/api/status", HTTP_GET, []() {
    server.send(200, "application/json", makeStatusJson());
  });
  server.on("/api/control", HTTP_ANY, handleControl);
  server.on("/api/pitch-limit", HTTP_ANY, handlePitchLimit);
  server.on("/api/roll-pid", HTTP_ANY, handleRollPid);
  server.on("/api/stop", HTTP_ANY, handleStop);
  server.on("/api/calibrate", HTTP_ANY, handleCalibrate);
  server.onNotFound([]() {
    server.send(404, "application/json", "{\"error\":\"not_found\"}");
  });
}

void setup() {
  Serial.begin(cfg::SERIAL_BAUD);
  delay(100);

  stepper_x.begin();
  fb_motor.begin();
  stopAllMotors();
  configureLimitPin();

  const uint8_t sda_pin = cfg::USE_FALLBACK_I2C_PINS ? cfg::PIN_I2C_SDA_FALLBACK : cfg::PIN_I2C_SDA;
  const uint8_t scl_pin = cfg::USE_FALLBACK_I2C_PINS ? cfg::PIN_I2C_SCL_FALLBACK : cfg::PIN_I2C_SCL;
  Wire.begin(sda_pin, scl_pin);
  Wire.setClock(100000);
  Wire.setClockStretchLimit(1000);

  Serial.print(F("[i2c] SDA=GPIO"));
  Serial.print(sda_pin);
  Serial.print(F(" SCL=GPIO"));
  Serial.println(scl_pin);

  Serial.println(F("[i2c] scanning bus..."));
  uint8_t found = 0;
  for (uint8_t addr = 1; addr < 127; ++addr) {
    Wire.beginTransmission(addr);
    const uint8_t err = Wire.endTransmission();
    if (err == 0) {
      Serial.print(F("[i2c]   device at 0x"));
      if (addr < 16) Serial.print('0');
      Serial.println(addr, HEX);
      found++;
    }
    yield();
  }
  Serial.print(F("[i2c] scan done, devices found: "));
  Serial.println(found);

  if (initMpu6050()) {
    imu_state.initialized = true;
    Serial.println(F("[imu] MPU6050 ready"));
  } else {
    Serial.println(F("[imu] MPU6050 init failed (will retry, check wiring / I2C pins)"));
    imu_state.last_init_attempt_ms = millis();
  }

  WiFi.mode(WIFI_AP);
  const IPAddress ap_ip(192, 168, 1, 1);
  WiFi.softAPConfig(ap_ip, ap_ip, IPAddress(255, 255, 255, 0));
  const bool ap_ok = WiFi.softAP(cfg::AP_SSID);
  if (ap_ok) {
    Serial.print(F("[wifi] AP started: SSID="));
    Serial.print(cfg::AP_SSID);
    Serial.print(F(" IP="));
    Serial.println(WiFi.softAPIP());
  } else {
    Serial.println(F("[wifi] AP start FAILED"));
  }

  setupRoutes();
  server.begin();

  if (cfg::CALIBRATE_ON_STARTUP) {
    Serial.println(F("[calib] starting"));
    uint32_t total = 0;
    uint32_t center = 0;
    if (calibrateStepper(&total, &center)) {
      last_calib_total = total;
      last_calib_center = center;
      Serial.print(F("[calib] done total="));
      Serial.print(total);
      Serial.print(F(" center="));
      Serial.println(center);
    } else {
      Serial.println(F("[calib] FAILED"));
    }
  }
}

void loop() {
  server.handleClient();
  serviceImu();
  serviceFbMotor();
  if (g_roll_pid_enabled) {
    serviceRollControl();
  } else {
    servicePositionControl();
  }
  const uint32_t now_us = micros();
  fb_motor.update(now_us);

  static uint8_t last_n = 0xFF;
  const uint8_t n = WiFi.softAPgetStationNum();
  if (n != last_n) {
    if (last_n != 0xFF) {
      if (n > last_n) {
        Serial.print(F("[wifi] client connected, total="));
      } else {
        Serial.print(F("[wifi] client disconnected, total="));
      }
      Serial.println(n);
    }
    last_n = n;
  }
}
