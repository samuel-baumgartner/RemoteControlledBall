#pragma once

#include <Arduino.h>
#include <math.h>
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

  // 0 = stop. Else run forward at given STEP half-period (µs); see cfg STEPPER_HALF_PERIOD_*.
  void setStepHalfPeriodUs(uint32_t half_period_us) {
    if (half_period_us == 0) {
      stepping_ = false;
      pulse_state_high_ = false;
      digitalWrite(step_pin_, LOW);
      return;
    }
    half_period_us_ = constrain(half_period_us, cfg::STEPPER_HALF_PERIOD_US_MIN,
                                  cfg::STEPPER_HALF_PERIOD_US_MAX);
    stepping_ = true;
  }

  void stop() { setStepHalfPeriodUs(0); }

  void setDirection(bool forward) { digitalWrite(dir_pin_, forward ? HIGH : LOW); }

  // Returns false when caller marks this direction as blocked by a limit switch.
  bool pulseOnceBlocking(uint32_t half_period_us, bool blocked_by_limit = false) {
    if (blocked_by_limit) {
      return false;
    }
    half_period_us =
        constrain(half_period_us, cfg::STEPPER_HALF_PERIOD_US_MIN, cfg::STEPPER_HALF_PERIOD_US_MAX);
    digitalWrite(step_pin_, HIGH);
    delayMicroseconds(half_period_us);
    digitalWrite(step_pin_, LOW);
    delayMicroseconds(half_period_us);
    return true;
  }

  void update(uint32_t now_us) {
    if (!stepping_) {
      return;
    }

    if (now_us - last_toggle_us_ >= half_period_us_) {
      last_toggle_us_ = now_us;
      pulse_state_high_ = !pulse_state_high_;
      digitalWrite(step_pin_, pulse_state_high_ ? HIGH : LOW);
    }
  }

  uint32_t halfPeriodUs() const { return half_period_us_; }
  bool isStepping() const { return stepping_; }

 private:
  uint8_t step_pin_;
  uint8_t dir_pin_;
  uint32_t half_period_us_ = 500;
  uint32_t last_toggle_us_ = 0;
  bool pulse_state_high_ = false;
  bool stepping_ = false;
};

// BTS7960 (43A module): sign-magnitude on RPWM / LPWM. Tie R_EN and L_EN high on the module
// (3.3V or 5V per your board — ESP8266 GPIO is 3.3V). Only one PWM line active at a time.
class Bts7960Motor {
 public:
  Bts7960Motor(uint8_t rpwm_pin, uint8_t lpwm_pin)
      : rpwm_pin_(rpwm_pin), lpwm_pin_(lpwm_pin) {}

  void begin() {
    pinMode(rpwm_pin_, OUTPUT);
    pinMode(lpwm_pin_, OUTPUT);
    analogWriteRange(1023);
    analogWriteFreq(cfg::BTS7960_PWM_FREQ_HZ);
    stop();
  }

  void setCommand(int16_t command_percent) {
    command_percent = constrain(command_percent, cfg::CMD_MIN, cfg::CMD_MAX);
    command_ = command_percent;
    const int mag = abs(command_);
    if (mag == 0) {
      pwm1023_ = 0;
      return;
    }
    const float t = mag / 100.0f;
    const float shaped = powf(t, cfg::BTS7960_THROTTLE_EXPONENT);
    int v = static_cast<int>(shaped * 1023.0f + 0.5f);
    const int vmin = (1023 * static_cast<int>(cfg::BTS7960_MIN_DUTY_PERCENT)) / 100;
    if (v < vmin) {
      v = vmin;
    }
    pwm1023_ = static_cast<uint16_t>(constrain(v, 0, 1023));
  }

  void stop() {
    command_ = 0;
    pwm1023_ = 0;
    active_dir_ = 0;
    coast_left_ = 0;
    analogWrite(rpwm_pin_, 0);
    analogWrite(lpwm_pin_, 0);
  }

  void update(uint32_t now_us) {
    (void)now_us;
    if (command_ == 0) {
      analogWrite(rpwm_pin_, 0);
      analogWrite(lpwm_pin_, 0);
      active_dir_ = 0;
      coast_left_ = 0;
      return;
    }

    const int8_t want_dir = command_ > 0 ? 1 : -1;
    if (active_dir_ != 0 && want_dir != active_dir_) {
      analogWrite(rpwm_pin_, 0);
      analogWrite(lpwm_pin_, 0);
      active_dir_ = 0;
      coast_left_ = cfg::BTS7960_DIR_CHANGE_COAST_CYCLES;
      return;
    }
    if (coast_left_ > 0) {
      --coast_left_;
      return;
    }

    active_dir_ = want_dir;
    if (want_dir > 0) {
      analogWrite(lpwm_pin_, 0);
      analogWrite(rpwm_pin_, pwm1023_);
    } else {
      analogWrite(rpwm_pin_, 0);
      analogWrite(lpwm_pin_, pwm1023_);
    }
  }

 private:
  uint8_t rpwm_pin_;
  uint8_t lpwm_pin_;
  int16_t command_ = 0;
  uint16_t pwm1023_ = 0;
  int8_t active_dir_ = 0;
  uint8_t coast_left_ = 0;
};
