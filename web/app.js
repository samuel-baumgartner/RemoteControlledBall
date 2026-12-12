(function () {
  const $ = (id) => document.getElementById(id);
  const stickBase = $("stickBase");
  const stickKnob = $("stickKnob");
  const statusEl = $("status");
  const pitchEl = $("pitchValue");
  const rollEl = $("rollValue");
  const weightEl = $("weightValue");
  const endstopEl = $("endstopValue");

  const DEAD = 6;
  const R = 110;
  const SEND_INTERVAL = 60;
  let cmdSteer = 0;
  let cmdDrive = 0;
  let stickActive = false;
  let inFlight = false;
  let lastSend = 0;

  // ---------------------------------------------------------------- status display

  function showStatus(d) {
    statusEl.textContent = "Connected";
    if (d.angleValid) {
      pitchEl.textContent = String(d.pitchDeg);
      rollEl.textContent = String(d.rollDeg);
    } else {
      pitchEl.textContent = "--";
      rollEl.textContent = "--";
    }
    const half = Math.floor(d.travel / 2);
    weightEl.textContent = {
      ok: `${d.weightPos} (±${half} steps)`,
      homing: "homing…",
      failed: "homing failed",
      idle: "not homed",
    }[d.homeState] || d.homeState;
    endstopEl.textContent = d.endstop;
    bootstrapPidFromStatus(d);
    bootstrapRollPidFromStatus(d);
    bootstrapArmsFromStatus(d);
  }

  function showError() {
    statusEl.textContent = "Connection error";
    pitchEl.textContent = "--";
    rollEl.textContent = "--";
  }

  function post(url) {
    return fetch(url, { method: "POST", cache: "no-store" }).then((r) => {
      if (!r.ok) throw new Error(String(r.status));
      return r.json();
    });
  }

  // ---------------------------------------------------------------- joystick

  function dz(v) {
    return v > -DEAD && v < DEAD ? 0 : v;
  }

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
    sendControl();
  }

  function center(send) {
    cmdSteer = 0;
    cmdDrive = 0;
    setKnob();
    if (send) sendControl();
  }

  function sendControl() {
    const now = Date.now();
    if (now - lastSend < SEND_INTERVAL || inFlight) return;
    lastSend = now;
    inFlight = true;
    fetch(`/api/control?drive=${cmdDrive}&steer=${cmdSteer}`, { cache: "no-store" })
      .then((r) => {
        if (!r.ok) throw new Error(String(r.status));
        return r.json();
      })
      .then(showStatus)
      .catch(showError)
      .finally(() => {
        inFlight = false;
        setTimeout(sendControl, 0);
      });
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
    center(true);
  }
  stickBase.addEventListener("pointerup", up);
  stickBase.addEventListener("pointercancel", up);
  stickBase.addEventListener("lostpointercapture", () => {
    stickActive = false;
    center(true);
  });

  // ---------------------------------------------------------------- buttons

  $("stop").addEventListener("click", () => {
    center(false);
    post("/api/stop")
      .then((d) => {
        setArmSliders(d.armZTarget, d.armATarget);
        showStatus(d);
      })
      .catch(showError);
  });

  $("home").addEventListener("click", () => {
    post("/api/home").then(showStatus).catch(showError);
  });

  // ---------------------------------------------------------------- arms

  const armZ = $("armZ");
  const armA = $("armA");
  let armsBootstrapped = false;
  let armsPushTimer = 0;

  function showArmLabels() {
    $("armZValue").textContent = `${armZ.value}°`;
    $("armAValue").textContent = `${armA.value}°`;
  }

  function setArmSliders(z, a) {
    armZ.value = String(Math.round(z));
    armA.value = String(Math.round(a));
    showArmLabels();
  }

  function pushArms(extra) {
    const q = new URLSearchParams({ z: armZ.value, a: armA.value, ...extra });
    return post(`/api/arms?${q}`).then(showStatus).catch(showError);
  }

  function bootstrapArmsFromStatus(d) {
    if (armsBootstrapped || d.armZTarget == null) return;
    armsBootstrapped = true;
    [armZ, armA].forEach((el) => {
      el.min = String(-d.armLimit);
      el.max = String(d.armLimit);
    });
    setArmSliders(d.armZTarget, d.armATarget);
  }

  [armZ, armA].forEach((el) => {
    el.addEventListener("input", () => {
      showArmLabels();
      clearTimeout(armsPushTimer);
      armsPushTimer = setTimeout(pushArms, 150);
    });
  });
  $("armsZeroTarget").addEventListener("click", () => {
    setArmSliders(0, 0);
    pushArms();
  });
  $("armsSetZero").addEventListener("click", () => {
    setArmSliders(0, 0);
    pushArms({ zero: 1 });
  });

  // ---------------------------------------------------------------- pitch-limit PID

  const plKp = $("plKp");
  const plKi = $("plKi");
  const plKd = $("plKd");
  const plTh = $("plTh");
  const plFbMax = $("plFbMax");
  const PID_LS_KEY = "ballPlPitchLimitPid";
  const PID_DEFAULTS = { kp: 0.05, ki: 0.001, kd: 0.015, th: 90, fbMax: 100 };
  let pidBootstrapped = false;
  let pidPushTimer = 0;

  function fillPidForm(o) {
    if (o.kp != null) plKp.value = String(o.kp);
    if (o.ki != null) plKi.value = String(o.ki);
    if (o.kd != null) plKd.value = String(o.kd);
    if (o.th != null) plTh.value = String(o.th);
    if (o.fbMax != null) plFbMax.value = String(o.fbMax);
  }

  function loadPidFromStorage() {
    try {
      const raw = localStorage.getItem(PID_LS_KEY);
      if (!raw) return false;
      fillPidForm(JSON.parse(raw));
      return true;
    } catch (_) {
      return false;
    }
  }

  function readPid() {
    const o = {
      kp: Number(plKp.value),
      ki: Number(plKi.value),
      kd: Number(plKd.value),
      th: Number(plTh.value),
      fbMax: Math.round(Number(plFbMax.value)),
    };
    return Object.values(o).every(Number.isFinite) ? o : null;
  }

  function pushPitchLimit() {
    const o = readPid();
    if (!o) return Promise.resolve();
    return post(`/api/pitch-limit?${new URLSearchParams(o)}`).then((d) => {
      fillPidForm({ kp: d.plKp, ki: d.plKi, kd: d.plKd, th: d.plTh, fbMax: d.fbMax });
      localStorage.setItem(PID_LS_KEY, JSON.stringify(readPid()));
    });
  }

  function bootstrapPidFromStatus(d) {
    if (pidBootstrapped || d.plKp == null) return;
    pidBootstrapped = true;
    if (loadPidFromStorage()) {
      pushPitchLimit().catch(() => {});
    } else {
      fillPidForm({ kp: d.plKp, ki: d.plKi, kd: d.plKd, th: d.plTh, fbMax: d.fbMax });
    }
  }

  fillPidForm(PID_DEFAULTS);
  loadPidFromStorage();
  $("pidApply").addEventListener("click", () => pushPitchLimit().catch(() => {}));
  [plKp, plKi, plKd, plTh, plFbMax].forEach((el) => {
    el.addEventListener("input", () => {
      clearTimeout(pidPushTimer);
      pidPushTimer = setTimeout(() => pushPitchLimit().catch(() => {}), 400);
    });
  });

  // ---------------------------------------------------------------- roll PID

  const rollPidEn = $("rollPidEn");
  const rollKp = $("rollKp");
  const rollKi = $("rollKi");
  const rollKd = $("rollKd");
  const rollSpMax = $("rollSpMax");
  const rollTh = $("rollTh");
  const ROLL_PID_LS_KEY = "ballRollPid";
  const ROLL_PID_DEFAULTS = { en: false, kp: 5, ki: 0, kd: 0.5, spMax: 30, rTh: 30 };
  let rollPidBootstrapped = false;
  let rollPidPushTimer = 0;

  function fillRollForm(o) {
    if (o.en != null) rollPidEn.checked = Boolean(o.en);
    if (o.kp != null) rollKp.value = String(o.kp);
    if (o.ki != null) rollKi.value = String(o.ki);
    if (o.kd != null) rollKd.value = String(o.kd);
    if (o.spMax != null) rollSpMax.value = String(o.spMax);
    if (o.rTh != null) rollTh.value = String(o.rTh);
  }

  function rollFormFromStatus(d) {
    return { en: d.rollPidEn, kp: d.rollKp, ki: d.rollKi, kd: d.rollKd, spMax: d.rollSpMax, rTh: d.rollTh };
  }

  function loadRollPidFromStorage() {
    try {
      const raw = localStorage.getItem(ROLL_PID_LS_KEY);
      if (!raw) return false;
      fillRollForm(JSON.parse(raw));
      return true;
    } catch (_) {
      return false;
    }
  }

  function readRollPid() {
    const o = {
      kp: Number(rollKp.value),
      ki: Number(rollKi.value),
      kd: Number(rollKd.value),
      spMax: Number(rollSpMax.value),
      rTh: Number(rollTh.value),
    };
    if (!Object.values(o).every(Number.isFinite)) return null;
    return { en: rollPidEn.checked ? 1 : 0, ...o };
  }

  function pushRollPid() {
    const o = readRollPid();
    if (!o) return Promise.resolve();
    return post(`/api/roll-pid?${new URLSearchParams(o)}`).then((d) => {
      fillRollForm(rollFormFromStatus(d));
      localStorage.setItem(ROLL_PID_LS_KEY, JSON.stringify(readRollPid()));
    });
  }

  function bootstrapRollPidFromStatus(d) {
    if (rollPidBootstrapped || d.rollKp == null) return;
    rollPidBootstrapped = true;
    if (loadRollPidFromStorage()) {
      pushRollPid().catch(() => {});
    } else {
      fillRollForm(rollFormFromStatus(d));
    }
  }

  fillRollForm(ROLL_PID_DEFAULTS);
  loadRollPidFromStorage();
  $("rollPidApply").addEventListener("click", () => pushRollPid().catch(() => {}));
  rollPidEn.addEventListener("change", () => pushRollPid().catch(() => {}));
  [rollKp, rollKi, rollKd, rollSpMax, rollTh].forEach((el) => {
    el.addEventListener("input", () => {
      clearTimeout(rollPidPushTimer);
      rollPidPushTimer = setTimeout(() => pushRollPid().catch(() => {}), 400);
    });
  });

  setInterval(sendControl, SEND_INTERVAL);
  center(false);
  showArmLabels();
  sendControl();
})();
