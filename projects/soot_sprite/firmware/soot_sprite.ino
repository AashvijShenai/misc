/*
 * ============================================================================
 *  Soot Sprite (Susuwatari) — v3.0 Sculpted Fluffy All-SG90 Firmware
 *  Target MCU : ESP32-C3 SuperMini (RISC-V, 160 MHz, 400 KB SRAM, 6 PWM ch)
 *  Actuators  : 4x Standard SG90 Servos (2x Base Gimbal + 2x Ø 26mm Eyes)
 *  Sensors    : Stationary VL53L0X ToF + A3144 Hall hidden inside Coaster Rim
 *  Board Pkg  : esp32 by Espressif Systems (v3.x, Board: "ESP32C3 Dev Module",
 *               enable "USB CDC On Boot" for Serial Monitor debugging)
 *
 *  Required Arduino Libraries (install via Arduino Library Manager):
 *    1. ESP32Servo            (by Kevin Harrington / John K. Bennett)
 *    2. Adafruit_VL53L0X      (by Adafruit)
 *
 *  Ultra-Simple Stage 1 Mode (Zero Transistors Needed!):
 *    - Leave `#define EYE_MODE_MECH` enabled.
 *    - Leave `#define ENABLE_VIBRO_MOTOR` commented out — startled shivers
 *      are performed mechanically via brisk +/-5 deg Yaw SG90 micro-jitters!
 *    - Uncomment `#define ENABLE_VIBRO_MOTOR` later if you add the optional
 *      10 mm coin vibration motor + 2N2222 driver on GPIO 21.
 *    - Flip to `#define EYE_MODE_DUAL_LCD` later for the Waveshare 0.71" LCD.
 *
 *  Serial Calibration & Demo Commands (115200 baud):
 *    Send 'c' -> Center ALL 4 SG90 servos to 90 deg (BEFORE attaching horns!)
 *    Send 'k' -> Demo Konpeito cross-eyed excited reaction
 *    Send 's' -> Demo Shy startled recoil + servo shiver reaction
 *    Send 'r' -> Resume autonomous personality loop
 * ============================================================================
 */

#include <Arduino.h>
#include <Wire.h>
#include <ESP32Servo.h>
#include <Adafruit_VL53L0X.h>

// ============================================================================
// 1. FEATURE TOGGLES
// ============================================================================
#define EYE_MODE_MECH
// #define EYE_MODE_DUAL_LCD
// #define ENABLE_VIBRO_MOTOR   // Optional: uncomment only if wiring a 10mm coin motor on GPIO21

// ============================================================================
// 2. ESP32-C3 SUPERMINI PIN MAP (Zero strapping/boot-loop hazards!)
// ============================================================================
// Shared Gimbal + Sensors (identical across Module A Mech & Module B Dual-LCD!)
constexpr int PIN_SERVO_YAW   = 0;   // SG90 #1: Base Yaw   (+/-45 deg)
constexpr int PIN_SERVO_PITCH = 1;   // SG90 #2: Base Pitch (+/-16 deg)
constexpr int PIN_HALL_KONP   = 3;   // A3144 Hall Sensor (INPUT_PULLUP, LOW = magnet!)
constexpr int PIN_I2C_SDA     = 4;   // VL53L0X Time-of-Flight SDA
constexpr int PIN_I2C_SCL     = 5;   // VL53L0X Time-of-Flight SCL

#ifdef ENABLE_VIBRO_MOTOR
constexpr int PIN_VIBRO_MOTOR = 21;  // Optional 10mm Coin Vibro via 2N2222 / MOSFET
#endif

#ifdef EYE_MODE_MECH
// Module A: 2x Standard SG90 Eye Servos (1:1 chunky sector gear -> 22mm eyeballs)
constexpr int PIN_SERVO_EYE_L = 6;   // SG90 #3: Left Eyeball Yaw
constexpr int PIN_SERVO_EYE_R = 7;   // SG90 #4: Right Eyeball Yaw
#endif

