// Sanity checks for the model: rest stays at rest, energy is conserved with the motor and friction off,
// forward drive rolls forward. node sim/check.js
const B = require("./ballsim.js");
const P = require("./params.js");

console.log("linear model", B.linearModel(P, B.DEFAULT_ENV));

// 1) rest stays rest
let s = new B.Sim();
s.advance(2);
let h = s.hist[s.hist.length - 1];
console.log("rest after 2 s: x,y", s.y[0].toFixed(5), s.y[1].toFixed(5), "pitch", h.pitch.toFixed(3), "roll", h.roll.toFixed(3), "slip", h.slip.toFixed(3));

// 2) energy with motor off and no dissipation: give the pendulum a push
const P0 = JSON.parse(JSON.stringify(P));
P0.motor = Object.assign({}, P0.motor, { holdTorque: 0 });
P0.stepperDamping = 0;
s = new B.Sim({ params: P0, env: { rollRes: 0, spinTorque: 0, bearingDamp: 0, leanStopDeg: 0 } });
s.y[7] = 1.0; s.y[8] = 0.5; s.y[9] = 0.3; s.y[10] = -2;
function energy(sim) {
  const m = sim.model, y = sim.y;
  const out = {};
  m.deriv(y, sim.weightProfile(), { thetaCmd: 0, omegaCmd: 0 }, out);
  const Rp = out.Rp, e = [Rp[0][0], Rp[1][0], Rp[2][0]];
  const w = [y[7], y[8], y[9]], ad = y[10], R = m.R;
  const wsh = out.wsh, vc = out.vc;
  const Rs = (() => { const c = Math.cos(y[6]), sn = Math.sin(y[6]); const X = [[1,0,0],[0,c,-sn],[0,sn,c]]; return Rp.map(r => [0,1,2].map(j => r[0]*X[0][j]+r[1]*X[1][j]+r[2]*X[2][j])); })();
  const cr = (a, b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
  const dot = (a, b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
  const add = (a, b) => a.map((v, i) => v + b[i]);
  const rot = (M, I, wv) => { const Iw = M.map(r => [0,1,2].map(j => r[0]*I[0][j]+r[1]*I[1][j]+r[2]*I[2][j])); const Iw2 = Iw.map(r => [0,1,2].map(j => r[0]*M[j][0]+r[1]*M[j][1]+r[2]*M[j][2])); return 0.5 * dot(wv, B.mv(Iw2, wv)); };
  let T = 0, V = 0;
  const bodies = [[m.pe, Rp, w], [m.ca, Rp, w], [m.sh, Rs, wsh]];
  for (const [b, Rm, om] of bodies) {
    const c = b === m.ca ? add(b.c, [sim.weightProfile().s, 0, 0]) : b.c;
    const r = B.mv(Rm, c);
    const v = add(vc, cr(om, r));
    T += 0.5 * b.m * dot(v, v) + rot(Rm, b.I, om);
    V += b.m * 9.81 * r[2];
  }
  const wr = dot(e, w) - m.G * ad;
  T += 0.5 * P0.rotorInertia * wr * wr;
  return T + V;
}
const E0 = energy(s);
s.advance(3);
console.log("energy drift (motor off, frictionless):", E0.toFixed(6), "->", energy(s).toFixed(6));

// 3) drive forward 3 s with the pinion meshed (the calibration ball currently has it open)
s = new B.Sim({ env: { mainCoupling: 1, leanStopDeg: 0 } });
s.setCommand(100, 0);
let t0 = Date.now();
s.advance(3);
console.log("wall time for 3 s sim:", Date.now() - t0, "ms");
h = s.hist[s.hist.length - 1];
const maxP = Math.min(...s.hist.map((q) => q.pitch));
console.log("drive fwd: y", s.y[1].toFixed(3), "speed", h.speed.toFixed(3), "pitch now", h.pitch.toFixed(1), "min pitch", maxP.toFixed(1), "fw pitch", h.pitchFw.toFixed(1), "lost steps", s.lostSteps, "flipped", s.flipped);
