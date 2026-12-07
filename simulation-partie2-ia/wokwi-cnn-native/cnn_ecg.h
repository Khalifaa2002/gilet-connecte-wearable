#pragma once
#include "cnn_native.h"
#include "cnn_ecg_data.h"
static int selectedEcg=0;
inline void initEcg() {}
inline const char* ecgName(int index) {
  static const char* labels[]={"normal","fibrillation_auriculaire","ectopie","signal_inexploitable"};
  return index>=0 && index<4 ? labels[index] : "indisponible";
}
inline int classifyEcg(int scenario) {
  int8_t scores[4];
  ecg::infer(cnnCases[scenario],scores);
  return ecg::argmax(scores);
}