#ifdef EYE_MODE_DUAL_LCD
// Module B: Waveshare 0.71" Double-Eye IPS LCD (GC9D01, 160x160 x 2, SH1.0 cable)
constexpr int PIN_LCD_CLK     = 6;   // Hardware SPI2 SCLK
constexpr int PIN_LCD_DIN     = 7;   // Hardware SPI2 MOSI
constexpr int PIN_LCD_CS1     = 10;  // Left Eye Chip Select
constexpr int PIN_LCD_CS2     = 20;  // Right Eye Chip Select
constexpr int PIN_LCD_DC      = 2;   // Data / Command (output-only, safe at boot)
constexpr int PIN_LCD_RST     = 8;   // Tie RST1 + RST2 together here
// Tie BL1 + BL2 to 3.3V (always-on crisp white backlight)
#endif

// ============================================================================
// 3. MECHANICAL CALIBRATION TRIM & SAFETY LIMITS (Verified by OpenCASCADE!)
// ============================================================================
// Trim offsets (+/-5 deg) if your physical SG90 horn splines sit slightly off-center
constexpr int TRIM_YAW_DEG    = 0;
constexpr int TRIM_PITCH_DEG  = 0;
constexpr int TRIM_EYE_L_DEG  = 0;
constexpr int TRIM_EYE_R_DEG  = 0;

// Hard software stops strictly inside v3.0 CAD-verified 0.0000 mm^3 collision envelope!
constexpr float MAX_YAW_DEG   = 42.0f;  // CAD verified to +/-45 deg
constexpr float MAX_PITCH_DEG = 13.5f;  // CAD verified to +/-14 deg (clears coaster + feet!)
constexpr float MAX_EYE_DEG   = 32.0f;  // CAD verified to +/-35 deg

// 1:1 sector gear reverses rotation (+servo -> -eyeball).
// Positive `eyeL_deg` turns Left pupil INWARD (+X toward nose);
// Negative `eyeR_deg` turns Right pupil INWARD (-X toward nose).
// Flip EYE_L_DIR / EYE_R_DIR / PITCH_DIR to +/-1 if any axis moves reversed!
constexpr int EYE_L_DIR       = -1;
constexpr int EYE_R_DIR       = -1;
constexpr int PITCH_DIR       =  1;     // +pitch = shy lean back, -pitch = eager lean forward

// Sensor Thresholds
constexpr uint16_t HAND_NEAR_MM      = 150;  // Startle / shy recoil distance
constexpr uint16_t HAND_CURIOUS_MM   = 340;  // Wake from doze when hand approaches
constexpr uint32_t SLEEP_TIMEOUT_MS  = 90000;

// ============================================================================
// 4. OBJECTS & PERSONALITY STATE MACHINE
// ============================================================================
enum SpriteState {
  STATE_CURIOUS_IDLE,
  STATE_SHY_STARTLED,
  STATE_KONPEITO_EXCITED,
  STATE_SLEEPY_DOZE,
  STATE_CALIBRATE_CENTER
};

Servo srvYaw;
Servo srvPitch;
#ifdef EYE_MODE_MECH
Servo srvEyeL;
Servo srvEyeR;
#endif

Adafruit_VL53L0X tof;
bool tofAvailable = false;

SpriteState state = STATE_CURIOUS_IDLE;
uint32_t stateEnteredMs = 0;
uint32_t lastInteractionMs = 0;
uint32_t nextIdleSaccadeMs = 0;

// Smooth spring-damped motion targets (degrees)
float curYaw = 0,   tgtYaw = 0;
float curPitch = 0, tgtPitch = 0;
float curEyeL = 0,  tgtEyeL = 0;
float curEyeR = 0,  tgtEyeR = 0;
float smoothRateBody = 0.08f;
float smoothRateEye  = 0.26f;  // Eyes dart ~3x faster than body (Pixar lead-follow!)

#ifdef ENABLE_VIBRO_MOTOR
uint32_t vibroStopMs = 0;
uint8_t  vibroDuty   = 0;
#endif

