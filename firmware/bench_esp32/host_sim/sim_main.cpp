// Build & run on any PC:   g++ -std=c++17 -I../src sim_main.cpp ../src/vot_fsm.cpp ../src/oscillometry.cpp -o sim && ./sim
#include <stdio.h>

#include "scenarios.h"

int main() {
  struct { const char* name; bool (*fn)(bool); } tests[] = {
      {"normal cycle", scenario_normal},
      {"STOP during hold", scenario_stop_during_hold},
      {"leak -> inflation timeout", scenario_leak_timeout},
      {"hardware window not armed", scenario_not_armed},
      {"rest interval enforced", scenario_rest_interval},
      {"rest and count after an abort", scenario_rest_after_abort},
      {"24 cycles a day, free again next day", scenario_daily_cap},
      {"SBP above cap -> abort", scenario_hypertensive_above_cap},
      {"555 window too short -> abort", scenario_hw_window_short},
      {"SBP/HR sweep 95-185 mmHg", scenario_bp_sweep},
  };
  int fail = 0;
  for (auto& t : tests) {
    bool ok = t.fn(true);
    printf("  [%s] %s\n", ok ? "PASS" : "FAIL", t.name);
    fail += !ok;
  }
  printf("%d/%d scenarios passed\n", (int)(sizeof(tests) / sizeof(tests[0])) - fail, (int)(sizeof(tests) / sizeof(tests[0])));
  return fail ? 1 : 0;
}
