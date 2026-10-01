#pragma once

#include <Arduino.h>

namespace cfg {

// NodeMCU labels mapped to ESP8266 GPIO numbers.
constexpr uint8_t PIN_STEPPER_STEP = D3;  // GPIO0 (boot strap)
constexpr uint8_t PIN_STEPPER_DIR = D1;   // GPIO5

// MPU6050 I2C. SCL avoids D8/GPIO15 (boot-strap pin — must stay LOW at boot,
// so a pulled-up I2C line on it kills both upload and runtime detection).
constexpr uint8_t PIN_I2C_SDA = D7;  // GPIO13
constexpr uint8_t PIN_I2C_SCL = D2;  // GPIO4

// BTS7960 forward/back motor: RPWM / LPWM. Jumper R_EN + L_EN high on the module (3.3V OK on most boards).
constexpr uint8_t PIN_BTS7960_RPWM = D6;  // GPIO12
constexpr uint8_t PIN_BTS7960_LPWM = D5;  // GPIO14

// Optional fallback I2C pins if boot instability appears in hardware tests.
constexpr uint8_t PIN_I2C_SDA_FALLBACK = D7;
constexpr uint8_t PIN_I2C_SCL_FALLBACK = D2;

// Single shared limit sense line (both mechanical limits wire-OR to this pin).
// D0 / GPIO16: active-high (switch to 3V3), internal pulldown — idle LOW.
constexpr uint8_t PIN_LIMIT_SENSE = D0;
constexpr bool LIMIT_SENSE_ACTIVE_LOW = false;
// 0 disables periodic button state prints in Serial monitor.
constexpr uint32_t PIN_MONITOR_D6_INTERVAL_MS = 0;

constexpr uint32_t SERIAL_BAUD = 115200;
// Print `[diag] ...` every N ms in loop (0 = disable). Helps verify UI vs firmware vs pins.
constexpr uint32_t SERIAL_DIAG_INTERVAL_MS = 0;
// Print pitch/roll every N ms (0 = disable). Loop no longer uses this (reserved).
constexpr uint32_t SERIAL_ANGLE_INTERVAL_MS = 0;
// Pitch zero trim in degrees (applied after raw IMU math). Adjust until neutral reads 0.
constexpr float PITCH_ZERO_OFFSET_DEG = 65.0f;
// Roll zero trim in degrees (applied after raw IMU math).
constexpr float ROLL_ZERO_OFFSET_DEG = 0.0f;

// Roll setpoint from joystick X (-100..100) maps to [-ROLL_SETPOINT_MAX_DEG, +ROLL_SETPOINT_MAX_DEG].
constexpr float ROLL_SETPOINT_MAX_DEG = 30.0f;
// When commanding roll and measured roll passes ±threshold, a limit PID scales down stepper drive.
constexpr float ROLL_LIMIT_THRESH_DEG_DEFAULT = 30.0f;
constexpr float ROLL_LIMIT_PID_KP_DEFAULT = 0.05f;
constexpr float ROLL_LIMIT_PID_KI_DEFAULT = 0.001f;
constexpr float ROLL_LIMIT_PID_KD_DEFAULT = 0.015f;
constexpr float ROLL_LIMIT_PID_I_MAX = 120.0f;
constexpr float ROLL_LIMIT_PID_OUT_MAX = 1.0f;

// MPU6050 hardware low-pass (CONFIG register 0x1A, DLPF_CFG bits 2:0).
//   0: ~260 Hz (off)   1: 184 Hz   2: 94 Hz   3: 44 Hz
//   4:  21 Hz          5:  10 Hz   6:  5 Hz
// 4 is a good default for noisy mechanical setups (motors / vibration).
constexpr uint8_t MPU_DLPF_CFG = 4;

// Software EMA on pitch/roll. 1.0 = no filter, 0.05 = very heavy filter.
// Lower this further if vibration still bleeds through.
constexpr float IMU_FILTER_ALPHA = 0.2f;

// Roll PID (velocity output mapped to stepper half-period).
constexpr float PID_KP_DEFAULT = 5.0f;
constexpr float PID_KI_DEFAULT = 0.0f;
constexpr float PID_KD_DEFAULT = 0.5f;
constexpr uint32_t PID_LOOP_INTERVAL_MS = 20;
constexpr float PID_OUTPUT_MAX = 100.0f;
constexpr float PID_OUTPUT_DEADBAND = 2.0f;
constexpr float PID_INTEGRAL_MAX = 50.0f;
// true = joystick X commands roll angle (PID drives stepper); false = open-loop position from cmd_step.
constexpr bool ROLL_PID_DEFAULT_ENABLED = true;

// Motor command ranges.
constexpr int16_t CMD_MIN = -100;
constexpr int16_t CMD_MAX = 100;

// 0 = no auto-stop (recommended on phone softAP; HTTP RTT is often > any fixed limit).
// Otherwise ms without a new /api/control before motors stop (one-shot).
constexpr uint32_t COMMAND_TIMEOUT_MS = 0;

// Stepper: UI sends half-period in µs (time for each STEP half of the square wave). Lower = faster.
constexpr uint32_t STEPPER_HALF_PERIOD_US_MIN = 40;
constexpr uint32_t STEPPER_HALF_PERIOD_US_MAX = 10000;
// UI left/right uses fixed pulse timing; slider controls direction/stop only.
constexpr uint32_t STEPPER_UI_FIXED_HALF_PERIOD_US = 800;
// Blocking calibration pulse timing and safety limits.
constexpr uint32_t CALIBRATE_HALF_PERIOD_US = 800;
constexpr uint32_t CALIBRATE_MAX_STEPS_TO_SWITCH = 40000;
// Stepper pulses per main-loop tick during calibration — keeps HTTP/WiFi serviced.
constexpr uint32_t CALIB_SLICE_MAX_STEPS = 48;

// Legacy: max steps/sec when using setCommand(percent); step-delay mode does not use this.
constexpr float STEPPER_MAX_STEPS_PER_SEC = 1600.0f;

// BTS7960: hardware PWM on RPWM or LPWM (other line held at 0). 20 kHz is a good default for ESP8266.
constexpr uint16_t BTS7960_PWM_FREQ_HZ = 20000;
// Exponent on (|cmd|/100): 1.0 = linear; lower = more low-stick torque. BTS7960 has real current — stay nearer linear.
constexpr float BTS7960_THROTTLE_EXPONENT = 0.78f;
// Minimum duty when cmd ≠ 0 (% of full PWM). Lower than L298N — module does not eat 2 V in the bridge.
constexpr uint8_t BTS7960_MIN_DUTY_PERCENT = 8;
// Loop iterations with both PWM lines low when reversing (avoids brief shoot-through).
constexpr uint8_t BTS7960_DIR_CHANGE_COAST_CYCLES = 1;

// Forward/backward max speed scaling [0..100]. Joystick lr is multiplied by this/100 before the driver.
constexpr int16_t FB_MAX_SPEED_DEFAULT_PERCENT = 100;

// Forward (lr>0): pitch tends 0° → −90°; PID runs when pitch < −threshold. Backward: 0° → +90°
// when pitch > +threshold. Overshoot angle (deg) feeds the PID to scale down forward/back command.
constexpr float FB_PITCH_LIMIT_DEG_DEFAULT = 90.0f;
constexpr float FB_PITCH_LIMIT_PID_KP_DEFAULT = 0.05f;
constexpr float FB_PITCH_LIMIT_PID_KI_DEFAULT = 0.001f;
constexpr float FB_PITCH_LIMIT_PID_KD_DEFAULT = 0.015f;
constexpr float FB_PITCH_LIMIT_PID_I_MAX = 120.0f;
constexpr float FB_PITCH_LIMIT_PID_OUT_MAX = 1.0f;  // max reduction (1 => scale can reach 0)

// Wi-Fi AP — open (no password). Anyone in range can connect; use only for bench testing
// or add WPA later if the ball is used in public spaces.
constexpr char AP_SSID[] = "BallController";

// Set true to use fallback I2C pins.
constexpr bool USE_FALLBACK_I2C_PINS = false;

// Run stepper calibration at boot (after SoftAP is up). Set false if you need Wi-Fi only/no motion.
constexpr bool CALIBRATE_ON_STARTUP = true;

}  // namespace cfg
