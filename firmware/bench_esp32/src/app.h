// Everything the rig decides, without a single line of Arduino code. main.cpp feeds it with sensor readings 100 times
// a second and copies its outputs to the pins. host_sim/device_sim.cpp does the same on a PC with a simulated arm.
#pragma once
#include <math.h>
#include <stdint.h>

#include "config.h"
#include "nirs_frame.h"
#include "protocol.h"
#include "vot_fsm.h"

constexpr char kFirmwareVersion[] = "1.0.0";

struct SensorReadings {
  uint32_t t_ms = 0;
  float cuff_hPa = NAN;          // absolute pressure, NAN if there is no new reading in this step
  float safety_mV = 0;           // XGZP6847A at its own pin, before the divider
  float acceleration = NAN;      // length of the vector in m/s^2, NAN if the sensor did not answer
  uint16_t ecg = 0;
  bool stop_closed = false;      // STOP button released and its wire intact
  bool comparator_ok = false;    // pressure below the hardware limit
  bool window_open = false;      // output of the 555
};

struct PinOutputs {
  bool pump = false, valve_closed = false, arm_pulse = false;
  bool led_window = false, led_occlusion = false, buzzer = false;
};

// The cuff sensor measures absolute pressure, so the weather moves its zero by up to 1 mmHg per hour. While the cuff
// is at rest the zero follows the last two quiet seconds.
class ZeroTracker {
 public:
  void add(float hPa, float safety_mmHg);   // call only while the valve is open and no test is running
  void restart() { n_ = 0; }
  bool valid() const { return valid_; }
  float hPa() const { return zero_; }

 private:
  static constexpr int kSamples = 200;
  float sum_ = 0, min_ = 0, max_ = 0, worst_safety_ = 0, zero_ = 1013.25f;
  int n_ = 0;
  bool valid_ = false;
};

class App {
 public:
  App(LineWriter::Sink sink, void* context, const VotConfig& config = VotConfig());

  // cycles: number saved in flash before the restart
  void boot(uint32_t t_ms, uint16_t cycles, const char* reset_reason);
  PinOutputs step(const SensorReadings& in);
  void received(char c);
  void frame(const NirsFrame& f);
  void temperature(uint32_t t_ms, float skin, float outer);

  uint16_t cycles_to_save() const { return fsm_.cycles_used(); }
  Phase phase() const { return fsm_.phase(); }
  float cuff_mmHg() const { return p_; }

 private:
  void command_(Command c);
  void start_();
  void info_();
  void report_(const SensorReadings& in, const FsmOutputs& out);
  bool running_() const { return fsm_.phase() != Phase::IDLE && !finished_(); }
  bool finished_() const { return fsm_.phase() == Phase::DONE || fsm_.phase() == Phase::ABORT; }
  const char* missing_();        // names of everything that forbids a start, "none" if nothing does

  VotConfig cfg_;
  VotFsm fsm_;
  LineWriter out_;
  CommandReader reader_;
  ZeroTracker zero_;

  uint32_t now_ = 0, t_cuff_ = 0, t_motion_ = 0, t_frame_ = 0, t_open_ = 0, t_line_ = 0, t_fast_until_ = 0;
  float p_ = 0, p_safety_ = 0, a_mean_ = 9.81f;
  bool have_cuff_ = false, have_motion_ = false, have_frame_ = false;
  bool stop_closed_ = false, comparator_ok_ = false, window_open_ = false;
  bool moving_ = false, moved_since_frame_ = false, stop_requested_ = false, vent_fault_ = false;
  uint8_t skipped_frames_ = 0;
  Phase last_phase_ = Phase::IDLE;
  char missing_text_[96] = {0};
};
