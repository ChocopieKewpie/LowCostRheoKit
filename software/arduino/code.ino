/*
  LCRK Control Code (Timer1 stepping, HX711, OLED, CSV logging)
  - STEP pulses from Timer1 ISR, immune to OLED/HX711/Serial delays
  - Pot controls speed with ramp
  - HX711 read when ready
  - SSD1306 updates ~10 Hz
  - Logs millis, RPM, and Force over Serial in CSV format
*/

#include <HX711.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

// ---------------- OLED ----------------
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET   -1
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

// -------------- Pinout ----------------
const uint8_t STEP_PIN = 9;   // A4988 STEP
const uint8_t DIR_PIN  = 8;   // A4988 DIR
const uint8_t EN_PIN   = 7;   // A4988 ENABLE, LOW = enabled
const uint8_t POT_PIN  = A0;  // pot wiper
const uint8_t HX_DOUT  = 3;   // HX711 DOUT
const uint8_t HX_SCK   = 4;   // HX711 SCK

// ------------ Stepper params ----------
const int   STEPS_PER_REV = 200;       // full steps per rev
const float MIN_SPS       = 60.0f;     // min steps per second (~18 rpm)
const float MAX_SPS       = 1200.0f;   // max steps per second (~360 rpm)
const float SPS_RAMP      = 50.0f;     // steps/s change per UI tick

// ----------- HX711 params ------------
HX711 scale;
float calibrationFactor = -7050.0f;    // adjust for your load cell !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
bool  haveForce = false;
float force_g   = 0.0f;
const float FORCE_ALPHA = 0.25f;       // EMA smoothing

// ----------- State variables ---------
volatile bool  stepPinState     = false;
volatile bool  steppingEnabled  = true;
volatile float currentSPS       = 0.0f;   // used by Timer1
float          targetSPS        = 0.0f;

unsigned long uiLastMillis      = 0;
const unsigned long UI_PERIOD_MS = 100;   // ~10 Hz UI update

// Pot smoothing
const int POT_N = 8;
int  potBuf[POT_N];
int  potIdx = 0;
long potSum = 0;

// --- CSV logging config ---
const unsigned long LOG_PERIOD_MS = 100; // one row every 0.1 s
unsigned long lastLogMs = 0;
bool printedHeader = false;

// ---------- Timer1 helpers -----------
// Timer1 at 16 MHz, prescaler 8, tick 0.5 µs
inline void setStepRate(float sps) {
  if (sps < 1.0f) { steppingEnabled = false; return; }
  steppingEnabled = true;
  if (sps > 20000.0f) sps = 20000.0f; // safety cap
  uint32_t ocr = (uint32_t)(1000000.0f / sps);
  if (ocr > 0) ocr -= 1u;
  if (ocr < 1u) ocr = 1u;
  noInterrupts();
  OCR1A = (uint16_t)ocr;
  interrupts();
}

// Timer1 Compare A ISR: toggle STEP pin
ISR(TIMER1_COMPA_vect) {
  if (!steppingEnabled) return;
  stepPinState = !stepPinState;
  digitalWrite(STEP_PIN, stepPinState ? HIGH : LOW);
}

void setupTimer1() {
  noInterrupts();
  TCCR1A = 0;
  TCCR1B = 0;
  TCCR1B |= (1 << WGM12);  // CTC mode
  TCCR1B |= (1 << CS11);   // prescaler 8
  OCR1A = 4000;            // placeholder
  TIMSK1 |= (1 << OCIE1A); // enable compare A interrupt
  interrupts();
}

// -------------- Setup -----------------
void setup() {
  Serial.begin(115200);

  pinMode(STEP_PIN, OUTPUT);
  pinMode(DIR_PIN, OUTPUT);
  pinMode(EN_PIN, OUTPUT);
  pinMode(POT_PIN, INPUT);

  digitalWrite(STEP_PIN, LOW);
  digitalWrite(DIR_PIN, HIGH);    // fixed direction for now
  digitalWrite(EN_PIN, LOW);      // enable A4988 (LOW = enabled)

  setupTimer1();
  currentSPS = MIN_SPS;
  setStepRate(currentSPS);

  // HX711
  scale.begin(HX_DOUT, HX_SCK);
  scale.set_scale(calibrationFactor);
  scale.tare();

  // OLED
  if (!display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    // continue without display if missing
  }
  display.clearDisplay();
  display.display();

  // prime pot filter
  int pv = analogRead(POT_PIN);
  for (int i = 0; i < POT_N; i++) { potBuf[i] = pv; potSum += pv; }
}

// --------------- Loop -----------------
void loop() {
  unsigned long now = millis();

  // ----- Pot read + smoothing -----
  potSum -= potBuf[potIdx];
  potBuf[potIdx] = analogRead(POT_PIN);
  potSum += potBuf[potIdx];
  potIdx = (potIdx + 1) % POT_N;
  int potAvg = potSum / POT_N;

  // Map 0..1023 to MIN_SPS..MAX_SPS, with deadband near 0
  if (potAvg < 8) potAvg = 0;
  targetSPS = (potAvg == 0)
              ? 0.0f
              : (MIN_SPS + (MAX_SPS - MIN_SPS) * (potAvg / 1023.0f));

  // ----- Every ~UI_PERIOD_MS do ramp, sensors, UI -----
  if (now - uiLastMillis >= UI_PERIOD_MS) {
    // Ramp toward target
    float delta = targetSPS - currentSPS;
    if (delta >  SPS_RAMP) delta =  SPS_RAMP;
    if (delta < -SPS_RAMP) delta = -SPS_RAMP;
    currentSPS += delta;
    setStepRate(currentSPS);

    // HX711: read when ready
    if (scale.is_ready()) {
      float v = scale.get_units(1);
      if (!haveForce) { force_g = v; haveForce = true; }
      else            { force_g = FORCE_ALPHA * v + (1.0f - FORCE_ALPHA) * force_g; }
    }

    // Commanded RPM from SPS
    float cmd_rpm = (currentSPS * 60.0f) / (float)STEPS_PER_REV;

    // OLED
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(0, 0);
    display.print("RPM: ");   display.println(cmd_rpm, 1);
    display.print("Force: ");
    if (haveForce) display.print(force_g, 2); else display.print("--");
    display.println(" g");
    display.print("SPS: ");   display.println(currentSPS, 0);
    display.display();

    // --- CSV logging over Serial ---
    if (!printedHeader) {
      Serial.println("millis,rpm,force_g");
      printedHeader = true;
    }
    if (now - lastLogMs >= LOG_PERIOD_MS) {
      Serial.print(now);           Serial.print(",");
      Serial.print(cmd_rpm, 3);    Serial.print(",");
      if (haveForce) Serial.println(force_g, 3);
      else           Serial.println("NaN");
      lastLogMs = now;
    }

    uiLastMillis = now;
  }
}