// Online oscillometric SBP detection during inflation (portable C++, no Arduino deps).
// Fixed-ratio method: SBP = cuff pressure where the beat amplitude falls below 0.55 * max
// on the high-pressure side of the envelope maximum (MAP).
#pragma once
#include <stdint.h>

struct Biquad {
  float b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0, z1 = 0, z2 = 0;
  void bandpass(float fs, float f0, float q);   // RBJ cookbook, constant 0 dB peak gain
  void lowpass(float fs, float f0, float q);
  float step(float x) {
    float y = b0 * x + z1;
    z1 = b1 * x - a1 * y + z2;
    z2 = b2 * x - a2 * y;
    return y;
  }
  void reset() { z1 = z2 = 0; }
};

class OnlineOscillometry {
 public:
  explicit OnlineOscillometry(float fs = 100.0f, float ratio_sbp = 0.55f);
  void reset();
  // feed one cuff-pressure sample; returns true once SBP has been found
  bool step(float p_mmHg);
  bool found() const { return found_; }
  float sbp() const { return sbp_; }
  float map() const { return map_; }
  float a_max() const { return a_max_; }
  int beats() const { return n_beats_; }

 private:
  float fs_, ratio_;
  Biquad bp1_, bp2_, lp_;
  float prev_ = 0, prev2_ = 0, cur_min_ = 0, last_amp_ = 0;
  float amp_hist_[3] = {0, 0, 0};
  float p_hist_[3] = {0, 0, 0};   // cuff pressure at the last 3 beats (centre of the 3-beat average)
  float sbp_candidate_ = 0;
  uint32_t n_ = 0, last_peak_n_ = 0;
  int n_beats_ = 0, below_count_ = 0;
  float a_max_ = 0, map_ = 0, sbp_ = 0, p_prev_beat_ = 0, a_prev_beat_ = 0;
  bool found_ = false;
};
