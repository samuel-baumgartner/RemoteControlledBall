// Runs every controller preset through the same test drives and prints metrics.
// node sim/compare.js [floor]   (floor: hard | carpet)
(function (root) {
  "use strict";
  const BS = typeof module !== "undefined" ? require("./ballsim.js") : root.BallSim;

  const SCENARIOS = {
    full: {
      label: "Full forward 6 s, then stop",
      T: 13,
      cmd: (t) => [t >= 0.5 && t < 6.5 ? 100 : 0, 0],
    },
    half: {
      label: "Half forward 6 s, then stop",
      T: 13,
      cmd: (t) => [t >= 0.5 && t < 6.5 ? 50 : 0, 0],
    },
    turn: {
      label: "60 % forward, full right from 4 s to 10 s",
      T: 13,
      cmd: (t) => [t >= 0.5 && t < 12 ? 60 : 0, t >= 4 && t < 10 ? 100 : 0],
    },
    slalom: {
      label: "60 % forward, steer ±100 every 2 s",
      T: 14,
      cmd: (t) => [t >= 0.5 ? 60 : 0, t >= 3 ? (Math.floor((t - 3) / 2) % 2 ? -100 : 100) : 0],
    },
  };

  const pick = (h, a, b) => h.filter((q) => q.t >= a && q.t < b);
  const maxAbs = (arr, k) => arr.reduce((m, q) => Math.max(m, Math.abs(q[k])), 0);
  const p2p = (arr, k) => (arr.length ? Math.max(...arr.map((q) => q[k])) - Math.min(...arr.map((q) => q[k])) : 0);
  const mean = (arr, k) => arr.reduce((s, q) => s + q[k], 0) / Math.max(1, arr.length);

  function run(makeController, scen, env) {
    const sim = new BS.Sim({ controller: makeController(), env, historySec: scen.T + 1 });
    const n = Math.round(scen.T / BS.FW.CONTROL_TS);
    for (let i = 0; i < n; i++) {
      const [d, s] = scen.cmd(sim.t);
      sim.setCommand(d, s);
      sim.advance(BS.FW.CONTROL_TS);
    }
    return sim;
  }

  function metrics(key, sim) {
    const h = sim.hist;
    const vmax = (600 * 2 * Math.PI) / 200 / sim.P.gear * sim.P.R;
    const m = {
      peakPitch: maxAbs(h, "pitch"), lostSteps: sim.lostSteps, flipped: sim.flipped, slip: sim.slipWarn,
    };
    if (key === "full" || key === "half") {
      const vt = vmax * (key === "full" ? 1 : 0.5);
      const avg = h.map((q, i) => {
        const w = h.slice(Math.max(0, i - 25), i + 1);
        return { t: q.t, v: mean(w, "speed") };
      });
      const hit = avg.find((q) => q.t > 0.5 && q.v >= 0.9 * vt);
      m.t90 = hit ? hit.t - 0.5 : Infinity;
      m.swingDriving = p2p(pick(h, 4.5, 6.5), "pitch");
      const after = pick(h, 6.5, 13);
      const lastBig = [...after].reverse().find((q) => Math.abs(q.pitch) > 5);
      m.settle = lastBig ? lastBig.t - 6.5 : 0;
      const at = h.find((q) => q.t >= 6.5);
      const end = h[h.length - 1];
      m.stopDist = Math.hypot(end.x - at.x, end.y - at.y);
      m.speed = mean(pick(h, 4.5, 6.5), "speed");
    } else if (key === "turn") {
      const st = pick(h, 7, 10);
      m.yawRate = mean(st, "yawRate");
      m.speed = mean(st, "speed");
      m.radius = Math.abs(m.speed / (m.yawRate / BS.DEG));
      m.peakRoll = maxAbs(h, "roll");
      m.rollSwing = p2p(st, "roll");
      m.rollSteady = mean(st, "roll");
    } else {
      const st = pick(h, 5, 14);
      m.headingSwing = p2p(st, "heading") * BS.DEG;
      m.peakRoll = maxAbs(h, "roll");
    }
    return m;
  }

  function compareAll(env, onProgress) {
    const res = {};
    const keys = Object.keys(BS.PRESETS);
    for (const k of keys) {
      res[k] = { name: BS.PRESETS[k]().name };
      for (const s of Object.keys(SCENARIOS)) {
        res[k][s] = metrics(s, run(BS.PRESETS[k], SCENARIOS[s], env));
        if (onProgress) onProgress(k, s);
      }
    }
    return res;
  }

  const api = { SCENARIOS, run, metrics, compareAll };
  if (typeof module !== "undefined") module.exports = api;
  else root.BallCompare = api;

  if (typeof require !== "undefined" && require.main === module) {
    const floor = process.argv[2] || "hard";
    const trim = process.argv[3] === "notrim" ? 0 : "auto";
    const env = Object.assign({ trimSteps: trim }, BS.FLOORS[floor]);
    const t0 = Date.now();
    const res = compareAll(env);
    const f = (x, d = 1) => (x === Infinity ? "never" : typeof x === "number" ? x.toFixed(d) : String(x));
    console.log(`floor: ${floor}  (${((Date.now() - t0) / 1000).toFixed(1)} s)`);
    for (const [k, r] of Object.entries(res)) {
      console.log(`\n== ${r.name} [${k}]`);
      for (const s of ["full", "half"]) {
        const m = r[s];
        console.log(`  ${s.padEnd(6)} t90 ${f(m.t90, 2)} s | peak pitch ${f(m.peakPitch)}° | swing while driving ${f(m.swingDriving)}° | ` +
          `settle ${f(m.settle, 2)} s | stop dist ${f(m.stopDist, 2)} m | v ${f(m.speed, 2)} m/s | lost ${m.lostSteps} | flip ${m.flipped} | slip ${m.slip}`);
      }
      const t = r.turn;
      console.log(`  turn   yaw ${f(t.yawRate)}°/s | radius ${f(t.radius, 2)} m | roll ${f(t.rollSteady)}° (swing ${f(t.rollSwing)}°, peak ${f(t.peakRoll)}°) | peak pitch ${f(t.peakPitch)}° | flip ${t.flipped}`);
      const s = r.slalom;
      console.log(`  slalom heading swing ${f(s.headingSwing)}° | peak roll ${f(s.peakRoll)}° | peak pitch ${f(s.peakPitch)}° | flip ${s.flipped}`);
    }
  }
})(this);
