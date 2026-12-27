// Standalone Hardware Bench Tester for Presence Pebble (v4.0 Solo 8-Bit)
// Pins:
//   - 8-Bit WS2812B LED Ring: 5V, GND, DI (via 330 Ohm / 33 Ohm) -> GPIO6
//   - Bare SS49E Linear Hall: VCC (3V3), GND, OUT -> GPIO1 (ADC1_CH1)
//
// Behavior:
//   1. Boot LED sanity sweep: Red -> Green -> Blue -> White -> Orbital Chase
//      (spots dead LEDs or dead R/G/B sub-pixels in ~3 seconds).
//   2. Live SS49E magnetic gauge:
//      - Prints live mV, baseline, delta, and linear health diagnostics over USB Serial (115200).
//      - Mirrors magnetic field onto the 8-LED ring:
//          Idle (~0 delta): soft breathing blue dot on LED 0
//          Positive delta:  fills Emerald Green LEDs 1..8 (~50 mV per LED)
//          Negative delta:  fills Warm Coral   LEDs 1..8 (~50 mV per LED)
//      - Tap onboard BOOT button (GPIO9) anytime to re-zero baseline & re-run the RGB sweep!

#include <Arduino.h>
#include <Adafruit_NeoPixel.h>
#include <algorithm>

namespace {

constexpr int      PIN_HALL     = 1;   // ADC1_CH1 on ESP32-C3 SuperMini
constexpr int      PIN_LED      = 6;   // RMT channel on ESP32-C3 SuperMini
constexpr int      PIN_BOOT     = 9;   // Onboard BOOT button (active LOW)
constexpr int      NUM_LEDS     = 8;   // 8-Bit WS2812B ring
constexpr uint8_t  SAFE_BRI     = 48;  // Low USB current (~45 mA max white)
constexpr int      MV_PER_LED   = 50;  // 50 mV per bar-graph step (400 mV full scale)

Adafruit_NeoPixel g_ring(NUM_LEDS, PIN_LED, NEO_GRB + NEO_KHZ800);
int g_baseline_mv = 1650;

int readHallTrimmedMv() {
    uint16_t samples[16];
    for (int i = 0; i < 16; ++i) {
        samples[i] = static_cast<uint16_t>(analogReadMilliVolts(PIN_HALL));
    }
    std::sort(samples, samples + 16);
    uint32_t sum = 0;
    for (int i = 2; i < 14; ++i) sum += samples[i];
    return static_cast<int>((sum + 6u) / 12u);
}

void fillRing(uint8_t r, uint8_t g, uint8_t b) {
    for (int i = 0; i < NUM_LEDS; ++i) {
        g_ring.setPixelColor(i, g_ring.Color(r, g, b));
    }
    g_ring.show();
}

void runLedSanitySweep() {
    Serial.println("[LED TEST] 1/5 RED   (all 8 LEDs)");
    fillRing(255, 0, 0);
    delay(600);

    Serial.println("[LED TEST] 2/5 GREEN (all 8 LEDs)");
    fillRing(0, 255, 0);
    delay(600);

    Serial.println("[LED TEST] 3/5 BLUE  (all 8 LEDs)");
    fillRing(0, 0, 255);
    delay(600);

    Serial.println("[LED TEST] 4/5 WHITE (all 8 LEDs)");
    fillRing(255, 255, 255);
    delay(600);

    Serial.println("[LED TEST] 5/5 ORBIT (LED 0 -> 7)");
    for (int k = 0; k < NUM_LEDS; ++k) {
        g_ring.clear();
        g_ring.setPixelColor(k, g_ring.Color(255, 130, 30));
        g_ring.show();
        delay(120);
    }
    fillRing(0, 0, 0);
}

void calibrateBaseline() {
    long acc = 0;
    for (int i = 0; i < 8; ++i) {
        acc += readHallTrimmedMv();
        delay(15);
    }
    g_baseline_mv = static_cast<int>(acc / 8);

    const char* health = "OK (Linear SS49E idle)";
    if (g_baseline_mv < 200) {
        health = "WARN: near 0 mV (check 3V3/GND wiring or reversed pins!)";
    } else if (g_baseline_mv > 2900) {
        health = "WARN: near 3.3V rail (magnet too close or digital A3144?)";
    } else if (g_baseline_mv < 1300 || g_baseline_mv > 2000) {
        health = "NOTE: off-center idle (magnet nearby?)";
    }
    Serial.printf("[HALL] Baseline = %d mV -> %s\n", g_baseline_mv, health);
}

} // namespace

void setup() {
    Serial.begin(115200);
    delay(600);
    Serial.println("\n=== Presence Pebble v4.0 Hardware Bench Tester ===");
    Serial.println("Wiring: WS2812 DI->GPIO6 (8 LEDs) | SS49E OUT->GPIO1 (3V3!)");
    Serial.println("Tip: Tap onboard BOOT (GPIO9) anytime to re-zero & re-run RGB sweep.");

    pinMode(PIN_BOOT, INPUT_PULLUP);
    analogReadResolution(12);
    pinMode(PIN_HALL, INPUT);
    analogSetPinAttenuation(PIN_HALL, ADC_11db);

    g_ring.begin();
    g_ring.setBrightness(SAFE_BRI);
    g_ring.clear();
    g_ring.show();

    runLedSanitySweep();
    calibrateBaseline();
}

void loop() {
    if (digitalRead(PIN_BOOT) == LOW) {
        delay(40);
        if (digitalRead(PIN_BOOT) == LOW) {
            Serial.println("\n[BOOT] Re-running LED sweep & Hall baseline...");
            runLedSanitySweep();
            calibrateBaseline();
            while (digitalRead(PIN_BOOT) == LOW) delay(10);
        }
    }

    int mv = readHallTrimmedMv();
    int delta = mv - g_baseline_mv;
    int abs_d = abs(delta);
    int lit = (abs_d < 35) ? 0 : constrain(abs_d / MV_PER_LED, 1, NUM_LEDS);

    Serial.printf("SS49E = %4d mV | base = %4d mV | delta = %+5d mV | LEDs = %d/8 (%s)\n",
                  mv, g_baseline_mv, delta, lit,
                  (lit == 0) ? "IDLE" : ((delta > 0) ? "GREEN +" : "CORAL -"));

    g_ring.clear();
    if (lit == 0) {
        // Gentle breathing blue dot on LED 0 shows ring + MCU are alive and idle
        uint8_t b = static_cast<uint8_t>(25 + 35 * (0.5f + 0.5f * sinf(millis() * 0.005f)));
        g_ring.setPixelColor(0, g_ring.Color(0, b / 3, b));
    } else {
        for (int i = 0; i < lit; ++i) {
            if (delta > 0) {
                g_ring.setPixelColor(i, g_ring.Color(0, 220, 75));   // Positive pole: Emerald Green
            } else {
                g_ring.setPixelColor(i, g_ring.Color(255, 80, 20));  // Negative pole: Warm Coral
            }
        }
    }
    g_ring.show();
    delay(150);
}
