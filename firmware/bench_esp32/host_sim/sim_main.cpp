// g++ -std=c++17 -O1 -I../src sim_main.cpp ../src/vot_fsm.cpp ../src/oscillometry.cpp ../src/protocol.cpp ../src/app.cpp -o sim
#include <stdio.h>

#include "scenarios.h"

int main() {
  int passed = 0, total = 0;
  for (const Scenario& s : kScenarios) {
    const bool ok = s.run(true);
    printf("  [%s] %s\n", ok ? "PASS" : "FAIL", s.name);
    passed += ok;
    ++total;
  }
  printf("%d/%d scenarios passed\n", passed, total);
  return passed == total ? 0 : 1;
}
