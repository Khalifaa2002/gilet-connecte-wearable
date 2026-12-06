// Test hôte de la logique de l'INO, sans Arduino ni Wokwi.
#include <cassert>
#include <cmath>
#include <cstdio>
constexpr int HIGH=1, LOW=0, OUTPUT=1, INPUT_PULLUP=2;
unsigned long clockMs=0; int pins[40]={}, analogPins[40]={}, buzzer=0;
struct SerialStub { void begin(int){} template<class... T> void print(T... v){} template<class... T> void println(T... v){} } Serial;
unsigned long millis(){return clockMs;}
int analogRead(int pin){return analogPins[pin];} void analogReadResolution(int){}
void pinMode(int p,int mode){if(mode==INPUT_PULLUP)pins[p]=HIGH;}
int digitalRead(int p){return pins[p];} void digitalWrite(int p,int v){pins[p]=v;}
void tone(int,int f){buzzer=f;} void noTone(int){buzzer=0;} void delay(int){}
#include "../simulation-partie1/sketch.ino"
void temp(float t){analogPins[PIN_TEMP]=std::lround((t-30)*4095/12);}
void tick(unsigned long t){clockMs=t;loop();}
void push(int pin,unsigned long t){pins[pin]=LOW;tick(t);pins[pin]=HIGH;tick(t+1);}
int main(){
 temp(32.6); setup();tick(30000);assert(!tempPreAlert&&pins[LED_GREEN]);
 push(BTN_FALL,31000);tick(60999);assert(fallPending&&!fallConfirmed);tick(61000);assert(fallConfirmed&&pins[LED_RED]&&buzzer);
 push(BTN_CANCEL,62000);assert(!fallConfirmed&&!buzzer);
 push(BTN_ARR,63000);tick(68999);assert(!arrConfirmed);tick(69000);assert(arrConfirmed&&buzzer);
 push(BTN_CANCEL,70000);temp(40);tick(71000);tick(190999);assert(!tempConfirmed);temp(38);tick(191000);assert(hotStart==0);temp(40);tick(192000);tick(311999);assert(!tempConfirmed);tick(312000);assert(tempConfirmed&&buzzer);
 push(BTN_CANCEL,313000);temp(32.6);tick(313002);assert(!tempConfirmed&&!buzzer&&pins[LED_GREEN]);
 std::puts("PASS : pente initiale, chute 30 s, ECG 6 s, annulation, thermique 120 s et interruption du delai.");
}
