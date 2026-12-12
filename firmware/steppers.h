#pragma once

#include <Arduino.h>
#include <math.h>

#include "config.h"

// Step pulses come from a timer1 interrupt (cfg::STEP_TICK_HZ), so Wi-Fi, HTTP and I2C work in loop()
// can't make the motors stutter. loop() only ramps the speed through update().
class Stepper {
 public:
  Stepper(const cfg::StepperPins &pins, bool positive_dir_high, float max_speed, float accel)
      : step_pin_(pins.step),
        dir_pin_(pins.dir),
        positive_dir_high_(positive_dir_high),
        max_speed_(max_speed),
        accel_(accel) {}

  void begin() {
    pinMode(step_pin_, OUTPUT);
    pinMode(dir_pin_, OUTPUT);
    digitalWrite(step_pin_, LOW);
    digitalWrite(dir_pin_, positive_dir_high_ ? HIGH : LOW);
    dir_fwd_out_ = true;
    dir_fwd_cmd_ = true;
  }

  // Velocity mode: ramp to `steps_per_s` (signed) and keep running.
  void setVelocity(float steps_per_s) {
    position_mode_ = false;
    goal_speed_ = constrain(steps_per_s, -max_speed_, max_speed_);
  }

  // Position mode: ramp to `target` and stop exactly there.
  void moveTo(int32_t target) {
    target_ = target;
    position_mode_ = true;
  }

  void stop() { setVelocity(0.0f); }

  // Stop without a ramp (end stop hit). At high speed the motor may slip a step.
  void hardStop() {
    position_mode_ = false;
    goal_speed_ = 0.0f;
    speed_ = 0.0f;
    inc_ = 0;
  }

  void setPosition(int32_t p) {
    noInterrupts();
    position_ = p;
    interrupts();
  }

  // The interrupt refuses to step outside [lo, hi].
  void setLimits(int32_t lo, int32_t hi) {
    lo_ = lo;
    hi_ = hi;
  }
  void clearLimits() { setLimits(INT32_MIN, INT32_MAX); }

  int32_t position() const { return position_; }
  float speed() const { return speed_; }
  bool atTarget() const { return position_mode_ && position_ == target_; }

  // Call from loop() with the seconds since the last call.
  void update(float dt) {
    float goal = goal_speed_;
    if (position_mode_) {
      const int32_t d = target_ - position_;
      if (d == 0) {
        speed_ = 0.0f;
        apply();
        return;
      }
      goal = copysignf(fminf(max_speed_, sqrtf(2.0f * accel_ * fabsf(static_cast<float>(d)))),
                       static_cast<float>(d));
    }
    const float dv = accel_ * dt;
    if (goal > speed_ + dv) {
      speed_ += dv;
    } else if (goal < speed_ - dv) {
      speed_ -= dv;
    } else {
      speed_ = goal;
    }
    apply();
  }

  void IRAM_ATTR tick() {
    if (pulse_high_) {
      writePin(step_pin_, false);
      pulse_high_ = false;
      return;
    }
    const uint32_t inc = inc_;
    if (inc == 0) return;
    const bool fwd = dir_fwd_cmd_;
    if (fwd != dir_fwd_out_) {
      writePin(dir_pin_, fwd == positive_dir_high_);
      dir_fwd_out_ = fwd;
      return;  // DIR settles for one tick before the next STEP edge
    }
    if (fwd ? position_ >= hi_ : position_ <= lo_) return;
    if (position_mode_ && position_ == target_) return;
    const uint32_t prev = acc_;
    acc_ = prev + inc;
    if (acc_ >= prev) return;  // no step until the phase accumulator wraps
    writePin(step_pin_, true);
    pulse_high_ = true;
    position_ += fwd ? 1 : -1;
  }

 private:
  static constexpr float kMaxStepRate = cfg::STEP_TICK_HZ / 2 - 1;
  static constexpr float kIncPerStepRate = 4294967296.0f / cfg::STEP_TICK_HZ;

  static inline void IRAM_ATTR writePin(uint8_t pin, bool high) {
    if (pin < 16) {
      if (high) {
        GPOS = 1u << pin;
      } else {
        GPOC = 1u << pin;
      }
    } else if (high) {
      GP16O |= 1;
    } else {
      GP16O &= ~1;
    }
  }

  void apply() {
    if (speed_ > 0.0f) {
      dir_fwd_cmd_ = true;
    } else if (speed_ < 0.0f) {
      dir_fwd_cmd_ = false;
    }
    inc_ = static_cast<uint32_t>(fminf(fabsf(speed_), kMaxStepRate) * kIncPerStepRate);
  }

  const uint8_t step_pin_;
  const uint8_t dir_pin_;
  const bool positive_dir_high_;
  float max_speed_;
  float accel_;
  float goal_speed_ = 0.0f;
  float speed_ = 0.0f;

  // Shared with the interrupt.
  volatile int32_t position_ = 0;
  volatile int32_t target_ = 0;
  volatile int32_t lo_ = INT32_MIN;
  volatile int32_t hi_ = INT32_MAX;
  volatile uint32_t inc_ = 0;
  volatile bool position_mode_ = false;
  volatile bool dir_fwd_cmd_ = true;
  bool dir_fwd_out_ = true;
  bool pulse_high_ = false;
  uint32_t acc_ = 0;
};

namespace stepper_timer {

constexpr size_t kMaxMotors = 4;
inline Stepper *motors[kMaxMotors] = {};
inline size_t count = 0;

inline void IRAM_ATTR onTick() {
  for (size_t i = 0; i < count; ++i) motors[i]->tick();
}

// timer1 runs from the 80 MHz APB clock; DIV16 gives 5 MHz.
inline void start(std::initializer_list<Stepper *> list) {
  count = 0;
  for (Stepper *m : list) {
    if (count < kMaxMotors) motors[count++] = m;
  }
  timer1_isr_init();
  timer1_attachInterrupt(onTick);
  timer1_enable(TIM_DIV16, TIM_EDGE, TIM_LOOP);
  timer1_write(5000000 / cfg::STEP_TICK_HZ);
}

}  // namespace stepper_timer
