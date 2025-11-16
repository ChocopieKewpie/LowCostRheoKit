/*
  HX711 Load Cell Calibration Helper
  ----------------------------------
  Usage:
   1. Wire HX711 to Arduino Nano:
        DT  -> D3
        SCK -> D4
        VCC -> 5V
        GND -> GND
   2. Set KNOWN_MASS_G below to your calibration mass (in grams).
   3. Upload this sketch.
   4. Open Serial Monitor at 115200 baud.
   5. Follow on-screen prompts:
        - First it tares with nothing on the load cell.
        - Then it asks you to place the known mass and press ENTER.
        - It will read several samples and print a suggested calibration factor.
   6. Copy that factor into your main code as:
        scale.set_scale(CALIBRATION_FACTOR);
      (Use the negative of the factor if your readings go in the opposite sign.)
*/

#include <HX711.h>

// --- Pinout (matches your main code) ---
const uint8_t HX_DOUT = 3;  // DT
const uint8_t HX_SCK  = 4;  // SCK

HX711 scale;

// --- Set this to the mass you use for calibration (grams) ---
const float KNOWN_MASS_G = 100.0f;

// --- How many readings to average when measuring with the mass on ---
const int NUM_SAMPLES = 20;

enum CalState {
  CAL_TARE,
  CAL_WAIT_FOR_MASS,
  CAL_MEASURE,
  CAL_DONE
};

CalState state = CAL_TARE;
bool messagePrinted = false;

void setup() {
  Serial.begin(115200);
  while (!Serial) {
    ; // wait for serial on some boards
  }

  Serial.println(F("HX711 Calibration Helper"));
  Serial.println(F("==================================="));
  Serial.println(F("1) Make sure NOTHING is on the load cell."));
  Serial.println(F("2) The sketch will tare automatically."));
  Serial.println(F("3) When prompted, place a known mass and press ENTER."));
  Serial.println(F("4) The sketch will compute a suggested calibration factor.\n"));

  scale.begin(HX_DOUT, HX_SCK);
  scale.set_scale();   // start with default = 1.0
  delay(500);
}

void loop() {
  switch (state) {
    case CAL_TARE:
      Serial.println(F("Taring... keep the load cell empty."));
      scale.tare();  // reset the scale to 0 with no load
      Serial.println(F("Tare complete."));
      Serial.println();
      state = CAL_WAIT_FOR_MASS;
      break;

    case CAL_WAIT_FOR_MASS:
      if (!messagePrinted) {
        Serial.print(F("Place a "));
        Serial.print(KNOWN_MASS_G, 1);
        Serial.println(F(" g mass on the load cell."));
        Serial.println(F("When stable, press ENTER in the Serial Monitor."));
        messagePrinted = true;
      }

      if (Serial.available() > 0) {
        // Clear input buffer
        while (Serial.available() > 0) {
          Serial.read();
        }
        messagePrinted = false;
        state = CAL_MEASURE;
      }
      break;

    case CAL_MEASURE: {
      Serial.println(F("\nMeasuring..."));
      float sum = 0.0f;

      for (int i = 0; i < NUM_SAMPLES; i++) {
        // get_units(1) with scale=1 gives raw-like units
        float v = scale.get_units(1);
        sum += v;
        Serial.print(F("Sample "));
        Serial.print(i + 1);
        Serial.print(F(": "));
        Serial.println(v, 3);
        delay(100);
      }

      float avg = sum / NUM_SAMPLES;
      Serial.println();
      Serial.print(F("Average reading with "));
      Serial.print(KNOWN_MASS_G, 1);
      Serial.print(F(" g: "));
      Serial.println(avg, 3);

      // calibrationFactor = avg / known_mass
      float factor = avg / KNOWN_MASS_G;

      Serial.println(F("\nSuggested calibration factors:"));
      Serial.print(F("  Positive: "));
      Serial.println(factor, 3);
      Serial.print(F("  Negative: "));
      Serial.println(-factor, 3);
      Serial.println(F("\nUse the sign that makes readings increase with added weight."));
      Serial.println(F("Example in your main sketch:"));
      Serial.print(F("  scale.set_scale("));
      Serial.print(-factor, 3);
      Serial.println(F("f);"));
      Serial.println();

      state = CAL_DONE;
      break;
    }

    case CAL_DONE:
      // Continuously show live mass using the *negative* suggested factor as example
      // (you can change the sign after testing)
      static bool once = false;
      if (!once) {
        Serial.println(F("Calibration step done."));
        Serial.println(F("Now showing live reading using the NEGATIVE suggested factor as demo."));
        Serial.println(F("Edit your main code to use the calibration factor you prefer.\n"));

        // For demo, apply negative factor:
        // (you can comment this out; it's just to show that it works)
        float factor = (scale.get_units(1) / KNOWN_MASS_G);
        scale.set_scale(-factor);

        once = true;
      }

      float mass_g = scale.get_units(5); // average 5 samples
      Serial.print(F("Live reading: "));
      Serial.print(mass_g, 3);
      Serial.println(F(" g"));
      delay(500);
      break;
  }
}
