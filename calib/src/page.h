#pragma once

#include <Arduino.h>
#include <pgmspace.h>

static const char PAGE_HTML[] PROGMEM = R"PAGE(<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Ball calibration</title>
<style>
:root { color-scheme: dark; }
body { font-family: system-ui, sans-serif; margin: 0; background: #111; color: #eee; }
main { padding: 1rem; max-width: 640px; margin: 0 auto; }
h1 { font-size: 1.2rem; margin: 0 0 0.3rem 0; }
h2 { font-size: 1rem; margin: 0 0 0.4rem 0; }
p, li { font-size: 0.9rem; line-height: 1.4; }
.hint { color: #9aa0a6; font-size: 0.82rem; }
.box { background: #181818; border: 1px solid #2c2c2c; border-radius: 10px; padding: 0.8rem 0.9rem; margin: 0.8rem 0; }
button { border: 0; border-radius: 8px; padding: 0.6rem 1.1rem; font-weight: 700; background: #2e7d32; color: #fff; font-size: 0.95rem; cursor: pointer; }
button.stop { background: #b03030; font-size: 1.1rem; padding: 0.8rem 1.6rem; }
button.grey { background: #455a64; }
button:disabled { background: #444; cursor: default; }
.row { display: flex; gap: 0.5rem; flex-wrap: wrap; align-items: center; }
.live { font-variant-numeric: tabular-nums; font-size: 0.85rem; color: #ccc; margin-top: 0.4rem; }
.ok { color: #6fcf73; } .bad { color: #ef6b6b; }
label { font-size: 0.82rem; color: #ccc; display: inline-flex; flex-direction: column; gap: 0.15rem; }
input, select { padding: 0.35rem; border-radius: 6px; border: 1px solid #444; background: #1e1e1e; color: #eee; font-size: 0.85rem; width: 5.5rem; }
table { border-collapse: collapse; width: 100%; margin-top: 0.5rem; font-size: 0.85rem; font-variant-numeric: tabular-nums; }
th, td { text-align: left; padding: 0.2rem 0.4rem; border-bottom: 1px solid #2a2a2a; }
th { color: #9aa0a6; font-weight: 500; }
#runBox { display: none; border-color: #2e7d32; }
#phase { font-size: 1.15rem; font-weight: 700; margin: 0.3rem 0; }
.bar { height: 8px; background: #2a2a2a; border-radius: 4px; overflow: hidden; }
.bar div { height: 100%; width: 0; background: #2e7d32; }
pre { white-space: pre-wrap; word-break: break-all; font-size: 0.75rem; background: #0c0c0c; padding: 0.5rem; border-radius: 6px; max-height: 260px; overflow: auto; }
ol { padding-left: 1.2rem; margin: 0.3rem 0; }
.stick-base {
  width: min(280px, 86vw); height: min(280px, 86vw); border-radius: 50%;
  background: radial-gradient(circle at 35% 30%, #2a2a2a, #1a1a1a 65%);
  border: 2px solid #333; position: relative; touch-action: none; user-select: none; margin: 0.4rem auto;
}
.stick-cross-h, .stick-cross-v { position: absolute; background: #2c2c2c; }
.stick-cross-h { left: 16px; right: 16px; top: 50%; height: 1px; transform: translateY(-50%); }
.stick-cross-v { top: 16px; bottom: 16px; left: 50%; width: 1px; transform: translateX(-50%); }
.stick-knob {
  width: 70px; height: 70px; border-radius: 50%;
  background: radial-gradient(circle at 35% 30%, #8d8d8d, #626262 65%);
  border: 2px solid #4a4a4a; position: absolute; left: 50%; top: 50%;
  transform: translate(-50%, -50%); pointer-events: none;
}
</style>
</head>
<body>
<main>
  <h1>Ball calibration tests</h1>
  <p class="hint">Every test drives a fixed sequence, records the MPU6050 at 100 Hz and works out the result on the ball. The right column is what the digital twin predicts for the same test (only for the preset speeds).</p>

  <div class="box">
    <div class="row">
      <button class="stop" id="stop">STOP</button>
      <button class="grey" id="home">Home weight</button>
      <label>Floor <select id="floor"><option value="hard">Hard floor</option><option value="carpet">Carpet</option></select></label>
    </div>
    <div class="live" id="live">Connecting…</div>
  </div>

  <div class="box" id="stickBox">
    <h2>Stick</h2>
    <p>Up drives forward, down drives back. The stick sets the speed, up to 1800 steps/s, and the pendulum is held at the lean that acceleration needs. Right moves the weight toward button A. Let go and it brakes to a stop. STOP cuts the motors immediately.</p>
    <div id="stickBase" class="stick-base">
      <div class="stick-cross-h"></div>
      <div class="stick-cross-v"></div>
      <div id="stickKnob" class="stick-knob"></div>
    </div>
    <p class="hint" id="stickReadout">centred</p>
  </div>

  <div class="box" id="runBox">
    <div class="hint" id="runName"></div>
    <div id="phase"></div>
    <div class="bar"><div id="bar"></div></div>
  </div>

  <div class="box">
    <h2>Before you start</h2>
    <ol>
      <li>Ball fully assembled and closed, battery charged. Write down the battery voltage.</li>
      <li>Weight homes by itself after power-on (status shows <b>weight ok</b>). If not, press <i>Home weight</i>.</li>
      <li>Flat floor with about <b>3 m × 3 m free</b>. The twin says the ball curves a lot when driving "straight" (its weight sits slightly off-centre), so don't use a narrow hallway. Mark the start point with tape.</li>
      <li>Do the tests in order. Repeat a test 2–3 times if the numbers jump around.</li>
      <li>Afterwards press <i>Copy all results</i> at the bottom and send them to me. If you can, also download the raw data of one drive test.</li>
    </ol>
  </div>

  <div class="box" data-test="rest">
    <h2>1. Rest (10 s)</h2>
    <p>Put the ball on the floor and don't touch it or the table/floor around it. Measures the sensor noise, gyro offset and how the board is mounted.</p>
    <div class="row"><button data-start="rest">Start</button></div>
    <div class="out"></div>
  </div>

  <div class="box" data-test="rock">
    <h2>2. Rocking (15 s)</h2>
    <p>Ball on the floor. Press Start and keep it still for the first second. Then put one hand on top, <b>roll it about 5 cm forward</b> (a sixth of a turn), hold it there for a second and <b>let go</b>. Hands off until the test ends. Do it on the hard floor.</p>
    <p class="hint">Measures how fast the pendulum swings (centre of mass depth) and how much rolling resistance takes away per swing.</p>
    <div class="row"><button data-start="rock">Start</button></div>
    <div class="out"></div>
  </div>

  <div class="box" data-test="weight">
    <h2>3. Weight shift standing (13 s)</h2>
    <p>Ball on the floor, nothing touching it. The weight moves to the button-B end, then to the button-A end, then back to the centre (4 s each). The ball leans and rolls a bit sideways.</p>
    <div class="row"><button data-start="weight">Start</button></div>
    <div class="out"></div>
  </div>

  <div class="box" data-test="drive">
    <h2>4. Straight drive</h2>
    <p>Ball at the start mark, pointing into the free space. The weight starts about 8 mm toward button B, because centred it curves right, and then trims that offset while driving to hold the heading. It speeds up, cruises, slows down, and stays still for 5 s while the pendulum swings out. Catch it only if it heads into something (press STOP).</p>
    <div class="row">
      <label>Accel steps/s² <input id="dA" type="number" value="250" step="50" /></label>
      <label>Speed steps/s <input id="dV" type="number" value="400" step="50" /></label>
      <label>Cruise s <input id="dC" type="number" value="4" step="0.5" /></label>
      <label>Direction <select id="dDir"><option value="1">Forward</option><option value="-1">Backward</option></select></label>
    </div>
    <div class="row" style="margin-top:0.5rem">
      <button class="grey" data-preset="250,300">250 / 300</button>
      <button class="grey" data-preset="250,400">250 / 400</button>
      <button class="grey" data-preset="250,600">250 / 600</button>
      <button class="grey" data-preset="400,400">400 / 400</button>
    </div>
    <p class="hint" id="dInfo"></p>
    <div class="row"><button data-start="drive">Start</button></div>
    <p class="hint">The result says whether step pulses left the board, and whether the pendulum turned. Pulses with no turn means the motor was driven but the shell did not follow: a harsh buzz is a stalled motor (Vref too low, or the pinion jammed), a smooth whine is the pinion spinning without the ring teeth. No pulses means the STEP wire is not reaching the driver.</p>
    <div class="out"></div>
  </div>

  <div class="box" data-test="hold">
    <h2>6. Hold the push</h2>
    <p>Ball at the start mark, pointing into free space. Instead of a fixed step speed, the motor raises and lowers its step rate to keep the pendulum leaned forward, where it pushes the hardest, instead of letting it swing through and fall back. About 6 s of driving, then it stops. Catch it if it heads into something.</p>
    <div class="row"><button data-start="hold">Start</button></div>
    <div class="out"></div>
  </div>

  <div class="box" data-test="turn">
    <h2>5. Turn</h2>
    <p>Needs about 1.5 m × 1.5 m. The ball drives straight, then the weight goes fully to one side for a few seconds, then back to the centre, then it stops.</p>
    <div class="row">
      <label>Speed steps/s <input id="tV" type="number" value="300" step="50" /></label>
      <label>Weight side <select id="tSide"><option value="1">+x (button A)</option><option value="-1">−x (button B)</option></select></label>
      <label>Turn s <input id="tD" type="number" value="6" step="1" /></label>
    </div>
    <div class="row" style="margin-top:0.5rem"><button data-start="turn">Start</button></div>
    <div class="out"></div>
  </div>

  <div class="box">
    <h2>All results</h2>
    <div class="row">
      <button class="grey" id="copy">Copy all results</button>
      <a href="/api/csv" download="calib_last.csv"><button class="grey" type="button">Download raw data of the last test (CSV)</button></a>
    </div>
    <pre id="log">[]</pre>
  </div>
</main>
<script>
const $ = (id) => document.getElementById(id);
const M_PER_STEP = 2 * Math.PI * 0.0975 / (200 * 3.75);

// Twin predictions: python3 calib/test/twin_predictions.py (the ESP's analysis run on twin recordings).
const TWIN = {
  hard: {
    rock: {"periodS": 2.08, "lossPerHalfSwingDeg": 14.7},
    weight: {"rollMinusDeg": -26.7, "rollPlusDeg": 28.4, "rollBackDeg": -1.0, "degPerMm": 1.352},
    drive: {
      "250,300": {"peakSpeedUpDeg": 40.4, "cruiseTiltDeg": 7.8, "cruiseSwingDeg": 58.0, "peakAfterStopDeg": 35.4, "calmAfterS": 4.2, "curveDeg": 109},
      "250,400": {"peakSpeedUpDeg": 40.7, "cruiseTiltDeg": 9.3, "cruiseSwingDeg": 58.6, "peakAfterStopDeg": 44.3, "calmAfterS": 4.3, "curveDeg": 113},
      "250,600": {"peakSpeedUpDeg": 40.7, "cruiseTiltDeg": 8.1, "cruiseSwingDeg": 10.8, "peakAfterStopDeg": 21.6, "calmAfterS": 3.6, "curveDeg": 119},
      "400,400": {"peakSpeedUpDeg": 58.7, "cruiseTiltDeg": 11.6, "cruiseSwingDeg": 97.9, "peakAfterStopDeg": 29.7, "calmAfterS": 3.3, "curveDeg": 124},
    },
    turn: {"300": {"yawRateDps": 52.2, "rollInTurnDeg": 26.5, "radiusM": 0.27}},
  },
  carpet: {
    rock: {"periodS": null, "lossPerHalfSwingDeg": null},
    weight: {"rollMinusDeg": -14.5, "rollPlusDeg": 16.6, "rollBackDeg": 8.6, "degPerMm": 0.765},
    drive: {
      "250,300": {"peakSpeedUpDeg": 78.1, "cruiseTiltDeg": 41.3, "cruiseSwingDeg": 75.7, "peakAfterStopDeg": 19.5, "calmAfterS": 4.6, "curveDeg": 106},
      "250,400": {"peakSpeedUpDeg": 86.8, "cruiseTiltDeg": 48.7, "cruiseSwingDeg": 95.0, "peakAfterStopDeg": 47.7, "calmAfterS": 2.0, "curveDeg": 146},
      "250,600": {"peakSpeedUpDeg": 87.9, "cruiseTiltDeg": 40.7, "cruiseSwingDeg": 83.2, "peakAfterStopDeg": 57.3, "calmAfterS": 2.2, "curveDeg": 149},
      "400,400": {"peakSpeedUpDeg": 103.9, "cruiseTiltDeg": 52.5, "cruiseSwingDeg": 121.4, "peakAfterStopDeg": 54.6, "calmAfterS": 1.9, "curveDeg": 135},
    },
    turn: {"300": {"yawRateDps": 58.9, "rollInTurnDeg": 20.5, "radiusM": 0.24}},
  },
};

const ROWS = {
  rest: [["Gravity measured", "gravityG", "g"], ["Accel noise", "accNoiseMg", "mg"], ["Gyro noise", "gyroNoiseDps", "°/s"],
    ["Gyro offset x/y/z", "gyroBias", "°/s"], ["Up direction in sensor axes", "up", ""],
    ["Firmware pitch formula at rest", "pitchRaw", "°"], ["Firmware roll formula at rest", "rollRaw", "°"]],
  rock: [["Swing period", "periodS", "s"], ["Amplitude lost per half swing", "lossPerHalfSwingDeg", "°"],
    ["Half swings (peak to peak)", "halfSwingsDeg", "°"], ["Half periods", "halfPeriodsS", "s"],
    ["Ratio per half swing", "ratioPerHalfSwing", ""], ["Axle in sensor axes", "axis", ""]],
  weight: [["Roll, weight at B end", "rollMinusDeg", "°"], ["Roll, weight at A end", "rollPlusDeg", "°"], ["Roll, back at centre", "rollBackDeg", "°"],
    ["Shift at B end", "shiftMinusMm", "mm"], ["Shift at A end", "shiftPlusMm", "mm"], ["Roll per mm", "degPerMm", "°/mm"], ["Travel", "travelSteps", "steps"]],
  drive: [["What happened", "driveResult", ""], ["Step pulses sent", "stepsPulsed", ""], ["Pendulum turned", "pendulumTurnDeg", "°"],
    ["Peak swing while speeding up", "peakSpeedUpDeg", "°"], ["Mean tilt while cruising", "cruiseTiltDeg", "°"],
    ["Swing while cruising (peak to peak)", "cruiseSwingDeg", "°"], ["Peak swing after stopping", "peakAfterStopDeg", "°"],
    ["Calm (< 3°) after", "calmAfterS", "s"], ["Curve while driving straight", "curveDeg", "°", "curvesTo"],
    ["Weight shift used", "steerMeanMm", "mm"], ["Largest weight move", "steerPeakSteps", "steps"],
    ["Shaking while cruising", "vibrationDps", "°/s"],
    ["Commanded distance", "commandedDistM", "m"], ["Commanded speed", "speedMs", "m/s"], ["Axle in sensor axes", "axis", ""]],
  hold: [["What happened", "driveResult", ""], ["Lean while holding", "holdMeanDeg", "°"],
    ["Swing while holding", "holdSwingDeg", "°"], ["Lowest lean while holding", "holdMinDeg", "°"],
    ["Fastest step rate", "peakSps", "steps/s"], ["Angle at the end", "endAngleDeg", "°"],
    ["Curve", "curveDeg", "°", "curvesTo"], ["Weight shift used", "steerMeanMm", "mm"],
    ["Pendulum turned", "pendulumTurnDeg", "°"], ["Step pulses sent", "stepsPulsed", ""]],
  turn: [["Turn rate", "yawRateDps", "°/s", "turnsTo"], ["Lean in the turn", "rollInTurnDeg", "°"], ["Turn radius", "radiusM", "m"], ["Heading change", "headingChangeDeg", "°"]],
};

let results = [];
let seq = -1;
let busy = false;

function fmt(v) {
  if (Array.isArray(v)) return v.join(", ");
  if (v === null || v === undefined) return "–";
  return String(v);
}

function twinFor(r) {
  const t = TWIN[r.floor] || TWIN.hard;
  if (r.test === "drive") return t.drive[`${r.accel},${r.speed}`] || {};
  if (r.test === "turn") return t.turn[String(r.speed)] || {};
  return t[r.test] || {};
}

function render() {
  for (const box of document.querySelectorAll("[data-test]")) {
    const kind = box.dataset.test;
    const mine = results.filter((r) => r.test === kind);
    const out = box.querySelector(".out");
    if (!mine.length) { out.innerHTML = ""; continue; }
    const r = mine[mine.length - 1];
    if (r.aborted) { out.innerHTML = `<p class="bad">Last run was stopped early.</p>`; continue; }
    const tw = twinFor(r);
    let extra = "";
    if (kind === "drive") extra = ` – accel ${r.accel}, speed ${r.speed}, ${r.dir > 0 ? "forward" : "backward"}`;
    if (kind === "turn") extra = ` – speed ${r.speed}, weight ${r.side > 0 ? "+x" : "−x"}`;
    let h = `<p class="hint">Last run (${mine.length} so far, floor: ${r.floor}${extra}), ${r.samples} samples at ${r.rateHz} Hz</p>`;
    h += `<table><tr><th></th><th>Measured</th><th>Twin</th></tr>`;
    for (const [label, key, unit, dirKey] of ROWS[kind]) {
      if (!(key in r)) continue;
      const dir = dirKey && r[dirKey] ? ` (${r[dirKey]})` : "";
      h += `<tr><td>${label}</td><td>${fmt(r[key])} ${unit}${dir}</td><td>${key in tw ? fmt(tw[key]) + " " + (typeof tw[key] === "number" ? unit : "") : ""}</td></tr>`;
    }
    out.innerHTML = h + "</table>";
  }
  $("log").textContent = results.map((r) => JSON.stringify(r)).join("\n") || "[]";
}

async function api(path) {
  const r = await fetch(path, { cache: "no-store" });
  return r.json();
}

async function poll() {
  try {
    const s = await api("/api/status");
    const imu = s.imu ? `<span class="ok">IMU ok</span> (${s.imuRate} Hz)` : `<span class="bad">IMU missing</span>`;
    const home = s.home === "ok" ? `<span class="ok">weight ok</span>` : s.home === "failed" ? `<span class="bad">weight homing failed</span>` : `weight ${s.home}`;
    const g = s.gyro.map((v) => v.toFixed(1)).join(" / ");
    $("live").innerHTML = `${imu} · ${home} · tilt from rest ${s.haveRest ? s.tiltFromRest + "°" : "(do test 1)"} · gyro ${g} °/s · main ${s.mainSps} steps/s · weight ${s.weightMm} mm`;
    busy = s.running !== "none";
    $("runBox").style.display = busy ? "block" : "none";
    if (busy) {
      $("runName").textContent = `Running: ${s.running}  ${s.t.toFixed(1)} / ${s.T.toFixed(1)} s`;
      $("phase").textContent = s.phase;
      $("bar").style.width = `${Math.min(100, (100 * s.t) / s.T)}%`;
    }
    for (const b of document.querySelectorAll("[data-start]")) b.disabled = busy || !s.imu;
    $("stickBase").style.pointerEvents = busy || !s.imu ? "none" : "";
    $("stickBase").style.opacity = busy || !s.imu ? "0.45" : "";
    if (!stickActive && s.lean != null) $("stickReadout").textContent = `lean ${Number(s.lean).toFixed(0)}° · main ${s.mainSps} steps/s · weight ${s.weightMm} mm`;
    if (s.seq !== seq) {
      seq = s.seq;
      results = await api("/api/results");
      render();
    }
  } catch (e) {
    $("live").innerHTML = `<span class="bad">No connection to the ball</span>`;
  }
  setTimeout(poll, 400);
}

function driveInfo() {
  const A = +$("dA").value, V = +$("dV").value, C = +$("dC").value;
  const d = V * (C + V / A) * M_PER_STEP;
  $("dInfo").textContent = `Top speed ${(V * M_PER_STEP).toFixed(2)} m/s, distance ${d.toFixed(2)} m, takes ${(0.8 + 2 * V / A + C + 5).toFixed(1)} s.`;
}

for (const b of document.querySelectorAll("[data-preset]")) {
  b.addEventListener("click", () => {
    const [A, V] = b.dataset.preset.split(",");
    $("dA").value = A;
    $("dV").value = V;
    driveInfo();
  });
}
["dA", "dV", "dC"].forEach((id) => $(id).addEventListener("input", driveInfo));
driveInfo();

for (const b of document.querySelectorAll("[data-start]")) {
  b.addEventListener("click", async () => {
    const k = b.dataset.start;
    let q = `test=${k}&floor=${$("floor").value}`;
    if (k === "drive") q += `&A=${$("dA").value}&V=${$("dV").value}&C=${$("dC").value}&dir=${$("dDir").value}`;
    if (k === "turn") q += `&V=${$("tV").value}&side=${$("tSide").value}&D=${$("tD").value}&A=250`;
    const r = await api(`/api/start?${q}`);
    if (r.error) alert(r.error);
  });
}
const stickBase = $("stickBase");
const stickKnob = $("stickKnob");
const STICK_R = 110;
const STICK_DEAD = 12;
let stickX = 0, stickY = 0, stickActive = false, stickSentAt = 0, stickBusy = false, stickAgain = false, stickTimer = 0;
function placeKnob() {
  const x = (stickX / 100) * STICK_R;
  const y = (-stickY / 100) * STICK_R;
  stickKnob.style.transform = `translate(calc(-50% + ${x}px), calc(-50% + ${y}px))`;
}
function sendStick() {
  const now = Date.now();
  if (stickBusy) { stickAgain = true; return; }
  const wait = 50 - (now - stickSentAt);
  if (wait > 0) { clearTimeout(stickTimer); stickTimer = setTimeout(sendStick, wait); return; }
  stickSentAt = now;
  stickBusy = true;
  const x = stickX, y = stickY;
  fetch(`/api/stick?x=${x}&y=${y}`, { cache: "no-store" })
    .catch(() => {})
    .finally(() => {
      stickBusy = false;
      if (stickAgain || stickX !== x || stickY !== y) { stickAgain = false; sendStick(); }
    });
}
function stickFrom(cx, cy) {
  const r = stickBase.getBoundingClientRect();
  let dx = cx - (r.left + r.width / 2);
  let dy = cy - (r.top + r.height / 2);
  const m = Math.hypot(dx, dy);
  const limit = r.width / 2 - 36;
  if (m > limit && m > 0) { dx *= limit / m; dy *= limit / m; }
  const nx = Math.round((dx / limit) * 100);
  const ny = Math.round((-dy / limit) * 100);
  stickX = nx > -STICK_DEAD && nx < STICK_DEAD ? 0 : Math.max(-100, Math.min(100, nx));
  stickY = ny > -STICK_DEAD && ny < STICK_DEAD ? 0 : Math.max(-100, Math.min(100, ny));
  placeKnob();
  $("stickReadout").textContent = stickX === 0 && stickY === 0 ? "centred" : `forward ${stickY} · right ${stickX}`;
  sendStick();
}
function stickCenter() {
  stickX = 0; stickY = 0;
  placeKnob();
  $("stickReadout").textContent = "centred";
  sendStick();
}
stickBase.addEventListener("pointerdown", (e) => {
  if (busy) return;
  stickActive = true;
  stickBase.setPointerCapture(e.pointerId);
  stickFrom(e.clientX, e.clientY);
});
stickBase.addEventListener("pointermove", (e) => { if (stickActive) stickFrom(e.clientX, e.clientY); });
function stickUp(e) {
  if (!stickActive) return;
  stickActive = false;
  try { stickBase.releasePointerCapture(e.pointerId); } catch (err) {}
  stickCenter();
}
stickBase.addEventListener("pointerup", stickUp);
stickBase.addEventListener("pointercancel", stickUp);
stickBase.addEventListener("lostpointercapture", () => { if (stickActive) { stickActive = false; stickCenter(); } });
$("stop").addEventListener("click", () => { stickActive = false; stickX = 0; stickY = 0; placeKnob(); api("/api/stop"); });
$("home").addEventListener("click", () => api("/api/home"));
$("copy").addEventListener("click", async () => {
  const text = $("log").textContent;
  try {
    await navigator.clipboard.writeText(text);
    $("copy").textContent = "Copied";
  } catch (e) {
    const r = document.createRange();
    r.selectNodeContents($("log"));
    getSelection().removeAllRanges();
    getSelection().addRange(r);
    $("copy").textContent = "Selected – press copy";
  }
  setTimeout(() => ($("copy").textContent = "Copy all results"), 2000);
});
poll();
</script>
</body>
</html>
)PAGE";
