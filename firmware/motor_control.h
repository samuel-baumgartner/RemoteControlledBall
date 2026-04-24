#pragma once

#include <Arduino.h>
#include "config.h"

class StepDirMotor {
 public:
  StepDirMotor(uint8_t step_pin, uint8_t dir_pin)
      : step_pin_(step_pin), dir_pin_(dir_pin) {}

  void begin() {
    pinMode(step_pin_, OUTPUT);
    pinMode(dir_pin_, OUTPUT);
    digitalWrite(step_pin_, LOW);
    digitalWrite(dir_pin_, LOW);
  }

  void setCommand(int16_t command_percent) {
    command_percent = constrain(command_percent, cfg::CMD_MIN, cfg::CMD_MAX);

    if (command_percent == 0) {
      steps_per_sec_ = 0.0f;
      pulse_state_high_ = false;
      digitalWrite(step_pin_, LOW);
      return;
    }

    const bool forward = command_percent > 0;
    digitalWrite(dir_pin_, forward ? HIGH : LOW);

    const float normalized = fabsf(static_cast<float>(command_percent)) / 100.0f;
    steps_per_sec_ = normalized * cfg::STEPPER_MAX_STEPS_PER_SEC;
    half_period_us_ =
        static_cast<uint32_t>(1000000.0f / (steps_per_sec_ * 2.0f));
    if (half_period_us_ == 0) {
      half_period_us_ = 1;
    }
  }

  void stop() { setCommand(0); }

  void update(uint32_t now_us) {
    if (steps_per_sec_ <= 0.0f) {
      return;
    }

    if (now_us - last_toggle_us_ >= half_period_us_) {
      last_toggle_us_ = now_us;
      pulse_state_high_ = !pulse_state_high_;
      digitalWrite(step_pin_, pulse_state_high_ ? HIGH : LOW);
    }
  }

 private:
  uint8_t step_pin_;
  uint8_t dir_pin_;
  float steps_per_sec_ = 0.0f;
  uint32_t half_period_us_ = 500;
  uint32_t last_toggle_us_ = 0;
  bool pulse_state_high_ = false;
};

class ZkBm1Motor {
 public:
  ZkBm1Motor(uint8_t in1_pin, uint8_t in2_pin)
      : in1_pin_(in1_pin), in2_pin_(in2_pin) {}

  void begin() {
    pinMode(in1_pin_, OUTPUT);
    pinMode(in2_pin_, OUTPUT);
    digitalWrite(in1_pin_, LOW);
    digitalWrite(in2_pin_, LOW);
    pwm_period_us_ = static_cast<uint32_t>(1000000UL / cfg::ZKBM1_PWM_FREQ_HZ);
  }

  void setCommand(int16_t command_percent) {
    command_percent = constrain(command_percent, cfg::CMD_MIN, cfg::CMD_MAX);
    command_ = command_percent;
    duty_us_ = map(abs(command_), 0, 100, 0, static_cast<int>(pwm_period_us_));
  }

  void stop() {
    command_ = 0;
    duty_us_ = 0;
    digitalWrite(in1_pin_, LOW);
    digitalWrite(in2_pin_, LOW);
  }

  void update(uint32_t now_us) {
    if (command_ == 0) {
      digitalWrite(in1_pin_, LOW);
      digitalWrite(in2_pin_, LOW);
      return;
    }

    const uint32_t phase_us = now_us % pwm_period_us_;
    const bool output_on = phase_us < duty_us_;
    const bool forward = command_ > 0;

    if (forward) {
      digitalWrite(in1_pin_, output_on ? HIGH : LOW);
      digitalWrite(in2_pin_, LOW);
    } else {
      digitalWrite(in1_pin_, LOW);
      digitalWrite(in2_pin_, output_on ? HIGH : LOW);
    }
  }

 private:
  uint8_t in1_pin_;
  uint8_t in2_pin_;
  int16_t command_ = 0;
  uint32_t pwm_period_us_ = 5000;
  uint32_t duty_us_ = 0;
};
