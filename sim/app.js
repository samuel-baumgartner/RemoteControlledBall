(function () {
  "use strict";
  const BS = window.BallSim;
  const P = window.BALL_PARAMS;
  const CMP = window.BallCompare;
  const $ = (id) => document.getElementById(id);
  const DEG = 180 / Math.PI;

  // ---------------------------------------------------------------- controllers

  const HINTS = {
    fw_default: "Exact copy of serviceControl() with the config.h defaults: pitch limit 90° (never acts), roll PID off, knob X sets the weight position.",
    fw_limit: "Same firmware code with pitch limit 30° and roll PID on. Both use accelerometer-only angles, which read wrong while the ball speeds up or turns.",
    fw_soft: "Firmware as flashed, only MAIN_ACCEL 800 → 250 in config.h.",
    shaped: "No sensors. Every speed and weight move is split into two halves, half a pendulum swing apart, so the second half cancels the swing of the first.",
    lqr: "Also reads the MPU6050 gyro. State feedback on pendulum angle, swing rate and wheel speed; the steering loop moves the weight to damp roll.",
  };
  const LABELS = {
    mainAccel: "Main accel (steps/s²)", mainMax: "Main max speed (steps/s)", fbMax: "FB max %",
    wsAccel: "Weight accel (steps/s²)", wsMax: "Weight max speed (steps/s)",
    plTh: "Pitch limit °", plKp: "Pitch limit Kp", plKi: "Pitch limit Ki", plKd: "Pitch limit Kd",
    rollPid: "Roll PID enabled", rollKp: "Roll Kp", rollKi: "Roll Ki", rollKd: "Roll Kd",
    rollSpMax: "Max roll °", rollTh: "Roll limit °", rlKp: "Roll limit Kp", rlKi: "Roll limit Ki", rlKd: "Roll limit Kd",
    zeta: "Pendulum damping ζ", shapeSteer: "Shape steering too", freqScale: "Swing frequency × model",
    topSpeed: "Top speed (steps/s)", maxPitch: "Allowed pitch °", maxPitchRate: "Allowed swing rate °/s",
    speedErr: "Speed error weight", intErr: "Speed integral weight", maxAlphaAcc: "Max shell accel (rad/s²)",
    rollMax: "Roll at full steer °", rollErr: "Allowed roll error °", maxRollRate: "Allowed roll rate °/s",
    shiftErr: "Allowed shift error mm", maxShiftAcc: "Max weight accel (m/s²)", tau: "Accel trust time (s)",
    refAccel: "Speed ramp (top speed per s)",
  };
  const MAKERS = { firmware: BS.firmwareController, shaped: BS.shapedController, lqr: BS.lqrController };

  const ctlSel = $("ctlSel");
  for (const [k, f] of Object.entries(BS.PRESETS)) {
    const o = document.createElement("option");
    o.value = k;
    o.textContent = f().name;
    ctlSel.appendChild(o);
  }
  ctlSel.value = "lqr";

  // ---------------------------------------------------------------- simulation

  let sim = null;
  let controller = BS.PRESETS[ctlSel.value]();
  let paused = false;
  let speedFactor = 1;

  function envFromUi() {
    return Object.assign({}, BS.FLOORS[$("floorSel").value], {
      batteryMass: Number($("battMass").value) / 1000 || 0.08,
      trimSteps: $("trimChk").checked ? "auto" : 0,
      supplyV: Number($("supplyV").value) || 11.1,
      currentLimit: Number($("currentLimit").value) || 1.5,
      mainCoupling: $("meshChk").checked ? 1 : 0,
    });
  }

  function showMotor() {
    const c = sim.model.curve;
    const row = [0, 500, 1000, 1200, 1500, 1800].map((s) => `${s}: ${(c.torqueAt(s) * 100).toFixed(0)}`).join(", ");
    const mesh = sim.env.mainCoupling ? "The pinion is meshed, so this torque turns the shell."
      : "The pinion is not turning the ring: the stepper is commanded, but the ball does not roll (as in the calibration drive).";
    $("motorInfo").textContent = `17HS4401S, full step, ${(c.Iset).toFixed(2)} A per coil: holding ${(c.hold * 100).toFixed(0)} N·cm, ` +
      `stalls above ${c.maxSps} steps/s. Pull-out N·cm at steps/s → ${row}. Vref on R100 A4988 boards = ${(sim.env.currentLimit / 1.25).toFixed(2)} V. ${mesh}`;
  }

  function newSim() {
    sim = new BS.Sim({ controller, env: envFromUi(), historySec: 30 });
    $("trimLabel").textContent = `Weight centre trimmed (${sim.trim} steps) – balances the side-to-side COM offset`;
    showMotor();
  }

  function renderCtlParams() {
    $("ctlHint").textContent = HINTS[ctlSel.value] || "";
    const box = $("ctlParams");
    box.innerHTML = "";
    for (const [k, v] of Object.entries(controller.o)) {
      const lab = document.createElement("label");
      const inp = document.createElement("input");
      inp.dataset.key = k;
      if (typeof v === "boolean") {
        lab.className = "check";
        inp.type = "checkbox";
        inp.checked = v;
        lab.appendChild(inp);
        lab.appendChild(document.createTextNode(" " + (LABELS[k] || k)));
      } else {
        inp.type = "number";
        inp.step = "any";
        inp.value = String(v);
        lab.appendChild(document.createTextNode(LABELS[k] || k));
        lab.appendChild(inp);
      }
      box.appendChild(lab);
    }
  }

  function applyCtlParams() {
    const over = {};
    for (const inp of $("ctlParams").querySelectorAll("input")) {
      over[inp.dataset.key] = inp.type === "checkbox" ? inp.checked : Number(inp.value);
    }
    const make = MAKERS[controller.kind];
    controller = make(controller.name, over);
    sim.setController(controller);
    renderCtlParams();
  }

  ctlSel.addEventListener("change", () => {
    controller = BS.PRESETS[ctlSel.value]();
    sim.setController(controller);
    renderCtlParams();
  });
  $("ctlApply").addEventListener("click", applyCtlParams);
  $("ctlDefaults").addEventListener("click", () => {
    controller = BS.PRESETS[ctlSel.value]();
    sim.setController(controller);
    renderCtlParams();
  });
  ["floorSel", "battMass", "trimChk", "supplyV", "currentLimit", "meshChk"].forEach((id) => $(id).addEventListener("change", newSim));
  $("reset").addEventListener("click", newSim);
  $("pause").addEventListener("click", () => {
    paused = !paused;
    $("pause").textContent = paused ? "Run" : "Pause";
  });
  $("speedSel").addEventListener("change", () => (speedFactor = Number($("speedSel").value)));

  // ---------------------------------------------------------------- joystick (same feel as web/app.js)

  const stickBase = $("stickBase");
  const stickKnob = $("stickKnob");
  const DEAD = 6;
  const R = 110;
  let cmdSteer = 0;
  let cmdDrive = 0;
  let stickActive = false;
  const keys = new Set();

  const dz = (v) => (v > -DEAD && v < DEAD ? 0 : v);

  function setKnob() {
    const x = (cmdSteer / 100) * R;
    const y = (-cmdDrive / 100) * R;
    stickKnob.style.transform = `translate(calc(-50% + ${x}px), calc(-50% + ${y}px))`;
  }

  function setFromClient(cx, cy) {
    const r = stickBase.getBoundingClientRect();
    let dx = cx - (r.left + r.width / 2);
    let dy = cy - (r.top + r.height / 2);
    const m = Math.hypot(dx, dy);
    if (m > R && m > 0) {
      dx *= R / m;
      dy *= R / m;
    }
    cmdSteer = dz(Math.round((dx / R) * 100));
    cmdDrive = dz(Math.round((-dy / R) * 100));
    setKnob();
  }

  function center() {
    cmdSteer = 0;
    cmdDrive = 0;
    setKnob();
  }

  stickBase.addEventListener("pointerdown", (e) => {
    stickActive = true;
    stickBase.setPointerCapture(e.pointerId);
    setFromClient(e.clientX, e.clientY);
  });
  stickBase.addEventListener("pointermove", (e) => {
    if (stickActive) setFromClient(e.clientX, e.clientY);
  });
  function up(e) {
    if (!stickActive) return;
    stickActive = false;
    try {
      stickBase.releasePointerCapture(e.pointerId);
    } catch (_) {}
    center();
  }
  stickBase.addEventListener("pointerup", up);
  stickBase.addEventListener("pointercancel", up);
  stickBase.addEventListener("lostpointercapture", () => {
    stickActive = false;
    center();
  });

  const KEYMAP = { ArrowUp: "u", KeyW: "u", ArrowDown: "d", KeyS: "d", ArrowLeft: "l", KeyA: "l", ArrowRight: "r", KeyD: "r" };
  function keyCmd() {
    if (stickActive) return;
    if (!keys.size) return;
    cmdDrive = (keys.has("u") ? 100 : 0) - (keys.has("d") ? 100 : 0);
    cmdSteer = (keys.has("r") ? 100 : 0) - (keys.has("l") ? 100 : 0);
    setKnob();
  }
  window.addEventListener("keydown", (e) => {
    if (e.target.tagName === "INPUT" || e.target.tagName === "SELECT") return;
    const k = KEYMAP[e.code];
    if (!k) return;
    e.preventDefault();
    keys.add(k);
    keyCmd();
  });
  window.addEventListener("keyup", (e) => {
    const k = KEYMAP[e.code];
    if (!k) return;
    keys.delete(k);
    if (!keys.size && !stickActive) center();
    else keyCmd();
  });

  $("stop").addEventListener("click", () => {
    center();
    keys.clear();
  });

  // ---------------------------------------------------------------- drawing helpers

  function canvasCtx(id) {
    const c = $(id);
    return { c, g: c.getContext("2d"), w: c.width, h: c.height };
  }
  const cvTop = canvasCtx("cvTop");
  const cvSide = canvasCtx("cvSide");
  const cvRear = canvasCtx("cvRear");
  const cvPitch = canvasCtx("cvPitch");
  const cvSpeed = canvasCtx("cvSpeed");
  const cvRoll = canvasCtx("cvRoll");

  const mv = BS.mv;
  const mm3 = (A, B) => A.map((r) => [0, 1, 2].map((j) => r[0] * B[0][j] + r[1] * B[1][j] + r[2] * B[2][j]));
  const rotX = (a) => [[1, 0, 0], [0, Math.cos(a), -Math.sin(a)], [0, Math.sin(a), Math.cos(a)]];

  function hull(pts) {
    const p = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    const lo = [];
    for (const q of p) {
      while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], q) <= 0) lo.pop();
      lo.push(q);
    }
    const hi = [];
    for (let i = p.length - 1; i >= 0; i--) {
      const q = p[i];
      while (hi.length >= 2 && cr(hi[hi.length - 2], hi[hi.length - 1], q) <= 0) hi.pop();
      hi.push(q);
    }
    return lo.slice(0, -1).concat(hi.slice(0, -1));
  }

  const COLORS = { pend: "rgba(160,170,180,0.55)", carriage: "rgba(255,167,38,0.75)" };
  const BOX_COLORS = { frame: "rgba(120,130,140,0.25)", battery: "rgba(255,167,38,0.8)", "weight motor": "rgba(255,193,7,0.7)" };

  // Cross-section view: axis = "side" (forward right) or "rear" (right right).
  function drawSection(cv, pose, heading, axis) {
    const { g, w, h } = cv;
    const k = Math.min(w, h) / 0.27;
    const cx = w / 2;
    const cy = h / 2 - 8;
    const fwd = [Math.sin(heading), Math.cos(heading), 0];
    const right = [Math.cos(heading), -Math.sin(heading), 0];
    const dir = axis === "side" ? fwd : right;
    const proj = (p) => [cx + (p[0] * dir[0] + p[1] * dir[1]) * k, cy - p[2] * k];
    const Rad = P.R;
    g.clearRect(0, 0, w, h);
    g.strokeStyle = "#555";
    g.lineWidth = 2;
    g.beginPath();
    g.moveTo(0, cy + Rad * k);
    g.lineTo(w, cy + Rad * k);
    g.stroke();
    g.fillStyle = "rgba(255,255,255,0.03)";
    g.strokeStyle = "#8a8a8a";
    g.lineWidth = 2.5;
    g.beginPath();
    g.arc(cx, cy, Rad * k, 0, 2 * Math.PI);
    g.fill();
    g.stroke();

    const Rp = pose.Rp;
    const Rs = mm3(Rp, rotX(pose.alpha));
    // shell markers (meridians of the shell, rotate with it)
    g.fillStyle = "#cfd8dc";
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * 2 * Math.PI;
      for (const xs of [-0.05, 0, 0.05]) {
        const r = Math.sqrt(Rad * Rad - xs * xs);
        const p = mv(Rs, [xs, r * Math.cos(a), r * Math.sin(a)]);
        const facing = axis === "side" ? -(p[0] * right[0] + p[1] * right[1]) : -(p[0] * fwd[0] + p[1] * fwd[1]);
        if (facing < 0) continue;
        const s = proj(p);
        g.beginPath();
        g.arc(s[0], s[1], i === 0 ? 4 : 2, 0, 2 * Math.PI);
        g.fillStyle = i === 0 ? "#ff7043" : "#90a4ae";
        g.fill();
      }
    }
    // pendulum and carriage boxes
    const items = P.draw.slice().sort((a) => (a[1] === "frame" ? -1 : 1));
    for (const d of items) {
      const [body, label, x0, x1, y0, y1, z0, z1] = d;
      const sx = body === "carriage" ? pose.s : 0;
      const pts = [];
      for (const x of [x0, x1]) for (const y of [y0, y1]) for (const z of [z0, z1]) pts.push(proj(mv(Rp, [x + sx, y, z])));
      const hl = hull(pts);
      g.beginPath();
      hl.forEach((q, i) => (i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])));
      g.closePath();
      g.fillStyle = BOX_COLORS[label] || COLORS[body];
      g.fill();
      g.strokeStyle = "rgba(0,0,0,0.5)";
      g.lineWidth = 1;
      g.stroke();
    }
    // axle
    const e = [Rp[0][0], Rp[1][0], Rp[2][0]];
    const a1 = proj(e.map((v) => v * Rad));
    const a2 = proj(e.map((v) => -v * Rad));
    g.strokeStyle = "#ffffff";
    g.lineWidth = 2;
    g.beginPath();
    g.moveTo(a1[0], a1[1]);
    g.lineTo(a2[0], a2[1]);
    g.stroke();
    // COM of pendulum + carriage
    const mp = P.pend.m;
    const mc = P.carriage.m;
    const com = [0, 1, 2].map((i) => (mp * P.pend.c[i] + mc * (P.carriage.c[i] + (i === 0 ? pose.s : 0))) / (mp + mc));
    const cs = proj(mv(Rp, com));
    const c0 = proj([0, 0, 0]);
    g.strokeStyle = "#4fc3f7";
    g.lineWidth = 2;
    g.beginPath();
    g.moveTo(c0[0], c0[1]);
    g.lineTo(cs[0], cs[1]);
    g.stroke();
    g.fillStyle = "#4fc3f7";
    g.beginPath();
    g.arc(cs[0], cs[1], 4, 0, 2 * Math.PI);
    g.fill();
    g.fillStyle = "#9aa0a6";
    g.font = "12px system-ui";
    g.fillText(axis === "side" ? "blue: pendulum COM · red dot: shell mark" : "white: axle · orange: battery carriage", 8, h - 8);
  }

  function drawTop(cv, hist, pose) {
    const { g, w, h } = cv;
    const k = 260;
    const last = hist[hist.length - 1];
    const camx = pose.x;
    const camy = pose.y;
    const toS = (x, y) => [w / 2 + (x - camx) * k, h / 2 - (y - camy) * k];
    g.clearRect(0, 0, w, h);
    g.strokeStyle = "#222";
    g.lineWidth = 1;
    const step = 0.25;
    const x0 = Math.floor((camx - w / 2 / k) / step) * step;
    const y0 = Math.floor((camy - h / 2 / k) / step) * step;
    for (let x = x0; x < camx + w / 2 / k; x += step) {
      const s = toS(x, 0);
      g.beginPath();
      g.moveTo(s[0], 0);
      g.lineTo(s[0], h);
      g.stroke();
    }
    for (let y = y0; y < camy + h / 2 / k; y += step) {
      const s = toS(0, y);
      g.beginPath();
      g.moveTo(0, s[1]);
      g.lineTo(w, s[1]);
      g.stroke();
    }
    g.strokeStyle = "#4fc3f7";
    g.lineWidth = 2;
    g.beginPath();
    hist.forEach((q, i) => {
      const s = toS(q.x, q.y);
      if (i) g.lineTo(s[0], s[1]);
      else g.moveTo(s[0], s[1]);
    });
    g.stroke();
    if (!last) return;
    const c = toS(pose.x, pose.y);
    g.fillStyle = "#2a2a2a";
    g.strokeStyle = "#9e9e9e";
    g.lineWidth = 2;
    g.beginPath();
    g.arc(c[0], c[1], P.R * k, 0, 2 * Math.PI);
    g.fill();
    g.stroke();
    const hd = last.heading;
    const f = [Math.sin(hd), Math.cos(hd)];
    const r = [Math.cos(hd), -Math.sin(hd)];
    g.strokeStyle = "#fff";
    g.beginPath();
    g.moveTo(c[0] - r[0] * P.R * k, c[1] + r[1] * P.R * k);
    g.lineTo(c[0] + r[0] * P.R * k, c[1] - r[1] * P.R * k);
    g.stroke();
    g.strokeStyle = "#81c784";
    g.lineWidth = 3;
    g.beginPath();
    g.moveTo(c[0], c[1]);
    g.lineTo(c[0] + f[0] * P.R * k * 1.5, c[1] - f[1] * P.R * k * 1.5);
    g.stroke();
    const sOff = pose.s * k * 2;
    g.fillStyle = "#ffa726";
    g.beginPath();
    g.arc(c[0] + r[0] * sOff, c[1] - r[1] * sOff, 5, 0, 2 * Math.PI);
    g.fill();
    g.fillStyle = "#9aa0a6";
    g.font = "12px system-ui";
    g.fillText(`distance ${sim.dist.toFixed(2)} m · t ${sim.t.toFixed(1)} s`, 8, h - 8);
  }

  const WINDOW = 12;
  function drawChart(cv, hist, series, minRange) {
    const { g, w, h } = cv;
    g.clearRect(0, 0, w, h);
    if (!hist.length) return;
    const tEnd = hist[hist.length - 1].t;
    const data = hist.filter((q) => q.t > tEnd - WINDOW);
    let lo = Infinity;
    let hi = -Infinity;
    for (const s of series) for (const q of data) {
      const v = s.f(q);
      if (v == null || !isFinite(v)) continue;
      lo = Math.min(lo, v);
      hi = Math.max(hi, v);
    }
    const mid = (lo + hi) / 2;
    const half = Math.max((hi - lo) / 2 * 1.1, minRange / 2);
    lo = mid - half;
    hi = mid + half;
    const pl = 42;
    const X = (t) => pl + ((t - (tEnd - WINDOW)) / WINDOW) * (w - pl - 6);
    const Y = (v) => 6 + (1 - (v - lo) / (hi - lo)) * (h - 18);
    g.strokeStyle = "#2a2a2a";
    g.fillStyle = "#777";
    g.font = "11px system-ui";
    g.lineWidth = 1;
    const tick = niceStep((hi - lo) / 4);
    for (let v = Math.ceil(lo / tick) * tick; v <= hi; v += tick) {
      g.beginPath();
      g.moveTo(pl, Y(v));
      g.lineTo(w, Y(v));
      g.stroke();
      g.fillText(String(+v.toFixed(2)), 4, Y(v) + 4);
    }
    for (const s of series) {
      g.strokeStyle = s.color;
      g.lineWidth = s.width || 1.6;
      g.beginPath();
      let started = false;
      for (const q of data) {
        const v = s.f(q);
        if (v == null || !isFinite(v)) continue;
        if (started) g.lineTo(X(q.t), Y(v));
        else {
          g.moveTo(X(q.t), Y(v));
          started = true;
        }
      }
      g.stroke();
    }
  }
  function niceStep(x) {
    const p = 10 ** Math.floor(Math.log10(x || 1));
    const m = x / p;
    return (m < 1.5 ? 1 : m < 3.5 ? 2 : m < 7.5 ? 5 : 10) * p;
  }

  const vTop = (600 * 2 * Math.PI) / P.stepsPerRev / P.gear * P.R;

  function updateReadouts(h) {
    $("cmdDrive").textContent = String(cmdDrive);
    $("cmdSteer").textContent = String(cmdSteer);
    if (!h) return;
    $("vSpeed").textContent = h.speed.toFixed(2);
    $("vYaw").textContent = h.yawRate.toFixed(0);
    $("vPitch").textContent = h.pitch.toFixed(0);
    $("vPitchFw").textContent = h.pitchFw.toFixed(0);
    $("vRoll").textContent = h.roll.toFixed(0);
    $("vShift").textContent = h.shift.toFixed(1);
    $("vSps").textContent = h.mainSps.toFixed(0);
    $("vTq").textContent = (h.torqueUse * 100).toFixed(0);
    const w = [];
    if (sim.flipped) w.push("Pendulum went over the top.");
    if (sim.lostSteps > 0) w.push(`Main motor skipped ${sim.lostSteps} steps.`);
    if (sim.slipWarn) w.push("Shell slipped on the floor.");
    $("warn").textContent = w.join(" ");
  }

  // ---------------------------------------------------------------- main loop

  let lastFrame = performance.now();
  function frame(now) {
    const dt = Math.min(0.05, (now - lastFrame) / 1000);
    lastFrame = now;
    if (!paused && !cmpRunning) {
      sim.setCommand(cmdDrive, cmdSteer);
      sim.advance(dt * speedFactor);
    }
    const hist = sim.hist;
    const h = hist[hist.length - 1];
    const pose = sim.pose();
    drawTop(cvTop, hist, pose);
    const hd = h ? h.heading : 0;
    drawSection(cvSide, pose, hd, "side");
    drawSection(cvRear, pose, hd, "rear");
    drawChart(cvPitch, hist, [
      { f: (q) => q.pitch, color: "#e0e0e0", width: 2 },
      { f: (q) => q.pitchFw, color: "#ffb74d" },
      { f: (q) => q.pitchEst, color: "#4fc3f7" },
    ], 20);
    drawChart(cvSpeed, hist, [
      { f: (q) => (q.drive / 100) * vTop, color: "#9575cd" },
      { f: (q) => q.speed, color: "#81c784", width: 2 },
    ], 0.2);
    drawChart(cvRoll, hist, [
      { f: (q) => q.roll, color: "#e0e0e0", width: 2 },
      { f: (q) => q.rollFw, color: "#ffb74d" },
      { f: (q) => q.shift, color: "#f06292" },
    ], 10);
    updateReadouts(h);
    requestAnimationFrame(frame);
  }

  // ---------------------------------------------------------------- comparison

  let cmpRunning = false;
  const COLS = [
    ["full", "t90", "Full: time to 90 % speed [s]", 2, "min"],
    ["full", "peakPitch", "Full: peak pitch [°]", 0, "min"],
    ["full", "swingDriving", "Full: swing while cruising [°]", 0, "min"],
    ["full", "settle", "Full: calm after stop [s]", 1, "min"],
    ["full", "stopDist", "Full: stop distance [m]", 2, "min"],
    ["half", "peakPitch", "Half: peak pitch [°]", 0, "min"],
    ["half", "swingDriving", "Half: swing while cruising [°]", 0, "min"],
    ["turn", "yawRate", "Turn rate [°/s]", 0, "max"],
    ["turn", "rollSwing", "Turn: roll wobble [°]", 1, "min"],
    ["slalom", "peakRoll", "Slalom: peak roll [°]", 0, "min"],
  ];

  function runCompare() {
    if (cmpRunning) return;
    cmpRunning = true;
    $("runCmp").disabled = true;
    const env = envFromUi();
    const tasks = [];
    for (const k of Object.keys(BS.PRESETS)) for (const s of Object.keys(CMP.SCENARIOS)) tasks.push([k, s]);
    const res = {};
    let i = 0;
    const step = () => {
      if (i >= tasks.length) {
        cmpRunning = false;
        $("runCmp").disabled = false;
        showCompare(res);
        return;
      }
      const [k, s] = tasks[i++];
      res[k] = res[k] || { name: BS.PRESETS[k]().name, warn: new Set() };
      const r = CMP.run(BS.PRESETS[k], CMP.SCENARIOS[s], env);
      const m = CMP.metrics(s, r);
      res[k][s] = m;
      if (m.flipped) res[k].warn.add("flipped");
      if (m.lostSteps) res[k].warn.add("lost steps");
      if (m.slip) res[k].warn.add("slipped");
      $("cmpOut").textContent = `Running ${i}/${tasks.length}: ${res[k].name} – ${CMP.SCENARIOS[s].label}`;
      requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  function showCompare(res) {
    const keys = Object.keys(res);
    let html = "<table><tr><th>Metric</th>" + keys.map((k) => `<th>${res[k].name}</th>`).join("") + "</tr>";
    for (const [s, m, label, d, better] of COLS) {
      const vals = keys.map((k) => res[k][s][m]);
      const fin = vals.filter((v) => isFinite(v));
      const best = better === "min" ? Math.min(...fin) : Math.max(...fin);
      html += `<tr><td>${label}</td>` + vals.map((v) =>
        `<td class="${v === best ? "best" : ""}">${isFinite(v) ? v.toFixed(d) : "never"}</td>`).join("") + "</tr>";
    }
    html += "<tr><td>Problems</td>" + keys.map((k) => `<td class="${res[k].warn.size ? "bad" : ""}">${[...res[k].warn].join(", ") || "–"}</td>`).join("") + "</tr></table>";
    html += `<p class="hint" style="margin-top:0.5rem">Full/Half: 100 % / 50 % forward for 6 s, then stop. Turn: 60 % forward, full right for 6 s. Slalom: 60 % forward, steer ±100 every 2 s. Green = best.</p>`;
    $("cmpOut").innerHTML = html;
  }
  $("runCmp").addEventListener("click", runCompare);

  // ---------------------------------------------------------------- mass table

  function showMasses() {
    const groups = { shell: "Shell (rolls)", pend: "Pendulum", carriage: "Weight carriage" };
    let html = "<table><tr><th>Part</th><th>g</th><th>Source</th></tr>";
    for (const [b, title] of Object.entries(groups)) {
      const parts = P.parts.filter((p) => p.body === b);
      const tot = parts.reduce((s, p) => s + p.g, 0);
      html += `<tr><th style="text-align:left">${title}</th><th>${tot.toFixed(0)}</th><th></th></tr>`;
      for (const p of parts) html += `<tr><td>${p.note}</td><td>${p.g.toFixed(1)}</td><td>${p.src}</td></tr>`;
    }
    const lin = BS.linearModel(P, BS.DEFAULT_ENV);
    const total = P.shell.m + P.pend.m + P.carriage.m;
    html += `</table><p class="hint" style="margin-top:0.5rem">Total ${(total * 1000).toFixed(0)} g. Pendulum + carriage COM ${(lin.depth * 1000).toFixed(1)} mm below the axle → max drive torque ${(lin.K).toFixed(2)} N·m (pendulum horizontal); the main motor can push ${(sim.model.curve.hold * P.gear).toFixed(1)} N·m through the gear, so it can easily swing the pendulum over the top. Swing period ${(2 * Math.PI / lin.wn).toFixed(2)} s.</p>`;
    $("massOut").innerHTML = html;
  }

  // console access: twin.sim, twin.controller
  window.twin = {
    get sim() { return sim; },
    get controller() { return controller; },
  };

  newSim();
  renderCtlParams();
  showMasses();
  setKnob();
  requestAnimationFrame(frame);
})();