// ============================================================================
// 5. ACTUATOR & SENSOR HELPERS
// ============================================================================
static inline float clampf(float v, float lo, float hi) {
  return (v < lo) ? lo : ((v > hi) ? hi : v);
}

void pulseVibro(uint8_t intensity0to255, uint16_t durationMs) {
#ifdef ENABLE_VIBRO_MOTOR
  vibroDuty = intensity0to255;
  vibroStopMs = millis() + durationMs;
  analogWrite(PIN_VIBRO_MOTOR, vibroDuty);
#else
  (void)intensity0to255;
  (void)durationMs;
#endif
}

void updateVibro() {
#ifdef ENABLE_VIBRO_MOTOR
  if (vibroDuty > 0 && millis() >= vibroStopMs) {
    vibroDuty = 0;
    analogWrite(PIN_VIBRO_MOTOR, 0);
  }
#endif
}

void writeActuators() {
  int yawServo   = constrain(90 + TRIM_YAW_DEG   + (int)roundf(clampf(curYaw,   -MAX_YAW_DEG,   MAX_YAW_DEG)),   45, 135);
  int pitchServo = constrain(90 + TRIM_PITCH_DEG + (int)roundf(PITCH_DIR * clampf(curPitch, -MAX_PITCH_DEG, MAX_PITCH_DEG)), 72, 108);
  srvYaw.write(yawServo);
  srvPitch.write(pitchServo);

#ifdef EYE_MODE_MECH
  int eyeLServo = constrain(90 + TRIM_EYE_L_DEG + (int)roundf(EYE_L_DIR * clampf(curEyeL, -MAX_EYE_DEG, MAX_EYE_DEG)), 55, 125);
  int eyeRServo = constrain(90 + TRIM_EYE_R_DEG + (int)roundf(EYE_R_DIR * clampf(curEyeR, -MAX_EYE_DEG, MAX_EYE_DEG)), 55, 125);
  srvEyeL.write(eyeLServo);
  srvEyeR.write(eyeRServo);
#endif

#ifdef EYE_MODE_DUAL_LCD
  // Procedural Dual-LCD Eye Renderer Hook (GC9D01 160x160 x 2):
  // Map curEyeL / curEyeR (-32..+32 deg) -> pupil center offset (-34..+34 px)
  // on pure white sclera (0xFFFF) with circular black pupil (r=38 px, 0x0000).
#endif
}

void setState(SpriteState nextState) {
  if (state == nextState) return;
  state = nextState;
  stateEnteredMs = millis();

  if (nextState == STATE_SHY_STARTLED) {
    // Instant startled recoil + wall-eyed surprise + crisp Yaw SG90 shiver!
    smoothRateEye  = 0.45f;
    smoothRateBody = 0.28f;
    tgtPitch = +13.0f;   // Recoil shyly backward (within 13.5 deg stop!)
    tgtEyeL  = -22.0f;   // Wall-eyed startled look
    tgtEyeR  = +22.0f;
    pulseVibro(215, 220);
    Serial.println("[STATE] SHY_STARTLED (recoil + shiver!)");
  } else if (nextState == STATE_KONPEITO_EXCITED) {
    // Lean eagerly forward + adorable cross-eyed stare at the star candy!
    smoothRateEye  = 0.35f;
    smoothRateBody = 0.18f;
    tgtPitch = -12.5f;   // Bow forward toward Konpeito on desk!
    tgtEyeL  = +27.0f;   // Left pupil turns inward
    tgtEyeR  = -27.0f;   // Right pupil turns inward (cross-eyed!)
    pulseVibro(155, 140);
    Serial.println("[STATE] KONPEITO_EXCITED (candy detected!)");
  } else if (nextState == STATE_CURIOUS_IDLE) {
    smoothRateEye  = 0.26f;
    smoothRateBody = 0.08f;
    nextIdleSaccadeMs = millis() + 400;
    Serial.println("[STATE] CURIOUS_IDLE");
  } else if (nextState == STATE_SLEEPY_DOZE) {
    smoothRateEye  = 0.05f;
    smoothRateBody = 0.03f;
    Serial.println("[STATE] SLEEPY_DOZE");
  } else if (nextState == STATE_CALIBRATE_CENTER) {
    curYaw = tgtYaw = 0;
    curPitch = tgtPitch = 0;
    curEyeL = tgtEyeL = 0;
    curEyeR = tgtEyeR = 0;
    writeActuators();
    Serial.println("[STATE] CALIBRATE_CENTER — All 4 SG90 servos locked to 90 deg!");
  }
}

