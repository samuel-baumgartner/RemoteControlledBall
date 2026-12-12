// Writes twin recordings of the calib/ tests in the ESP's CSV format (sensor mounted at an odd angle),
// so calib/test/host_test can check the on-board analysis.   node sim/synth_calib.js <outdir> [hard|carpet]
const fs = require("fs");
const BS = require("./ballsim.js");

const out = process.argv[2] || "/tmp/calib_synth";
const env = Object.assign({ trimSteps: 0 }, BS.FLOORS[process.argv[3] || "hard"]);
fs.mkdirSync(out, { recursive: true });

// arbitrary board mounting: 20° about x, then -35° about z
const rx = (a) => [[1, 0, 0], [0, Math.cos(a), -Math.sin(a)], [0, Math.sin(a), Math.cos(a)]];
const rz = (a) => [[Math.cos(a), -Math.sin(a), 0], [Math.sin(a), Math.cos(a), 0], [0, 0, 1]];
const mm = (A, B) => A.map((r) => B[0].map((_, j) => r.reduce((s, v, k) => s + v * B[k][j], 0)));
const Q = mm(rz(-35 / BS.DEG), rx(20 / BS.DEG));
const rot = (v) => Q.map((r) => r[0] * v[0] + r[1] * v[1] + r[2] * v[2]);

// Samples at 100 Hz like the ESP, after a 10 Hz low-pass like the MPU6050's DLPF setting 5.
function record(name, T, script, init) {
  const rows = ["t_s,ax_g,ay_g,az_g,gx_dps,gy_dps,gz_dps,main_sps,weight_steps"];
  const ctl = { name, o: {}, kind: "calib", reset() {}, tick: (c) => script(c.t, c, ctl.sim) };
  const sim = new BS.Sim({ controller: ctl, env, historySec: T + 2 });
  ctl.sim = sim;
  if (init) init(sim);
  const k = sim.dt / (sim.dt + 1 / (2 * Math.PI * 10));
  let f1 = null, f2 = null, n = 0;
  while (sim.t < T) {
    sim.stepPhysics();
    if (!sim.obs.Rp) continue;
    const s = sim.imu.sample([sim.y[7], sim.y[8], sim.y[9]], sim.obs.Rp);
    const raw = [s.ax, s.ay, s.az, s.gx, s.gy, s.gz];
    if (!f1) f1 = raw.slice(), f2 = raw.slice();
    f1 = f1.map((v, i) => v + k * (raw[i] - v));
    f2 = f2.map((v, i) => v + k * (f1[i] - v));
    if (n++ % Math.round(0.01 / sim.dt)) continue;
    const a = rot(f2.slice(0, 3)).map((v) => v / 9.81);
    const g = rot(f2.slice(3)).map((v) => v * BS.DEG);
    rows.push([sim.t.toFixed(3), ...a.map((v) => v.toFixed(4)), ...g.map((v) => v.toFixed(2)),
      Math.round(sim.main.speed), Math.round(sim.weight.pos - sim.center)].join(","));
  }
  fs.writeFileSync(`${out}/${name}.csv`, rows.join("\n") + "\n");
  return sim;
}

const Q_S = 0.8;
record("rest", 10, (t, c) => c.main.setVelocity(0));
// rocking: still, then the hand holds the ball rolled 30° about the axle and lets go at 2 s
const qmul = (a, b) => [
  a[0] * b[0] - a[1] * b[1] - a[2] * b[2] - a[3] * b[3],
  a[0] * b[1] + a[1] * b[0] + a[2] * b[3] - a[3] * b[2],
  a[0] * b[2] - a[1] * b[3] + a[2] * b[0] + a[3] * b[1],
  a[0] * b[3] + a[1] * b[2] - a[2] * b[1] + a[3] * b[0],
];
let released = false;
record("rock", 15, (t, c, sim) => {
  c.main.setVelocity(0);
  if (!released && t >= 2) {
    released = true;
    const h = 30 / BS.DEG / 2;
    const q = qmul(sim.y.slice(2, 6), [Math.cos(h), Math.sin(h), 0, 0]);
    for (let i = 0; i < 4; i++) sim.y[2 + i] = q[i];
    for (let i = 7; i < 12; i++) sim.y[i] = 0;
  }
});
record("weight", 13, (t, c) => {
  c.weight.accel = 1500; c.weight.maxSpeed = 400;
  c.weight.moveTo(t < 1 ? 90 : t < 5 ? 4 : t < 9 ? 177 : 90);
});
for (const [A, V, C] of [[250, 300, 4], [250, 400, 4], [250, 600, 4], [400, 400, 4]]) {
  const tUp = V / A, tEnd = Q_S + tUp + C;
  const sim = record(`drive_${A}_${V}`, tEnd + tUp + 5, (t, c) => {
    c.main.accel = A; c.main.maxSpeed = 2000;
    c.main.setVelocity(t >= Q_S && t < tEnd ? V : 0);
  });
  console.log(`drive_${A}_${V}: twin distance ${sim.dist.toFixed(2)} m`);
}
{
  const V = 300, A = 250, D = 6, t1 = Q_S + V / A + 1.5;
  const sim = record("turn_300", t1 + D + 2 + V / A + 2, (t, c) => {
    c.main.accel = A; c.main.maxSpeed = 2000;
    c.weight.accel = 1500; c.weight.maxSpeed = 400;
    c.main.setVelocity(t >= Q_S && t < t1 + D + 2 ? V : 0);
    c.weight.moveTo(t >= t1 && t < t1 + D ? 177 : 90);
  });
  const st = sim.hist.filter((q) => q.t >= t1 + D / 2 && q.t < t1 + D);
  console.log(`turn_300: twin yaw ${(st.reduce((s, q) => s + q.yawRate, 0) / st.length).toFixed(1)} °/s`);
}
console.log(`wrote ${out}`);
