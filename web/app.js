(function () {
  const stickBase = document.getElementById("stickBase");
  const stickKnob = document.getElementById("stickKnob");
  const statusEl = document.getElementById("status");
  const pitchEl = document.getElementById("pitchValue");
  const rollEl = document.getElementById("rollValue");
  const calibBtn = document.getElementById("calibrate");
  const plKp = document.getElementById("plKp");
  const plKi = document.getElementById("plKi");
  const plKd = document.getElementById("plKd");
  const plTh = document.getElementById("plTh");
  const plFbMax = document.getElementById("plFbMax");
  const pidApply = document.getElementById("pidApply");

  const DEAD = 6;
  const R = 110;
  let cmdStep = 0;
  let cmdLr = 0;
  let stickActive = false;
  let inFlight = false;
  let paused = false;
  let lastSend = 0;
  const SEND_INTERVAL = 60;

  const PID_LS_KEY = "ballPlPitchLimitPid";
  const PID_DEFAULTS = { kp: 0.05, ki: 0.001, kd: 0.015, th: 90, fbMax: 100 };
  const rollKp = document.getElementById("rollKp");
  const rollKi = document.getElementById("rollKi");
  const rollKd = document.getElementById("rollKd");
  const rollSpMax = document.getElementById("rollSpMax");
  const rollTh = document.getElementById("rollTh");
  const rollPidApply = document.getElementById("rollPidApply");
  const ROLL_PID_LS_KEY = "ballRollPid";
  const ROLL_PID_DEFAULTS = { kp: 5, ki: 0, kd: 0.5, spMax: 30, rTh: 30 };
  let rollPidBootstrapped = false;
  let rollPidPushTimer = 0;
  let pidBootstrapped = false;
  let pidPushTimer = 0;

  function setPidFormDefaults() {
    if (!plKp) return;
    plKp.value = String(PID_DEFAULTS.kp);
    plKi.value = String(PID_DEFAULTS.ki);
    plKd.value = String(PID_DEFAULTS.kd);
    plTh.value = String(PID_DEFAULTS.th);
    plFbMax.value = String(PID_DEFAULTS.fbMax);
  }

  function loadPidFromStorage() {
    if (!plKp) return false;
    try {
      const raw = localStorage.getItem(PID_LS_KEY);
      if (!raw) return false;
      const o = JSON.parse(raw);
      if (o.kp != null) plKp.value = String(o.kp);
      if (o.ki != null) plKi.value = String(o.ki);
      if (o.kd != null) plKd.value = String(o.kd);
      if (o.th != null) plTh.value = String(o.th);
      if (o.fbMax != null) plFbMax.value = String(o.fbMax);
      return true;
    } catch (_) {
      return false;
    }
  }

  function savePidToStorage() {
    if (!plKp) return;
    const o = {
      kp: Number(plKp.value),
      ki: Number(plKi.value),
      kd: Number(plKd.value),
      th: Number(plTh.value),
      fbMax: Number(plFbMax.value),
    };
    if ([o.kp, o.ki, o.kd, o.th, o.fbMax].every((x) => Number.isFinite(x))) {
      localStorage.setItem(PID_LS_KEY, JSON.stringify(o));
    }
  }

  function readPidQuery() {
    const kp = Number(plKp.value);
    const ki = Number(plKi.value);
    const kd = Number(plKd.value);
    const th = Number(plTh.value);
    const fbMax = Number(plFbMax.value);
    if (![kp, ki, kd, th, fbMax].every((x) => Number.isFinite(x))) return null;
    const q = new URLSearchParams();
    q.set("kp", String(kp));
    q.set("ki", String(ki));
    q.set("kd", String(kd));
    q.set("th", String(th));
    q.set("fbMax", String(Math.round(fbMax)));
    return q.toString();
  }

  function applyPidPayload(d) {
    if (!plKp || !d) return;
    if (d.plKp != null) plKp.value = String(d.plKp);
    if (d.plKi != null) plKi.value = String(d.plKi);
    if (d.plKd != null) plKd.value = String(d.plKd);
    if (d.plTh != null) plTh.value = String(d.plTh);
    if (d.fbMax != null) plFbMax.value = String(d.fbMax);
  }

  function pushPitchLimit() {
    const qs = readPidQuery();
    if (!qs) return Promise.resolve();
    return fetch(`/api/pitch-limit?${qs}`, { method: "POST", cache: "no-store" }).then((r) => {
      if (!r.ok) throw new Error(String(r.status));
      return r.json();
    }).then((d) => {
      applyPidPayload(d);
      savePidToStorage();
    });
  }

  function setRollPidFormDefaults() {
    if (!rollKp) return;
    rollKp.value = String(ROLL_PID_DEFAULTS.kp);
    rollKi.value = String(ROLL_PID_DEFAULTS.ki);
    rollKd.value = String(ROLL_PID_DEFAULTS.kd);
    rollSpMax.value = String(ROLL_PID_DEFAULTS.spMax);
    rollTh.value = String(ROLL_PID_DEFAULTS.rTh);
  }

  function loadRollPidFromStorage() {
    if (!rollKp) return false;
    try {
      const raw = localStorage.getItem(ROLL_PID_LS_KEY);
      if (!raw) return false;
      const o = JSON.parse(raw);
      if (o.kp != null) rollKp.value = String(o.kp);
      if (o.ki != null) rollKi.value = String(o.ki);
      if (o.kd != null) rollKd.value = String(o.kd);
      if (o.spMax != null) rollSpMax.value = String(o.spMax);
      if (o.rTh != null) rollTh.value = String(o.rTh);
      return true;
    } catch (_) {
      return false;
    }
  }

  function saveRollPidToStorage() {
    if (!rollKp) return;
    const o = {
      kp: Number(rollKp.value),
      ki: Number(rollKi.value),
      kd: Number(rollKd.value),
      spMax: Number(rollSpMax.value),
      rTh: Number(rollTh.value),
    };
    if ([o.kp, o.ki, o.kd, o.spMax, o.rTh].every((x) => Number.isFinite(x))) {
      localStorage.setItem(ROLL_PID_LS_KEY, JSON.stringify(o));
    }
  }

  function readRollPidQuery() {
    const kp = Number(rollKp.value);
    const ki = Number(rollKi.value);
    const kd = Number(rollKd.value);
    const spMax = Number(rollSpMax.value);
    const rTh = Number(rollTh.value);
    if (![kp, ki, kd, spMax, rTh].every((x) => Number.isFinite(x))) return null;
    const q = new URLSearchParams();
    q.set("en", "1");
    q.set("kp", String(kp));
    q.set("ki", String(ki));
    q.set("kd", String(kd));
    q.set("spMax", String(spMax));
    q.set("rTh", String(rTh));
    q.set("rlKp", String(PID_DEFAULTS.kp));
    q.set("rlKi", String(PID_DEFAULTS.ki));
    q.set("rlKd", String(PID_DEFAULTS.kd));
    return q.toString();
  }

  function applyRollPidPayload(d) {
    if (!rollKp || !d) return;
    if (d.rollKp != null) rollKp.value = String(d.rollKp);
    if (d.rollKi != null) rollKi.value = String(d.rollKi);
    if (d.rollKd != null) rollKd.value = String(d.rollKd);
    if (d.rollSpMax != null) rollSpMax.value = String(d.rollSpMax);
    if (d.rollTh != null) rollTh.value = String(d.rollTh);
  }

  function pushRollPid() {
    const qs = readRollPidQuery();
    if (!qs) return Promise.resolve();
    return fetch(`/api/roll-pid?${qs}`, { method: "POST", cache: "no-store" })
      .then((r) => {
        if (!r.ok) throw new Error(String(r.status));
        return r.json();
      })
      .then((d) => {
        applyRollPidPayload(d);
        saveRollPidToStorage();
      });
  }

  function schedulePushRollPid() {
    if (!rollKp || paused) return;
    clearTimeout(rollPidPushTimer);
    rollPidPushTimer = setTimeout(() => {
      pushRollPid().catch(() => {});
    }, 400);
  }

  function bootstrapRollPidFromStatus(d) {
    if (!rollKp || rollPidBootstrapped || !d || d.rollKp == null) return;
    rollPidBootstrapped = true;
    if (loadRollPidFromStorage()) {
      pushRollPid().catch(() => {});
    } else {
      applyRollPidPayload(d);
      saveRollPidToStorage();
    }
  }

  function schedulePushPitchLimit() {
    if (!plKp || paused) return;
    clearTimeout(pidPushTimer);
    pidPushTimer = setTimeout(() => {
      pushPitchLimit().catch(() => {});
    }, 400);
  }

  function bootstrapPidFromStatus(d) {
    if (!plKp || pidBootstrapped || !d || d.plKp == null) return;
    pidBootstrapped = true;
    if (loadPidFromStorage()) {
      pushPitchLimit().catch(() => {});
    } else {
      applyPidPayload(d);
      savePidToStorage();
    }
  }

  setPidFormDefaults();
  loadPidFromStorage();
  setRollPidFormDefaults();
  loadRollPidFromStorage();

  if (pidApply) {
    pidApply.addEventListener("click", () => {
      pushPitchLimit().catch(() => {});
    });
  }
  if (plKp) {
    [plKp, plKi, plKd, plTh, plFbMax].forEach((el) => {
      el.addEventListener("input", schedulePushPitchLimit);
      el.addEventListener("change", () => {
        clearTimeout(pidPushTimer);
        pushPitchLimit().catch(() => {});
      });
    });
  }
  if (rollPidApply) {
    rollPidApply.addEventListener("click", () => {
      pushRollPid().catch(() => {});
    });
  }
  if (rollKp) {
    [rollKp, rollKi, rollKd, rollSpMax, rollTh].forEach((el) => {
      el.addEventListener("input", schedulePushRollPid);
      el.addEventListener("change", () => {
        clearTimeout(rollPidPushTimer);
        pushRollPid().catch(() => {});
      });
    });
  }

  function dz(v) {
    return v > -DEAD && v < DEAD ? 0 : v;
  }

  function setKnob() {
    const x = (cmdStep / 100) * R;
    const y = (-cmdLr / 100) * R;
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
    cmdStep = dz(Math.round((dx / R) * 100));
    cmdLr = dz(Math.round((-dy / R) * 100));
    setKnob();
    sendControl();
  }

  function center(send) {
    cmdStep = 0;
    cmdLr = 0;
    setKnob();
    if (send) sendControl();
  }

  function sendControl() {
    if (paused) return;
    const now = Date.now();
    if (now - lastSend < SEND_INTERVAL) return;
    if (inFlight) return;
    lastSend = now;
    inFlight = true;
    fetch(`/api/control?step=${-cmdStep}&lr=${cmdLr}`, { cache: "no-store" })
      .then((r) => {
        if (!r.ok) throw new Error(String(r.status));
        return r.json();
      })
      .then((d) => {
        statusEl.textContent = "Connected";
        bootstrapPidFromStatus(d);
        bootstrapRollPidFromStatus(d);
        if (d && d.angleValid) {
          pitchEl.textContent = String(Math.round(Number(d.pitchDeg)));
          rollEl.textContent = String(Math.round(Number(d.rollDeg)));
        } else {
          pitchEl.textContent = "--";
          rollEl.textContent = "--";
        }
      })
      .catch(() => {
        if (!paused) {
          statusEl.textContent = "Connection error";
          pitchEl.textContent = "--";
          rollEl.textContent = "--";
        }
      })
      .finally(() => {
        inFlight = false;
        if (!paused) setTimeout(sendControl, 0);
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

  calibBtn.addEventListener("click", () => {
    paused = true;
    calibBtn.disabled = true;
    statusEl.textContent = "Calibrating...";
    fetch("/api/calibrate", { method: "POST", cache: "no-store" })
      .then((r) => {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      })
      .then((d) => {
        statusEl.textContent = `Calibrated (total ${d.totalSteps}, center ${d.centerSteps})`;
      })
      .catch(() => {
        statusEl.textContent = "Calibration failed";
      })
      .finally(() => {
        calibBtn.disabled = false;
        paused = false;
        lastSend = 0;
        setTimeout(sendControl, 0);
      });
  });

  setInterval(sendControl, SEND_INTERVAL);
  center(false);
  sendControl();
})();
