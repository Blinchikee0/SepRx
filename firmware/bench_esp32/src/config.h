// SepRx bench prototype (Step 2) - ESP32-S3-DevKitC-1
// NOT A MEDICAL DEVICE. Self-experimentation only after reading docs/07_build_guide.md (safety section).
#pragma once
#include <stdint.h>

// pins
namespace pins {
constexpr int I2C_SDA = 8;        // MPRLS 0x18, LIS3DH 0x19 (SDO to 3.3 V), 2x TMP117 0x48 and 0x49
constexpr int I2C_SCL = 9;
constexpr int SPI_SCLK = 12;      // ADS1256 24-bit ADC (2x OPT101 photodetectors)
constexpr int SPI_MOSI = 11;
constexpr int SPI_MISO = 13;
constexpr int ADC_CS = 10;
constexpr int ADC_DRDY = 14;
constexpr int LED_760 = 4;        // -> 50 mA constant-current sink (see hardware/electronics)
constexpr int LED_850 = 5;
constexpr int PUMP_EN = 6;        // gate of Q1 (in series with Q2 = SAFE_OK)
constexpr int VALVE_EN = 7;       // gate of Q3 (in series with Q4 = SAFE_OK); valve is NORMALLY OPEN
constexpr int SAFE_ARM = 16;      // edge -> NPN -> 100 nF -> 555 TRIG (starts the hardware max-occlusion window)
constexpr int SAFE_OK_SENSE = 17; // 555 output (via divider): hardware window open
constexpr int STOP_SENSE = 18;    // NC mushroom STOP chain (LOW = pressed or wire broken)
constexpr int OVERP_SENSE = 21;   // LM393 output from the independent analog sensor (LOW = overpressure)
constexpr int P_SAFETY_ADC = 1;   // XGZP6847A through 100k/200k, compared with the MPRLS
constexpr int ECG_ADC = 3;        // AD8232 output
constexpr int BUZZER = 2;
constexpr int LED_ARMED = 38;
constexpr int LED_OCCL = 39;
}  // namespace pins

// protocol + software limits
struct VotConfig {
  uint32_t baseline_ms = 60000;
  uint32_t occlusion_ms = 60000;
  uint32_t recovery_ms = 120000;
  float margin_mmHg = 30.0f;          // occlusion = SBP + margin
  float p_cap_mmHg = 220.0f;          // software cap on target pressure
  float p_abort_mmHg = 240.0f;        // software abort (hardware comparator trips at ~250)
  float p_default_mmHg = 180.0f;      // used only if oscillometry fails AND allow_default_target
  bool allow_default_target = false;  // safer default: abort if SBP cannot be estimated
  float hold_band_mmHg = 6.0f;        // top-up hysteresis during hold
  float p_tight_mmHg = 10.0f;         // while the artery is closed the cuff stays this far above the systolic pressure,
  uint32_t p_tight_ms = 1000;         // a shorter dip than this is forgiven
  float p_empty_mmHg = 5.0f;          // "cuff empty" threshold
  float p_disagree_mmHg = 25.0f;      // the two pressure sensors may differ by this much...
  uint32_t p_disagree_ms = 500;       // ...or for this long, then the cycle is aborted
  uint32_t inflate_timeout_ms = 30000;
  // software limit on total valve-closed time (inflation <= 30 s + occlusion 60 s + margin).
  // The 555 hardware window is 120 s nominal (1 MOhm x 110 uF; 96-144 s with tolerance) and
  // must ALWAYS be longer than this value - measure it with a stopwatch before first use.
  uint32_t max_valve_closed_ms = 92000;
  uint32_t deflate_timeout_ms = 10000;
  uint32_t min_rest_ms = 10UL * 60UL * 1000UL;  // >= 10 min between occlusions
  uint32_t max_baseline_defer_ms = 300000;     // motion keeps deferring baseline -> give up after 5 min
  uint32_t arm_confirm_ms = 300;               // SAFE_OK must rise within this time after arming
  uint16_t max_cycles_per_day = 24;
};
