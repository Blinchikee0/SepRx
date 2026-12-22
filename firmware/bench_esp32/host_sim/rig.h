// The complete rig on a PC: the application from src/app.cpp, unchanged, with simulated sensors, cuff and arm.
#pragma once
#include <algorithm>
#include <functional>
#include <memory>
#include <random>
#include <string>

#include "../src/app.h"
#include "world.h"

struct Rig {
  World world;
  Muscle muscle;
  Optics optics;
  std::function<void(const std::string&)> on_line = [](const std::string&) {};

  // things that can go wrong
  bool stop_pressed = false, cuff_sensor_dead = false, motion_sensor_dead = false, light_sensor_dead = false;
  bool hose_blocked = false;       // the cuff sensor keeps seeing the pressure at which the hose closed
  bool moving = false;
  float weather_hPa = 1005, safety_offset_mmHg = 2;
  double noise = 0.002;            // relative, per light frame
  PinOutputs pins;

  explicit Rig(uint32_t seed = 1) : random_(seed) { power_on(0, "power on"); }

  uint32_t now_ms() const { return t_ms_; }
  // a restart: the clock and the program start again, the arm and the air in the cuff do not
  void power_on(uint16_t cycles, const char* reason) {
    app_ = std::make_unique<App>(&Rig::sink_, this);
    t_ms_ = 0;
    next_frame_ = 113;
    pins = PinOutputs();
    app_->boot(0, cycles, reason);
  }
  App& app() { return *app_; }
  void send(const std::string& text) { for (char c : text) app_->received(c); }

  void run(double seconds) {
    for (long k = lround(seconds * 100); k > 0; --k) step();
  }
  bool run_until(Phase phase, double limit_s) {
    for (long k = lround(limit_s * 100); k > 0; --k) {
      step();
      if (app_->phase() == phase) return true;
    }
    return false;
  }

  void step() {
    t_ms_ += 10;
    if (world.p > 252) comparator_ok_ = false;
    if (world.p < 247) comparator_ok_ = true;
    world.apply(pins.pump, pins.valve_closed, pins.arm_pulse, 0.01f, stop_pressed || !comparator_ok_);
    muscle.step(world.p, world.sbp, 0.01);
    if (t_ms_ >= next_frame_) {
      next_frame_ = t_ms_ + 110;
      if (!light_sensor_dead) app_->frame(light_());
    }
    if (!hose_blocked) seen_ = world.p + world.osc();
    SensorReadings in;
    in.t_ms = t_ms_;
    if (!cuff_sensor_dead) in.cuff_hPa = weather_hPa + seen_ / 0.750062f + 0.05f * gauss_(random_);
    in.safety_mV = ((world.p + world.osc() + safety_offset_mmHg + 0.4f * gauss_(random_)) / 300 * 4 + 0.5f) * 1000;
    if (!motion_sensor_dead) in.acceleration = 9.81f + 0.02f * gauss_(random_) + (moving ? 1.5f * sinf(t_ms_ * 0.02f) : 0);
    in.ecg = (uint16_t)ecg_();
    in.stop_closed = !stop_pressed;
    in.comparator_ok = comparator_ok_;
    in.window_open = world.hw_window;
    pins = app_->step(in);
  }

 private:
  static bool sink_(const char* line, size_t len, void* self) {
    ((Rig*)self)->on_line(std::string(line, len));
    return true;
  }
  NirsFrame light_() {
    NirsFrame f;
    f.t_ms = t_ms_;
    for (int d = 0; d < 2; ++d) {
      const double shift = moving ? 1 + 0.05 * gauss_(random_) : 1;
      f.dark[d] = (int32_t)optics.ambient;
      const double room = 8388607.0 - f.dark[d];          // the converter cannot show more than full scale
      f.i760[d] = (int32_t)std::min(optics.counts(muscle.s, 760, d) * shift * (1 + noise * gauss_(random_)), room);
      f.i850[d] = (int32_t)std::min(optics.counts(muscle.s, 850, d) * shift * (1 + noise * gauss_(random_)), room);
      if (f.dark[d] + f.i760[d] >= kMaxLinearCounts || f.dark[d] + f.i850[d] >= kMaxLinearCounts) f.flags |= NirsFrame::SATURATED;
      if (f.dark[d] > kMaxLinearCounts / 2) f.flags |= NirsFrame::AMBIENT;
    }
    return f;
  }
  double ecg_() {
    const double beat = 60.0 / world.hr, x = fmod(world.t, beat) - 0.3 * beat;
    return 2000 + 600 * exp(-pow(x / 0.012, 2)) + 120 * exp(-pow((x - 0.22) / 0.05, 2)) + 25 * gauss_(random_);
  }

  std::unique_ptr<App> app_;
  std::mt19937 random_;
  std::normal_distribution<float> gauss_{0.0f, 1.0f};
  uint32_t t_ms_ = 0, next_frame_ = 113;
  bool comparator_ok_ = true;
  float seen_ = 0;
};
