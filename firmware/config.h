#pragma once

#include <Arduino.h>

// Wiring, measured values and what is still unverified: HARDWARE.md in the repo root.
namespace cfg {

// ---------------------------------------------------------------- steppers (CNC Shield V3)
struct StepperPins {
  uint8_t step;
  uint8_t dir;
};

constexpr StepperPins PINS_MAIN = {D0, D3};    // shield X: main drive (pinion on the shell's ring gear)
constexpr StepperPins PINS_WEIGHT = {D1, D4};  // shield Y: weight-shift carriage
constexpr StepperPins PINS_ARM_Z = {D5, D8};   // shield Z: side motor / arm
constexpr StepperPins PINS_ARM_A = {D6, 3};    // shield A: side motor / arm (DIR on RX = GPIO3)

// Microstep jumpers under the drivers: none fitted = full step. Every step count below is in full
// steps and gets multiplied by this.
constexpr uint8_t MICROSTEPS = 1;
constexpr uint16_t MOTOR_FULL_STEPS_PER_REV = 200;

// DIR level that moves each mechanism in its positive direction.
constexpr bool MAIN_FORWARD_DIR_HIGH = true;    // unverified: flip if "forward" rolls the ball backward
constexpr bool WEIGHT_PLUS_X_DIR_HIGH = true;   // verified: DIR HIGH moves the carriage to +x (button A)
constexpr bool ARM_Z_POSITIVE_DIR_HIGH = true;  // unverified
constexpr bool ARM_A_POSITIVE_DIR_HIGH = true;  // unverified

// Joystick right (+steer) moves the weight towards +x. Unverified: flip if steering is mirrored.
constexpr bool STEER_RIGHT_IS_PLUS_X = true;

// Step pulses come from a timer interrupt at this rate; max step rate is half of it.
constexpr uint32_t STEP_TICK_HZ = 20000;

// Speeds in full steps/s, accelerations in full steps/s². Untested starting values except homing.
constexpr float MAIN_MAX_SPEED = 600.0f * MICROSTEPS;
constexpr float MAIN_ACCEL = 800.0f * MICROSTEPS;
constexpr float WEIGHT_MAX_SPEED = 400.0f * MICROSTEPS;
constexpr float WEIGHT_ACCEL = 1500.0f * MICROSTEPS;
constexpr float WEIGHT_HOMING_SPEED = 200.0f * MICROSTEPS;  // tested on the bench
constexpr float ARM_MAX_SPEED = 300.0f * MICROSTEPS;
constexpr float ARM_ACCEL = 1000.0f * MICROSTEPS;

// Arms sit directly on the motor shafts (1:1).
constexpr float ARM_STEPS_PER_DEG = MOTOR_FULL_STEPS_PER_REV * MICROSTEPS / 360.0f;
constexpr float ARM_ANGLE_LIMIT_DEG = 360.0f;

// ---------------------------------------------------------------- weight-shift end stops (A0)
// Both buttons share A0: A (+x end) straight to 3V3, B (-x end) through 10 kΩ, 10 kΩ from A0 to GND.
// Measured: idle 6–21, B pressed 545–546, A pressed 1024.
constexpr int ENDSTOP_A_MIN = 800;
constexpr int ENDSTOP_B_MIN = 250;
// Reading A0 every 5 ms all the time stops the AP from handing out DHCP leases, so the fast rate is
// only used during homing (a few seconds). Normal driving stays WEIGHT_END_MARGIN_STEPS from the buttons.
constexpr uint32_t ENDSTOP_SAMPLE_MS = 50;
constexpr uint32_t ENDSTOP_HOMING_SAMPLE_MS = 5;

// Position 0 is where button B triggers; measured 181 full steps from there to button A.
constexpr int32_t WEIGHT_TRAVEL_NOMINAL_STEPS = 181 * MICROSTEPS;
constexpr int32_t WEIGHT_TRAVEL_MIN_STEPS = 100 * MICROSTEPS;  // homing fails outside this range
constexpr int32_t WEIGHT_TRAVEL_MAX_STEPS = 400 * MICROSTEPS;
constexpr int32_t WEIGHT_BACKOFF_MAX_STEPS = 40 * MICROSTEPS;
// Normal driving stays this far from both buttons.
constexpr int32_t WEIGHT_END_MARGIN_STEPS = 4 * MICROSTEPS;
constexpr bool HOME_ON_STARTUP = true;

// ---------------------------------------------------------------- MPU6050 (I2C)
// SCL avoids D8/GPIO15 (boot strap: must be LOW at boot, an I2C pull-up there blocks booting).
constexpr uint8_t PIN_I2C_SDA = D7;  // GPIO13
constexpr uint8_t PIN_I2C_SCL = D2;  // GPIO4
constexpr uint32_t I2C_CLOCK_HZ = 400000;

// MPU6050 hardware low-pass (CONFIG register 0x1A, DLPF_CFG bits 2:0).
//   0: ~260 Hz (off)   1: 184 Hz   2: 94 Hz   3: 44 Hz
//   4:  21 Hz          5:  10 Hz   6:  5 Hz
constexpr uint8_t MPU_DLPF_CFG = 4;
constexpr uint32_t IMU_READ_INTERVAL_MS = 20;
// Software EMA on pitch/roll. 1.0 = no filter, 0.05 = very heavy filter.
constexpr float IMU_FILTER_ALPHA = 0.2f;
// Zero trims in degrees, applied after the raw IMU math. Carried over from v1; re-check on the v2 pendulum.
constexpr float PITCH_ZERO_OFFSET_DEG = 65.0f;
constexpr float ROLL_ZERO_OFFSET_DEG = 0.0f;

// ---------------------------------------------------------------- control
constexpr int16_t CMD_MIN = -100;
constexpr int16_t CMD_MAX = 100;
constexpr uint32_t CONTROL_INTERVAL_MS = 20;
// 0 = no auto-stop (phone softAP round trips are often slow). Otherwise ms without /api/control
// before drive and steer drop to 0.
constexpr uint32_t CONTROL_TIMEOUT_MS = 0;

// Forward/back max speed scaling [0..100].
constexpr int16_t FB_MAX_SPEED_DEFAULT_PERCENT = 100;

// Forward (drive>0): pitch tends 0° → −90°; the PID runs when pitch < −threshold. Backward mirrors it.
// The overshoot angle feeds the PID, which scales down the drive command.
constexpr float FB_PITCH_LIMIT_DEG_DEFAULT = 90.0f;
constexpr float FB_PITCH_LIMIT_PID_KP_DEFAULT = 0.05f;
constexpr float FB_PITCH_LIMIT_PID_KI_DEFAULT = 0.001f;
constexpr float FB_PITCH_LIMIT_PID_KD_DEFAULT = 0.015f;
constexpr float FB_PITCH_LIMIT_PID_I_MAX = 120.0f;
constexpr float FB_PITCH_LIMIT_PID_OUT_MAX = 1.0f;  // max reduction (1 => scale can reach 0)

// Roll PID: steer sets a target roll angle, the PID output drives the weight-shift speed.
// Off by default until the IMU orientation and ROLL_PID_SIGN are verified on the v2 pendulum.
constexpr bool ROLL_PID_DEFAULT_ENABLED = false;
constexpr float ROLL_PID_SIGN = 1.0f;  // unverified: -1 if the weight runs away from the target roll
constexpr float ROLL_SETPOINT_MAX_DEG = 30.0f;
constexpr float PID_KP_DEFAULT = 5.0f;
constexpr float PID_KI_DEFAULT = 0.0f;
constexpr float PID_KD_DEFAULT = 0.5f;
constexpr float PID_OUTPUT_MAX = 100.0f;
constexpr float PID_OUTPUT_DEADBAND = 2.0f;
constexpr float PID_INTEGRAL_MAX = 50.0f;
// Past ±threshold roll, a second PID scales the weight-shift drive down.
constexpr float ROLL_LIMIT_THRESH_DEG_DEFAULT = 30.0f;
constexpr float ROLL_LIMIT_PID_KP_DEFAULT = 0.05f;
constexpr float ROLL_LIMIT_PID_KI_DEFAULT = 0.001f;
constexpr float ROLL_LIMIT_PID_KD_DEFAULT = 0.015f;
constexpr float ROLL_LIMIT_PID_I_MAX = 120.0f;
constexpr float ROLL_LIMIT_PID_OUT_MAX = 1.0f;

// ---------------------------------------------------------------- Wi-Fi / serial
// Open AP (no password), served at the default 192.168.4.1.
constexpr char AP_SSID[] = "BallController";
// TX only: RX (GPIO3) is arm A's DIR line.
constexpr uint32_t SERIAL_BAUD = 115200;
// Print pitch/roll every N ms (0 = off).
constexpr uint32_t SERIAL_ANGLE_INTERVAL_MS = 0;

}  // namespace cfg
