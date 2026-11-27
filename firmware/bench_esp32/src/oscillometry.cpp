#include "oscillometry.h"

#include <math.h>

static const float kPi = 3.14159265358979f;

void Biquad::bandpass(float fs, float f0, float q) {
  float w0 = 2 * kPi * f0 / fs, alpha = sinf(w0) / (2 * q), a0 = 1 + alpha;
  b0 = alpha / a0;
  b1 = 0;
  b2 = -alpha / a0;
  a1 = -2 * cosf(w0) / a0;
  a2 = (1 - alpha) / a0;
  reset();
}

void Biquad::lowpass(float fs, float f0, float q) {
  float w0 = 2 * kPi * f0 / fs, alpha = sinf(w0) / (2 * q), c = cosf(w0), a0 = 1 + alpha;
  b0 = (1 - c) / 2 / a0;
  b1 = (1 - c) / a0;
  b2 = (1 - c) / 2 / a0;
  a1 = -2 * c / a0;
  a2 = (1 - alpha) / a0;
  reset();
}

OnlineOscillometry::OnlineOscillometry(float fs, float ratio_sbp) : fs_(fs), ratio_(ratio_sbp) { reset(); }

void OnlineOscillometry::reset() {
  bp1_.bandpass(fs_, 1.6f, 0.7f);   // two cascaded sections ~ 0.5-5 Hz pass band
  bp2_.bandpass(fs_, 1.6f, 0.7f);
  lp_.lowpass(fs_, 0.3f, 0.707f);
  prev_ = prev2_ = cur_min_ = last_amp_ = 0;
  amp_hist_[0] = amp_hist_[1] = amp_hist_[2] = 0;
  p_hist_[0] = p_hist_[1] = p_hist_[2] = 0;
  sbp_candidate_ = 0;
  n_ = last_peak_n_ = 0;
  n_beats_ = below_count_ = 0;
  a_max_ = map_ = sbp_ = p_prev_beat_ = a_prev_beat_ = 0;
  found_ = false;
}

bool OnlineOscillometry::step(float p) {
  n_++;
  float osc = bp2_.step(bp1_.step(p));
  float base = lp_.step(p);
  if (n_ < (uint32_t)(2 * fs_)) {  // filter warm-up
    prev2_ = prev_;
    prev_ = osc;
    cur_min_ = osc;
    return false;
  }
  if (osc < cur_min_) cur_min_ = osc;
  // local maximum at prev_ ; refractory 0.33 s (HR < 180 bpm)
  bool is_peak = (prev_ > prev2_) && (prev_ >= osc) && (n_ - last_peak_n_ > (uint32_t)(0.33f * fs_));
  if (is_peak && !found_) {
    float amp = prev_ - cur_min_;
    last_peak_n_ = n_;
    cur_min_ = osc;
    amp_hist_[0] = amp_hist_[1];
    amp_hist_[1] = amp_hist_[2];
    amp_hist_[2] = amp;
    p_hist_[0] = p_hist_[1];
    p_hist_[1] = p_hist_[2];
    p_hist_[2] = base;
    n_beats_++;
    // 3-beat average is centred on the middle beat -> pair it with the middle beat's pressure
    float a = (n_beats_ >= 3) ? (amp_hist_[0] + amp_hist_[1] + amp_hist_[2]) / 3.0f : amp;
    float pc = (n_beats_ >= 3) ? p_hist_[1] : base;
    if (a > a_max_) {
      a_max_ = a;
      map_ = pc;
      below_count_ = 0;
    } else if (n_beats_ > 5 && pc > map_ && a < ratio_ * a_max_) {
      if (below_count_ == 0) {
        // first crossing: interpolate between the previous (above) and this (below) beat
        float frac = (a_prev_beat_ > a) ? (a_prev_beat_ - ratio_ * a_max_) / (a_prev_beat_ - a) : 1.0f;
        if (frac < 0) frac = 0;
        if (frac > 1) frac = 1;
        sbp_candidate_ = p_prev_beat_ + frac * (pc - p_prev_beat_);
      }
      below_count_++;
      if (below_count_ >= 2) {   // confirmed by a second beat; report the FIRST crossing
        sbp_ = sbp_candidate_;
        found_ = true;
      }
    } else {
      below_count_ = 0;
    }
    p_prev_beat_ = pc;
    a_prev_beat_ = a;
  }
  prev2_ = prev_;
  prev_ = osc;
  return found_;
}
