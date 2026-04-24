#pragma once

#include <Arduino.h>

namespace cfg {

// NodeMCU labels mapped to ESP8266 GPIO numbers.
constexpr uint8_t PIN_STEPPER_STEP = D5;  // GPIO14
constexpr uint8_t PIN_STEPPER_DIR = D2;   // GPIO4

// MPU6050 I2C (user-requested mapping).
// NOTE: D3/GPIO0 and D4/GPIO2 are boot-sensitive on ESP8266.
// Keep both lines pulled HIGH at boot, otherwise flashing/boot can fail.
constexpr uint8_t PIN_I2C_SDA = D3;  // GPIO0 (boot strap)
constexpr uint8_t PIN_I2C_SCL = D4;  // GPIO2 (boot strap)

// ZK-BM1 direction/speed inputs (user-requested mapping).
constexpr uint8_t PIN_ZKBM1_IN1 = D0;  // GPIO16
constexpr uint8_t PIN_ZKBM1_IN2 = D1;  // GPIO5

// Optional fallback I2C pins if boot instability appears in hardware tests.
constexpr uint8_t PIN_I2C_SDA_FALLBACK = D1;
constexpr uint8_t PIN_I2C_SCL_FALLBACK = D6;

constexpr uint32_t SERIAL_BAUD = 115200;

// Motor command ranges.
constexpr int16_t CMD_MIN = -100;
constexpr int16_t CMD_MAX = 100;

// Time without incoming control packet before motors are stopped.
constexpr uint32_t COMMAND_TIMEOUT_MS = 300;

// Stepper axis limits.
constexpr float STEPPER_MAX_STEPS_PER_SEC = 1600.0f;

// ZK-BM1 software PWM settings (works even with GPIO16 on IN1).
constexpr uint16_t ZKBM1_PWM_FREQ_HZ = 200;

// Wi-Fi AP — open (no password). Anyone in range can connect; use only for bench testing
// or add WPA later if the ball is used in public spaces.
constexpr char AP_SSID[] = "BallController";

// Set true to use fallback I2C pins.
constexpr bool USE_FALLBACK_I2C_PINS = false;

}  // namespace cfg
