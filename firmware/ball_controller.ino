#include <Arduino.h>
#include <ESP8266WebServer.h>
#include <ESP8266WiFi.h>
#include <Wire.h>

#include "config.h"
#include "motor_control.h"

StepDirMotor stepper_x(cfg::PIN_STEPPER_STEP, cfg::PIN_STEPPER_DIR);
ZkBm1Motor zk_bm1(cfg::PIN_ZKBM1_IN1, cfg::PIN_ZKBM1_IN2);
ESP8266WebServer server(80);

struct BalanceState {
  float angle_deg = 0.0f;
  float setpoint_deg = 0.0f;
  float pid_kp = 0.0f;
  float pid_ki = 0.0f;
  float pid_kd = 0.0f;
  bool angle_valid = false;
} balance_state;

int16_t cmd_fb = 0;
int16_t cmd_lr = 0;
uint32_t last_command_ms = 0;
bool watchdog_triggered = false;

// Single-page UI: script is inlined so the browser does not need a second request to /app.js.
// The ESP8266 HTTP server effectively serves one active client at a time; a separate /app.js fetch
// often never completed, so the UI stayed on "Connecting..." with no motor commands.
const char INDEX_HTML[] PROGMEM = R"BCWEB_INLINED(
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, user-scalable=no" />
  <meta http-equiv="Cache-Control" content="no-store" />
  <title>Ball Controller</title>
  <style>
    :root { color-scheme: dark; }
    body { font-family: system-ui, sans-serif; margin: 0; background: #111; color: #eee; }
    main { padding: 1rem; max-width: 760px; margin: 0 auto; }
    h1 { font-size: 1.2rem; margin: 0 0 1rem 0; }
    .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
    .card { background: #1d1d1d; border-radius: 12px; padding: 1rem; }
    label { display: block; margin-bottom: 0.5rem; font-weight: 600; }
    input[type="range"] { width: 100%; }
    .row { display: flex; justify-content: space-between; margin-top: 0.5rem; font-size: 0.95rem; }
    .center { text-align: center; margin-top: 1rem; }
    button { border: 0; border-radius: 10px; padding: 0.8rem 1.2rem; font-weight: 700; }
    .stop { background: #e53935; color: #fff; }
    .muted { color: #9aa0a6; font-size: 0.9rem; }
    @media (max-width: 640px) { .grid { grid-template-columns: 1fr; } }
  </style>
</head>
<body>
  <main>
    <h1>ESP8266 Ball Controller</h1>
    <p class="muted">Forward/backward controls the stepper axis. Left/right controls the ZK-BM1 axis.</p>
    <div class="grid">
      <section class="card">
        <label for="fb">Forward / Backward</label>
        <input id="fb" type="range" min="-100" max="100" value="0" />
        <div class="row"><span>Backward</span><span id="fbValue">0</span><span>Forward</span></div>
      </section>
      <section class="card">
        <label for="lr">Left / Right</label>
        <input id="lr" type="range" min="-100" max="100" value="0" />
        <div class="row"><span>Left</span><span id="lrValue">0</span><span>Right</span></div>
      </section>
    </div>
    <div class="center">
      <button id="stop" class="stop">Emergency Stop</button>
      <p id="status" class="muted">Connecting...</p>
    </div>
  </main>
<script>
(function() {
  var fb = document.getElementById("fb");
  var lr = document.getElementById("lr");
  var fbValue = document.getElementById("fbValue");
  var lrValue = document.getElementById("lrValue");
  var statusEl = document.getElementById("status");
  var stopBtn = document.getElementById("stop");
  if (!fb || !lr || !statusEl) {
    if (statusEl) statusEl.textContent = "UI init failed";
    return;
  }
  var inFlight = false;
  var lastSend = 0;
  var sendIntervalMs = 40;
  var requestTimeoutMs = 2500;
  function centerSliderOnRelease(slider) {
    var center = function() { slider.value = "0"; };
    slider.addEventListener("touchend", center);
    slider.addEventListener("mouseup", center);
    slider.addEventListener("mouseleave", function() {
      if (document.activeElement !== slider) center();
    });
  }
  centerSliderOnRelease(fb);
  centerSliderOnRelease(lr);
  function updateLabels() {
    fbValue.textContent = fb.value;
    lrValue.textContent = lr.value;
  }
  function controlQueryUrl() {
    return "/api/control?fb=" + encodeURIComponent(fb.value) + "&lr=" + encodeURIComponent(lr.value);
  }
  function sendControl() {
    var now = Date.now();
    if (now - lastSend < sendIntervalMs) return;
    if (inFlight) return;
    lastSend = now;
    inFlight = true;
    var ac = new AbortController();
    var t = setTimeout(function() { ac.abort(); }, requestTimeoutMs);
    fetch(controlQueryUrl(), { method: "GET", cache: "no-store", signal: ac.signal })
      .then(function(res) {
        clearTimeout(t);
        if (!res.ok) throw new Error("HTTP " + res.status);
        return res.json();
      })
      .then(function(data) {
        var tos = (data && data.timeoutMs != null) ? data.timeoutMs : "?";
        statusEl.textContent = "Connected | timeout " + tos + "ms";
      })
      .catch(function(err) {
        try { clearTimeout(t); } catch (e) {}
        statusEl.textContent = (err && err.name === "AbortError") ? "Request timed out" : "Connection error";
      })
      .then(function() {
        inFlight = false;
      });
  }
  fb.addEventListener("input", function() { updateLabels(); sendControl(); });
  lr.addEventListener("input", function() { updateLabels(); sendControl(); });
  stopBtn.addEventListener("click", function() {
    fb.value = "0";
    lr.value = "0";
    updateLabels();
    var ac2 = new AbortController();
    var t2 = setTimeout(function() { ac2.abort(); }, requestTimeoutMs);
    fetch("/api/stop", { method: "GET", cache: "no-store", signal: ac2.signal })
      .then(function() {
        try { clearTimeout(t2); } catch (e2) {}
        statusEl.textContent = "Stopped";
      })
      .catch(function() {
        try { clearTimeout(t2); } catch (e2) {}
        statusEl.textContent = "Stop failed";
      });
  });
  setInterval(sendControl, sendIntervalMs);
  updateLabels();
  sendControl();
})();
</script>
</body>
</html>
)BCWEB_INLINED";

bool readMpu6050Angle(float* angle_deg) {
  // Placeholder for phase 2. Keep API now so PID integration is trivial later.
  if (angle_deg == nullptr) {
    return false;
  }
  *angle_deg = 0.0f;
  return false;
}

void stopAllMotors() {
  cmd_fb = 0;
  cmd_lr = 0;
  stepper_x.stop();
  zk_bm1.stop();
}

int16_t parsePercentArg(const String& key) {
  if (!server.hasArg(key)) {
    return 0;
  }
  return constrain(server.arg(key).toInt(), cfg::CMD_MIN, cfg::CMD_MAX);
}

void applyCommands() {
  stepper_x.setCommand(cmd_fb);
  zk_bm1.setCommand(cmd_lr);
}

String makeStatusJson() {
  String json = "{";
  json += "\"fb\":";
  json += cmd_fb;
  json += ",\"lr\":";
  json += cmd_lr;
  json += ",\"timeoutMs\":";
  json += cfg::COMMAND_TIMEOUT_MS;
  json += ",\"watchdog\":";
  json += (watchdog_triggered ? "true" : "false");
  json += ",\"angleValid\":";
  json += (balance_state.angle_valid ? "true" : "false");
  json += "}";
  return json;
}

void applyControlFromRequest() {
  cmd_fb = parsePercentArg("fb");
  cmd_lr = parsePercentArg("lr");
  applyCommands();
  last_command_ms = millis();
  watchdog_triggered = false;
  server.send(200, "application/json", makeStatusJson());
}

void sendIndexHtml() {
  server.sendHeader("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0");
  server.send_P(200, "text/html", INDEX_HTML);
}

void setupRoutes() {
  server.on("/", HTTP_GET, sendIndexHtml);
  // Legacy: old builds loaded /app.js; keep so bookmarks still get a 204 instead of 404 noise.
  server.on("/app.js", HTTP_GET, []() { server.send(204, "text/plain", ""); });

  server.on("/api/status", HTTP_GET, []() {
    server.send(200, "application/json", makeStatusJson());
  });

  server.on("/api/control", HTTP_ANY, []() {
    if (server.method() == HTTP_GET || server.method() == HTTP_POST) {
      applyControlFromRequest();
    } else {
      server.send(405, "text/plain", "use GET or POST");
    }
  });

  server.on("/api/stop", HTTP_ANY, []() {
    if (server.method() == HTTP_GET || server.method() == HTTP_POST) {
      stopAllMotors();
      last_command_ms = millis();
      watchdog_triggered = false;
      server.send(200, "application/json", makeStatusJson());
    } else {
      server.send(405, "text/plain", "use GET or POST");
    }
  });

  server.onNotFound([]() {
    server.send(404, "application/json", "{\"error\":\"not_found\"}");
  });
}

void setupI2c() {
  if (cfg::USE_FALLBACK_I2C_PINS) {
    Wire.begin(cfg::PIN_I2C_SDA_FALLBACK, cfg::PIN_I2C_SCL_FALLBACK);
    Serial.println("I2C fallback pins enabled.");
  } else {
    Wire.begin(cfg::PIN_I2C_SDA, cfg::PIN_I2C_SCL);
    Serial.println("I2C on D3/D4 (GPIO0/GPIO2) enabled.");
  }
}

void setup() {
  Serial.begin(cfg::SERIAL_BAUD);
  delay(100);
  Serial.println();
  Serial.println(F("BallController: boot (Serial @ 115200)"));

  stepper_x.begin();
  zk_bm1.begin();
  stopAllMotors();

  setupI2c();

  WiFi.mode(WIFI_AP);
  const bool ap_ok = WiFi.softAP(cfg::AP_SSID);
  if (ap_ok) {
    Serial.print("AP started. IP: ");
    Serial.println(WiFi.softAPIP());
  } else {
    Serial.println("AP start failed.");
  }

  setupRoutes();
  server.begin();
  last_command_ms = millis();
}

void loop() {
  server.handleClient();

  const uint32_t now_ms = millis();
  if (now_ms - last_command_ms > cfg::COMMAND_TIMEOUT_MS) {
    if (!watchdog_triggered) {
      Serial.println("Command timeout -> stop all motors.");
      watchdog_triggered = true;
    }
    stopAllMotors();
  }

  float angle = 0.0f;
  balance_state.angle_valid = readMpu6050Angle(&angle);
  if (balance_state.angle_valid) {
    balance_state.angle_deg = angle;
  }

  const uint32_t now_us = micros();
  stepper_x.update(now_us);
  zk_bm1.update(now_us);
}
