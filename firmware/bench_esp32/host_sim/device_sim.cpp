// The rig as a program: the firmware from src/ on a simulated arm, driven by text commands. The Python side
// (seprx/io/device.py) uses it to test the whole chain from the cuff to the alarm without hardware.
//
//   run <ms>             let that much time pass, print the lines of the rig, then "# <clock of the rig in ms>"
//   send <text>          what the PC would send over the cable, for example: send start
//   set <name> <value>   change the arm or break something, see table below
//   restart              processor reset: clock and program start again, the count of cycles comes from "flash"
//   quit
#include <stdio.h>

#include <functional>
#include <iostream>
#include <map>
#include <sstream>
#include <string>

#include "rig.h"

int main(int argc, char** argv) {
  Rig rig(argc > 1 ? (uint32_t)std::stoul(argv[1]) : 1);
  std::string out;
  rig.on_line = [&](const std::string& line) { out += line; };
  rig.power_on(0, "power on");

  const auto number = [](auto& target) { return [&target](double v) { target = (std::decay_t<decltype(target)>)v; }; };
  const auto flag = [](bool& target) { return [&target](double v) { target = v != 0; }; };
  const std::map<std::string, std::function<void(double)>> settings = {
      {"s_art", number(rig.muscle.s_art)}, {"m", number(rig.muscle.m)}, {"q0", number(rig.muscle.q0)},
      {"h", number(rig.muscle.h)}, {"tau_h", number(rig.muscle.tau_h)}, {"leak_flow", number(rig.muscle.leak_flow)},
      {"sbp", number(rig.world.sbp)}, {"dbp", number(rig.world.dbp)}, {"hr", number(rig.world.hr)},
      {"leak", number(rig.world.leak)}, {"vent_tau", number(rig.world.vent_tau)}, {"weather", number(rig.weather_hPa)},
      {"noise", number(rig.noise)}, {"melanin", number(rig.optics.melanin)}, {"ambient", number(rig.optics.ambient)},
      {"led", number(rig.optics.led_mW)}, {"valve_stuck", flag(rig.world.valve_stuck)}, {"moving", flag(rig.moving)},
      {"stop", flag(rig.stop_pressed)}, {"cuff_sensor_dead", flag(rig.cuff_sensor_dead)},
      {"motion_sensor_dead", flag(rig.motion_sensor_dead)}, {"light_sensor_dead", flag(rig.light_sensor_dead)},
      {"hose_blocked", flag(rig.hose_blocked)}, {"rest_arm", [&](double) { rig.muscle.rest(); }}};

  std::string line;
  while (std::getline(std::cin, line)) {
    std::istringstream words(line);
    std::string word, name;
    double value = 0;
    words >> word;
    if (word == "run" && words >> value) {
      rig.run(value / 1000);
    } else if (word == "send" && words >> name) {
      rig.send(name + "\n");
    } else if (word == "set" && words >> name >> value && settings.count(name)) {
      settings.at(name)(value);
    } else if (word == "restart") {
      rig.power_on(rig.app().cycles_to_save(), "software");
    } else if (word == "quit") {
      break;
    } else {
      printf("? %s\n", line.c_str());
    }
    fwrite(out.data(), 1, out.size(), stdout);
    out.clear();
    printf("# %lu\n", (unsigned long)rig.now_ms());
    fflush(stdout);
  }
  return 0;
}