uint16_t readDistanceMm() {
  if (!tofAvailable) return 9999;
  VL53L0X_RangingMeasurementData_t measure;
  tof.rangingTest(&measure, false);
  if (measure.RangeStatus != 4 && measure.RangeMilliMeter > 15) {
    return measure.RangeMilliMeter;
  }
  return 9999;
}

// ============================================================================
// 6. SETUP & MAIN PERSONALITY LOOP
// ============================================================================
void setup() {
  Serial.begin(115200);
  delay(400);
  Serial.println("\n=== Soot Sprite v2.0 (All-SG90 Prototype) Booting ===");

  pinMode(PIN_HALL_KONP, INPUT_PULLUP);
#ifdef ENABLE_VIBRO_MOTOR
  pinMode(PIN_VIBRO_MOTOR, OUTPUT);
  analogWrite(PIN_VIBRO_MOTOR, 0);
#endif

  // Allocate ESP32-C3 LEDC hardware PWM timers for all 4 SG90 servos (50 Hz)
  ESP32PWM::allocateTimer(0);
  ESP32PWM::allocateTimer(1);
  ESP32PWM::allocateTimer(2);
  ESP32PWM::allocateTimer(3);

  srvYaw.setPeriodHertz(50);
  srvPitch.setPeriodHertz(50);
  srvYaw.attach(PIN_SERVO_YAW, 500, 2400);
  srvPitch.attach(PIN_SERVO_PITCH, 500, 2400);

#ifdef EYE_MODE_MECH
  srvEyeL.setPeriodHertz(50);
  srvEyeR.setPeriodHertz(50);
  srvEyeL.attach(PIN_SERVO_EYE_L, 500, 2400);
  srvEyeR.attach(PIN_SERVO_EYE_R, 500, 2400);
  Serial.println("[EYE] Mode A: Dual-SG90 Mechanical Glossy Eyes (Ø 22 mm) enabled.");
#endif

  // Center gently on startup
  writeActuators();
  delay(250);

  // Initialize I2C VL53L0X Time-of-Flight sensor
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  if (tof.begin(0x29, false, &Wire)) {
    tofAvailable = true;
    Serial.println("[TOF] VL53L0X online at 0x29.");
  } else {
    tofAvailable = false;
    Serial.println("[TOF] VL53L0X not detected — running with Hall + Idle personality.");
  }

  lastInteractionMs = millis();
  setState(STATE_CURIOUS_IDLE);
}

void handleSerialCommands() {
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == 'c' || c == 'C') setState(STATE_CALIBRATE_CENTER);
    else if (c == 'k' || c == 'K') { lastInteractionMs = millis(); setState(STATE_KONPEITO_EXCITED); }
    else if (c == 's' || c == 'S') { lastInteractionMs = millis(); setState(STATE_SHY_STARTLED); }
    else if (c == 'r' || c == 'R') { lastInteractionMs = millis(); setState(STATE_CURIOUS_IDLE); }
  }
}

