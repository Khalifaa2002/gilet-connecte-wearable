#pragma once
#include <stddef.h>

// BEGIN GENERATED COEFFICIENTS
constexpr float SVM_WEIGHTS[2] = {2.70768429f, -0.29410331f};
constexpr float SVM_BIAS = -1.56964304f;
// END GENERATED COEFFICIENTS

enum class PulseClass { Pending, Normal, RapidRise };

class PulseModel {
public:
  PulseClass add(int bpm) {
    window_[next_] = bpm;
    next_ = (next_ + 1) % size_;
    if (used_ < size_) ++used_;
    if (used_ < size_) return PulseClass::Pending;

    const int first = window_[next_];
    int previous = first;
    int maxStep = -140;
    for (size_t i = 1; i < size_; ++i) {
      const int current = window_[(next_ + i) % size_];
      const int step = current - previous;
      if (step > maxStep) maxStep = step;
      previous = current;
    }
    const float score = SVM_WEIGHTS[0] * (maxStep / 20.0f) +
                        SVM_WEIGHTS[1] * ((previous - first) / 20.0f) + SVM_BIAS;
    return score >= 0 ? PulseClass::RapidRise : PulseClass::Normal;
  }

private:
  static constexpr size_t size_ = 5;
  int window_[size_] = {};
  size_t next_ = 0;
  size_t used_ = 0;
};

inline const char* pulseClassName(PulseClass result) {
  switch (result) {
    case PulseClass::Pending: return "initialisation";
    case PulseClass::Normal: return "sans_hausse_rapide";
    case PulseClass::RapidRise: return "hausse_rapide";
  }
  return "initialisation";
}
