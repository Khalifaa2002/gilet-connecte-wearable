#include "../modele_pouls.h"
#include <cassert>
#include <cstdio>
#include <initializer_list>

int main() {
  PulseModel model;
  for (int i=0; i<4; ++i) assert(model.add(80)==PulseClass::Pending);
  assert(model.add(80)==PulseClass::Normal);
  assert(model.add(105)==PulseClass::RapidRise);
  for (int i=0; i<4; ++i) model.add(105);
  assert(model.add(105)==PulseClass::Normal);
  assert(model.add(80)==PulseClass::Normal);
  PulseModel gradual;
  PulseClass result=PulseClass::Pending;
  for (int bpm : {100, 105, 110, 115, 120}) result=gradual.add(bpm);
  assert(result==PulseClass::Normal);
  std::puts("PASS: warmup, stable, rapid rise, rolling window, drop, gradual rise");
}