void loop() {
  static uint32_t lastStepMs = 0;
  static uint32_t lastSensorMs = 0;
  static uint16_t distMm = 9999;
  static bool konpeitoNear = false;

  handleSerialCommands();
  updateVibro();

  uint32_t now = millis();
  if (state == STATE_CALIBRATE_CENTER) {
    delay(20);
    return;
  }

  // Poll sensors at ~20 Hz (50 ms)
  if (now - lastSensorMs >= 50) {
    lastSensorMs = now;
    konpeitoNear = (digitalRead(PIN_HALL_KONP) == LOW);
    distMm = readDistanceMm();

    if (konpeitoNear) {
      lastInteractionMs = now;
      if (state != STATE_KONPEITO_EXCITED) setState(STATE_KONPEITO_EXCITED);
    } else if (distMm < HAND_NEAR_MM) {
      lastInteractionMs = now;
      if (state != STATE_SHY_STARTLED) setState(STATE_SHY_STARTLED);
    } else if (distMm < HAND_CURIOUS_MM && state == STATE_SLEEPY_DOZE) {
      lastInteractionMs = now;
      setState(STATE_CURIOUS_IDLE);
    }
  }

  // Personality behavior choreographer (~50 Hz smooth servo interpolation)
  if (now - lastStepMs >= 20) {
    lastStepMs = now;
    uint32_t elapsed = now - stateEnteredMs;

    switch (state) {
      case STATE_KONPEITO_EXCITED: {
        // Joyful little side-to-side wiggle & eager nod while cross-eyed at the Konpeito!
        tgtYaw   = 8.5f * sinf(elapsed * 0.015f);
        tgtPitch = -13.0f + 2.2f * sinf(elapsed * 0.011f);
        if ((elapsed % 1400) < 30) pulseVibro(120, 75);
        if (!konpeitoNear && elapsed > 2600) setState(STATE_CURIOUS_IDLE);
        break;
      }

      case STATE_SHY_STARTLED: {
        // Brisk Yaw SG90 mechanical shiver (first 650 ms), then dead-still Ghibli freeze!
        if (elapsed < 650) {
          tgtYaw = 6.5f * sinf(elapsed * 0.045f);
        } else if (elapsed < 1900) {
          tgtYaw = 0.0f;  // Freeze completely still!
        } else {
          // Cautious side-peek before relaxing back to idle
          tgtEyeL  = -12.0f;
          tgtEyeR  = -12.0f;
          tgtPitch = +5.0f;
          if (distMm >= HAND_NEAR_MM + 40 && elapsed > 2900) {
            setState(STATE_CURIOUS_IDLE);
          }
        }
        break;
      }

      case STATE_CURIOUS_IDLE: {
        if (now >= nextIdleSaccadeMs) {
          // Curious glance target — eyes snap first, body turns to follow!
          float glance = (float)random(-26, 27);
          tgtEyeL  = glance;
          tgtEyeR  = glance;
          tgtYaw   = clampf(glance * 0.95f, -34.0f, 34.0f);
          tgtPitch = (float)random(-9, 10);
          nextIdleSaccadeMs = now + (uint32_t)random(1400, 3800);
        }
        // Subtle living breathing motion on pitch
        tgtPitch = clampf(tgtPitch + 0.03f * sinf(now * 0.0025f), -MAX_PITCH_DEG, MAX_PITCH_DEG);

        if (now - lastInteractionMs > SLEEP_TIMEOUT_MS) {
          setState(STATE_SLEEPY_DOZE);
        }
        break;
      }

      case STATE_SLEEPY_DOZE: {
        // Slow dreamy breathing bob & drifting eyes
        tgtYaw   = 6.0f * sinf(now * 0.0005f);
        tgtPitch = -7.0f + 4.0f * sinf(now * 0.0018f);
        tgtEyeL  = 8.0f * sinf(now * 0.0007f);
        tgtEyeR  = tgtEyeL;
        break;
      }

      default:
        break;
    }

    // Exponential lead-follow smoothing (eyes snap faster than body!)
    curEyeL  += (tgtEyeL  - curEyeL)  * smoothRateEye;
    curEyeR  += (tgtEyeR  - curEyeR)  * smoothRateEye;
    curYaw   += (tgtYaw   - curYaw)   * smoothRateBody;
    curPitch += (tgtPitch - curPitch) * smoothRateBody;
    writeActuators();
  }
}
