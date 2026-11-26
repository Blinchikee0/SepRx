"""Power budget of the wearable patch (v1).  Every number is an explicit, editable assumption.

Run:  python hardware/power_budget.py
The concept targets 200 mAh / 7 days / 24 occlusions per day.  This script shows why that
does not close and what does (edge processing + fewer, adaptive occlusions + bigger cell).
"""
from __future__ import annotations

V_BATT = 3.7          # V nominal LiPo
DAYS = 7.0
SEC = DAYS * 86400


def budget(occl_per_day=24, inflate_s=15, pump_w=0.45, valve_hold_w=0.08, valve_pull_w=0.4,
           occl_s=60, nirs_mw_on=12.0, nirs_duty=None, ecg_mw=1.2, imu_mw=0.05, temp_mw=0.02,
           mcu_mw=1.5, ble_mw=4.0, label=""):
    n = occl_per_day * DAYS
    cycle_s = 240
    if nirs_duty is None:
        nirs_duty = occl_per_day * cycle_s / 86400        # NIRS only during VOT cycles (+ sparse checks)
    E = {
        "pump (inflation)": n * inflate_s * pump_w,
        "valve (pull-in 0.2 s + hold)": n * (0.2 * valve_pull_w + (inflate_s + occl_s) * valve_hold_w),
        "NIRS LEDs + AFE": SEC * nirs_duty * nirs_mw_on / 1000,
        "ECG + respiration AFE": SEC * ecg_mw / 1000,
        "IMU + temperature": SEC * (imu_mw + temp_mw) / 1000,
        "MCU (avg)": SEC * mcu_mw / 1000,
        "BLE radio (avg)": SEC * ble_mw / 1000,
    }
    total_J = sum(E.values())
    mAh = total_J / V_BATT / 3.6 / 0.85          # 85 % usable (regulator + aging)
    return label, E, total_J, mAh


SCENARIOS = [
    budget(label="A. concept as written: 24/day, raw ECG streamed over BLE", ble_mw=6.0),
    budget(label="B. edge features only (HRV, RR on device), BLE ~1 mW avg", ble_mw=1.0, mcu_mw=2.0),
    budget(label="C. B + adaptive probing (~9 occlusions/day, exp07)", occl_per_day=9, ble_mw=1.0, mcu_mw=2.0),
]

if __name__ == "__main__":
    for label, E, J, mAh in SCENARIOS:
        print(f"\n{label}")
        for k, v in E.items():
            print(f"   {k:32s} {v:8.0f} J  ({100 * v / J:4.1f} %)")
        print(f"   {'TOTAL':32s} {J:8.0f} J  ->  battery needed ~ {mAh:.0f} mAh for {DAYS:.0f} days")
