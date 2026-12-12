#include <Arduino.h>
#include <ESP8266WebServer.h>
#include <ESP8266WiFi.h>

#include "index_html.h"

namespace {

constexpr char AP_SSID[] = "BallMotorTest";
constexpr uint32_t HALF_PERIOD_US_MIN = 50;
constexpr uint32_t HALF_PERIOD_US_MAX = 20000;
constexpr uint32_t MAX_STEPS = 100000;
constexpr size_t MOTOR_COUNT = 4;

// TX (GPIO1) is left out so Serial debug output keeps working.
constexpr uint8_t ALLOWED_PINS[] = {16, 5, 4, 0, 2, 14, 12, 13, 15, 3};

// Button candidates besides A0: D2 and D7 are the only GPIOs not used by the motors.
constexpr uint8_t SENSE_PINS[] = {4, 13};
// analogRead() in a tight loop starves Wi-Fi, so guarded moves sample at this interval.
constexpr uint32_t GUARD_SAMPLE_MS = 5;
constexpr int GUARD_A0_DELTA = 50;

struct Inputs {
  int a0 = 0;
  uint8_t digital = 0;  // bit i = level of SENSE_PINS[i]
};

struct Motor {
  uint8_t stepPin;
  uint8_t dirPin;
  uint32_t remainingEdges = 0;  // two edges per step
  uint32_t halfUs = 1000;
  uint32_t lastEdgeUs = 0;
  bool stepLevel = false;
  bool guarded = false;  // stop as soon as any input differs from `baseline`
  uint32_t requestedSteps = 0;
  Inputs baseline;
};

struct GuardStop {
  bool valid = false;
  size_t motor = 0;
  uint32_t stepsDone = 0;
  Inputs before;
  Inputs after;
};

// Defaults: X = D0/D3, Y = D1/D4, Z = D5/D8, A = D6/RX (STEP/DIR).
Motor motors[MOTOR_COUNT] = {{16, 0}, {5, 2}, {14, 15}, {12, 3}};
GuardStop lastGuardStop;

ESP8266WebServer server(80);

Inputs readInputs() {
  Inputs in;
  in.a0 = analogRead(A0);
  for (size_t i = 0; i < sizeof(SENSE_PINS); ++i) {
    if (digitalRead(SENSE_PINS[i])) in.digital |= 1 << i;
  }
  return in;
}

String inputsJson(const Inputs &in) {
  return "{\"a0\":" + String(in.a0) + ",\"d2\":" + String(in.digital & 1) +
         ",\"d7\":" + String((in.digital >> 1) & 1) + "}";
}

void stopMotor(Motor &m) {
  m.remainingEdges = 0;
  m.stepLevel = false;
  m.guarded = false;
  digitalWrite(m.stepPin, LOW);
}

bool isAllowedPin(long pin) {
  for (uint8_t p : ALLOWED_PINS) {
    if (p == pin) return true;
  }
  return false;
}

bool pinUsedByOther(size_t self, uint8_t pin) {
  for (size_t i = 0; i < MOTOR_COUNT; ++i) {
    if (i == self) continue;
    if (motors[i].stepPin == pin || motors[i].dirPin == pin) return true;
  }
  return false;
}

void releasePinIfUnused(size_t self, uint8_t pin) {
  if (!pinUsedByOther(self, pin)) pinMode(pin, INPUT);
}

void initMotorPins(const Motor &m) {
  pinMode(m.stepPin, OUTPUT);
  digitalWrite(m.stepPin, LOW);
  pinMode(m.dirPin, OUTPUT);
  digitalWrite(m.dirPin, LOW);
}

void runMotors() {
  const uint32_t now = micros();
  for (Motor &m : motors) {
    if (m.remainingEdges == 0 || now - m.lastEdgeUs < m.halfUs) continue;
    // Resync to now instead of catching up, so a Wi-Fi stall never causes a pulse burst.
    m.lastEdgeUs = now;
    m.stepLevel = !m.stepLevel;
    digitalWrite(m.stepPin, m.stepLevel);
    --m.remainingEdges;
  }
}

void checkGuards() {
  static uint32_t lastSampleMs = 0;
  bool anyGuarded = false;
  for (const Motor &m : motors) anyGuarded |= m.guarded && m.remainingEdges;
  if (!anyGuarded || millis() - lastSampleMs < GUARD_SAMPLE_MS) return;
  lastSampleMs = millis();

  const Inputs now = readInputs();
  for (size_t i = 0; i < MOTOR_COUNT; ++i) {
    Motor &m = motors[i];
    if (!m.guarded || m.remainingEdges == 0) continue;
    if (abs(now.a0 - m.baseline.a0) < GUARD_A0_DELTA && now.digital == m.baseline.digital) continue;
    lastGuardStop.valid = true;
    lastGuardStop.motor = i;
    lastGuardStop.stepsDone = m.requestedSteps - (m.remainingEdges + 1) / 2;
    lastGuardStop.before = m.baseline;
    lastGuardStop.after = now;
    stopMotor(m);
    Serial.printf("guard stop m=%u after %u steps, a0 %d -> %d\n", i, lastGuardStop.stepsDone,
                  lastGuardStop.before.a0, now.a0);
  }
}

void sendError(int code, const String &msg) { server.send(code, "text/plain", msg); }

void handleMove() {
  const long idx = server.arg("m").toInt();
  const long step = server.arg("step").toInt();
  const long dir = server.arg("dir").toInt();
  const long steps = server.arg("steps").toInt();
  const long half = server.arg("half").toInt();
  const bool forward = server.arg("fwd") == "1";
  const bool guard = server.arg("guard") == "1";

  if (!server.hasArg("m") || idx < 0 || idx >= static_cast<long>(MOTOR_COUNT)) {
    return sendError(400, "bad motor index");
  }
  if (!isAllowedPin(step) || !isAllowedPin(dir) || step == dir) {
    return sendError(400, "bad STEP/DIR pin");
  }
  if (steps <= 0 || steps > static_cast<long>(MAX_STEPS)) return sendError(400, "bad step count");
  if (half < static_cast<long>(HALF_PERIOD_US_MIN) || half > static_cast<long>(HALF_PERIOD_US_MAX)) {
    return sendError(400, "bad speed");
  }
  if (pinUsedByOther(idx, step) || pinUsedByOther(idx, dir)) {
    return sendError(409, "pin already assigned to another motor");
  }

  Motor &m = motors[idx];
  if (m.stepPin != step) releasePinIfUnused(idx, m.stepPin);
  if (m.dirPin != dir) releasePinIfUnused(idx, m.dirPin);
  m.stepPin = step;
  m.dirPin = dir;
  initMotorPins(m);

  digitalWrite(m.dirPin, forward ? HIGH : LOW);
  delayMicroseconds(5);  // DIR setup time before the first STEP edge
  m.halfUs = half;
  m.stepLevel = false;
  m.guarded = guard;
  m.requestedSteps = steps;
  if (guard) {
    m.baseline = readInputs();
    lastGuardStop.valid = false;
  }
  m.lastEdgeUs = micros();
  m.remainingEdges = static_cast<uint32_t>(steps) * 2;

  Serial.printf("move m=%ld step=%ld dir=%ld fwd=%d steps=%ld half=%ld guard=%d\n", idx, step, dir,
                forward, steps, half, guard);
  server.send(200, "text/plain", "ok");
}

void handleStop() {
  for (Motor &m : motors) stopMotor(m);
  server.send(200, "text/plain", "ok");
}

void handleStatus() {
  String json = "{\"uptime_ms\":" + String(millis()) + ",\"inputs\":" + inputsJson(readInputs()) +
                ",\"motors\":[";
  for (size_t i = 0; i < MOTOR_COUNT; ++i) {
    const Motor &m = motors[i];
    if (i) json += ',';
    json += "{\"step\":" + String(m.stepPin) + ",\"dir\":" + String(m.dirPin) +
            ",\"remaining\":" + String(m.remainingEdges / 2) + "}";
  }
  json += "],\"guard_stop\":";
  if (lastGuardStop.valid) {
    json += "{\"motor\":" + String(lastGuardStop.motor) + ",\"steps_done\":" +
            String(lastGuardStop.stepsDone) + ",\"before\":" + inputsJson(lastGuardStop.before) +
            ",\"after\":" + inputsJson(lastGuardStop.after) + "}";
  } else {
    json += "null";
  }
  json += "}";
  server.send(200, "application/json", json);
}

}  // namespace

void setup() {
  Serial.begin(115200, SERIAL_8N1, SERIAL_TX_ONLY);
  for (const Motor &m : motors) initMotorPins(m);
  for (uint8_t p : SENSE_PINS) pinMode(p, INPUT);

  WiFi.persistent(false);
  WiFi.mode(WIFI_AP);
  WiFi.softAP(AP_SSID);

  server.on("/", [] { server.send_P(200, "text/html", INDEX_HTML); });
  server.on("/api/move", handleMove);
  server.on("/api/stop", handleStop);
  server.on("/api/status", handleStatus);
  server.begin();

  Serial.printf("\nmotor_test ready: join \"%s\", open http://%s\n", AP_SSID,
                WiFi.softAPIP().toString().c_str());
}

void loop() {
  server.handleClient();
  runMotors();
  checkGuards();
}
