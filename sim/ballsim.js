// Ball v2 digital twin: rigid-body model, stepper and IMU models, firmware port and alternative controllers.
//
// Bodies: shell (rolls without slip, turns on the axle), pendulum (frame, motors, boards), weight carriage
// (slides along the axle, position prescribed by its stepper), main stepper rotor. Kane's method with
// generalized speeds u = [pendulum angular velocity (world, 3), shell angle rate relative to the pendulum].
// Frames: world z up; pendulum frame = CAD frame (x = axle, y = forward, z = up at shell_angle 0).
(function (root) {
  "use strict";
  const PARAMS = typeof module !== "undefined" ? require("./params.js") : root.BALL_PARAMS;
  const GRAV = 9.81;
  const TAU = 2 * Math.PI;
  const DEG = 180 / Math.PI;

  // ------------------------------------------------------------------ small linear algebra
  const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const scl = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const norm = (a) => Math.sqrt(dot(a, a));
  const mv = (M, v) => [dot(M[0], v), dot(M[1], v), dot(M[2], v)];
  const mtv = (M, v) => [
    M[0][0] * v[0] + M[1][0] * v[1] + M[2][0] * v[2],
    M[0][1] * v[0] + M[1][1] * v[1] + M[2][1] * v[2],
    M[0][2] * v[0] + M[1][2] * v[1] + M[2][2] * v[2],
  ];
  const mm = (A, B) => A.map((r) => [0, 1, 2].map((j) => r[0] * B[0][j] + r[1] * B[1][j] + r[2] * B[2][j]));
  const mt = (A) => [0, 1, 2].map((i) => [A[0][i], A[1][i], A[2][i]]);
  const rotX = (a) => [[1, 0, 0], [0, Math.cos(a), -Math.sin(a)], [0, Math.sin(a), Math.cos(a)]];
  const rotY = (a) => {
    const c = Math.cos(a), s = Math.sin(a);
    return [[c, 0, s], [0, 1, 0], [-s, 0, c]];
  };
  const clamp = (x, lo, hi) => (x < lo ? lo : x > hi ? hi : x);
  const E3 = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
  const EZ = [0, 0, 1];

  function quatMat(q) {
    const [w, x, y, z] = q;
    return [
      [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
      [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
      [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)],
    ];
  }

  function axisAngleQuat(axis, ang) {
    const n = norm(axis);
    if (n < 1e-12) return [1, 0, 0, 0];
    const s = Math.sin(ang / 2) / n;
    return [Math.cos(ang / 2), axis[0] * s, axis[1] * s, axis[2] * s];
  }

  function solve(A, b) {
    const n = b.length;
    const M = A.map((r, i) => [...r, b[i]]);
    for (let c = 0; c < n; c++) {
      let p = c;
      for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
      [M[c], M[p]] = [M[p], M[c]];
      for (let r = c + 1; r < n; r++) {
        const k = M[r][c] / M[c][c];
        for (let j = c; j <= n; j++) M[r][j] -= k * M[c][j];
      }
    }
    const x = new Array(n).fill(0);
    for (let r = n - 1; r >= 0; r--) {
      let s = M[r][n];
      for (let j = r + 1; j < n; j++) s -= M[r][j] * x[j];
      x[r] = s / M[r][r];
    }
    return x;
  }

  // n x n helpers for the LQR design
  const nmul = (A, B) => A.map((r) => B[0].map((_, j) => r.reduce((s, v, k) => s + v * B[k][j], 0)));
  const nT = (A) => A[0].map((_, j) => A.map((r) => r[j]));
  const nadd = (A, B) => A.map((r, i) => r.map((v, j) => v + B[i][j]));
  const neye = (n) => Array.from({ length: n }, (_, i) => Array.from({ length: n }, (_, j) => (i === j ? 1 : 0)));

  function expm(A) {
    const n = A.length;
    const nrm = Math.max(...A.map((r) => r.reduce((s, v) => s + Math.abs(v), 0)));
    const sq = Math.max(0, Math.ceil(Math.log2(nrm + 1e-30)) + 1);
    const As = A.map((r) => r.map((v) => v / 2 ** sq));
    let term = neye(n);
    let sum = neye(n);
    for (let k = 1; k < 16; k++) {
      term = nmul(term, As).map((r) => r.map((v) => v / k));
      sum = nadd(sum, term);
    }
    for (let i = 0; i < sq; i++) sum = nmul(sum, sum);
    return sum;
  }

  // Discrete LQR for x' = A x + B u (single input), zero-order hold at Ts. Returns the gain row K (u = -K x).
  function dlqr(A, B, Qd, r, Ts) {
    const n = A.length;
    const aug = Array.from({ length: n + 1 }, (_, i) =>
      Array.from({ length: n + 1 }, (_, j) => (i < n ? (j < n ? A[i][j] : B[i]) : 0) * Ts));
    const Ead = expm(aug);
    const Ad = Ead.slice(0, n).map((row) => row.slice(0, n));
    const Bd = Ead.slice(0, n).map((row) => [row[n]]);
    const Q = Qd.map((q, i) => Array.from({ length: n }, (_, j) => (i === j ? q : 0)));
    let P = Q;
    let K = null;
    for (let it = 0; it < 5000; it++) {
      const PB = nmul(P, Bd);
      const s = r + nmul(nT(Bd), PB)[0][0];
      K = nmul(nT(PB), Ad).map((row) => row.map((v) => v / s));
      const AtPA = nmul(nmul(nT(Ad), P), Ad);
      const corr = nmul(nmul(nT(Ad), PB), K);
      const Pn = nadd(Q, AtPA.map((row, i) => row.map((v, j) => v - corr[i][j])));
      const d = Math.max(...Pn.map((row, i) => Math.max(...row.map((v, j) => Math.abs(v - P[i][j])))));
      P = Pn;
      if (d < 1e-12) break;
    }
    return K[0];
  }

  function rng(seed) {
    let a = seed >>> 0;
    const u = () => {
      a = (a + 0x6d2b79f5) >>> 0;
      let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
    return () => Math.sqrt(-2 * Math.log(u() + 1e-12)) * Math.cos(TAU * u());
  }

  // ------------------------------------------------------------------ environment and firmware constants
  const DEFAULT_ENV = {
    rollRes: 0.012,     // rolling resistance coefficient (PETG shell on a hard floor)
    spinTorque: 0.03,   // N m, max friction torque against the shell drilling about the vertical
    spinRate: 0.3,      // rad/s, smoothing of that torque
    bearingDamp: 2e-4,  // N m s/rad, axle bearings + gear mesh between shell and pendulum
    mu: 0.5,            // shell-floor friction coefficient (slip warning only)
    batteryMass: 0.08,  // kg; changes the carriage mass
    supplyV: 11.1,      // motor supply (3S LiPo nominal; 12.6 full, ~10.5 nearly empty)
    currentLimit: 1.5,  // A4988 current limit per phase [A] (Vref = 8 x Rsense x I, 1.2 V on R100 boards)
    driverR: 0.75,      // A4988 high + low side on-resistance [ohm]
    trimSteps: 0,       // weight-shift centre offset in full steps ("auto" = balance the side-to-side COM)
    // 1 = the pinion turns the ring. The hard-floor drive test sent 2200 pulses and the ball turned.
    mainCoupling: 1,
    // 0 = no lean stop. A later weight test leaned both ways (~20° at ±21 mm); the one-sided stop did not repeat.
    leanStopDeg: 0,
  };
  const FLOORS = {
    hard: { rollRes: 0.012, spinTorque: 0.03 },
    carpet: { rollRes: 0.045, spinTorque: 0.08 },
  };

  const FW = {
    MAIN_MAX_SPEED: 600, MAIN_ACCEL: 800, WEIGHT_MAX_SPEED: 400, WEIGHT_ACCEL: 1500,
    CONTROL_TS: 0.02, STEPPER_TS: 0.001, IMU_ALPHA: 0.2,
  };

  // Pull-out torque of a 17HS4401S on an A4988 in full step, from the winding data. Per phase, in sinusoidal
  // steady state with the current in phase with the back-EMF: V^2 = (I R + ke w)^2 + (I 50 w L)^2.
  // In full step the A4988 holds both coils at 70.7 % of its current limit.
  function motorCurve(P, env) {
    const m = P.motor;
    const ke = m.holdTorque / (Math.SQRT2 * m.ratedCurrent);
    const R = m.R + env.driverR;
    const Iset = 0.7071 * env.currentLimit;
    const V = env.supplyV;
    const radPerStep = TAU / P.stepsPerRev;
    const torqueAt = (sps) => {
      const w = Math.abs(sps) * radPerStep;
      const X = 50 * w * m.L;
      const e = ke * w;
      const a = R * R + X * X;
      const disc = (R * e) ** 2 - a * (e * e - V * V);
      const I = disc > 0 ? Math.max(0, (-R * e + Math.sqrt(disc)) / a) : 0;
      return (m.holdTorque * Math.min(I, Iset)) / m.ratedCurrent;
    };
    let maxSps = 0;
    while (torqueAt(maxSps + 10) > 0.005) maxSps += 10;
    return { torqueAt, hold: torqueAt(0), maxSps, Iset };
  }

  function bodiesFor(P, env) {
    const car = JSON.parse(JSON.stringify(P.carriage));
    const dm = env.batteryMass - 0.08;
    if (dm !== 0) {
      const batt = [0, 0, -0.0515];
      const m = car.m + dm;
      car.c = car.c.map((v, i) => (car.m * v + dm * batt[i]) / m);
      car.m = m;
    }
    // With the carriage centred the axle was level (rocking axis perpendicular to gravity), so the
    // CAD side-offset is taken out of the carriage's reference position. A swinging weight is
    // balanced by its angle instead, so its CAD centre stays put.
    const shell = P.shell;
    const pend = P.pend;
    if (P.wsMode !== "swing") {
      car.c[0] -= (shell.m * shell.c[0] + pend.m * pend.c[0] + car.m * car.c[0]) / car.m;
    }
    return { shell, pend, car };
  }

  // Pose of the weight. `s` is metres along the axle, or radians about +Y when wsMode is "swing".
  function carriageAt(P, car, s) {
    if (P.wsMode !== "swing") return { c: add(car.c, [s, 0, 0]), I: car.I };
    const Ry = rotY(s);
    return { c: mv(Ry, car.c), I: mm(mm(Ry, car.I), mt(Ry)) };
  }

  // Carriage offset (full steps from the travel centre) that puts the total COM on the ball's centre plane.
  function autoTrimSteps(P, env) {
    const B = bodiesFor(P, env);
    if (P.wsMode === "swing") {
      const cx = B.car.c[0], cz = B.car.c[2];
      const rhs = -(B.shell.m * B.shell.c[0] + B.pend.m * B.pend.c[0]) / B.car.m;
      const radius = Math.hypot(cx, cz);
      if (radius < 1e-9) return 0;
      const phase = Math.atan2(cz, cx);
      const delta = Math.acos(clamp(rhs / radius, -1, 1));
      const a = phase + delta, b = phase - delta;
      const theta = Math.abs(a) <= Math.abs(b) ? a : b;
      return Math.round(theta / P.wsRadPerStep);
    }
    const s = -(B.shell.m * B.shell.c[0] + B.pend.m * B.pend.c[0] + B.car.m * B.car.c[0]) / B.car.m;
    return Math.round(s / (P.wsMmPerStep * 1e-3));
  }

  // Pendulum attitude at rest with the carriage at `s`: total COM straight below the centre.
  function restRotation(P, env, s) {
    const B = bodiesFor(P, env);
    const ctot = scl(add(add(scl([B.shell.c[0], 0, 0], B.shell.m), scl(B.pend.c, B.pend.m)),
      scl(carriageAt(P, B.car, s).c, B.car.m)), 1 / (B.shell.m + B.pend.m + B.car.m));
    const u = scl(ctot, 1 / norm(ctot));
    const axis = cross(u, [0, 0, -1]);
    const ang = Math.acos(clamp(-u[2], -1, 1));
    return { q: axisAngleQuat(axis, ang), R: quatMat(axisAngleQuat(axis, ang)) };
  }

  // Linearized pitch (about the axle) and roll (about the forward axis) models around the rest attitude.
  function linearModel(P, env, s) {
    const B = bodiesFor(P, env);
    const swing = P.wsMode === "swing";
    const posed = swing ? carriageAt(P, B.car, s || 0) : null;
    const R0 = restRotation(P, env, swing ? (s || 0) : 0).R;
    const R = P.R;
    const G = P.gear;
    let Ap = B.shell.I[0][0] + B.shell.m * R * R + P.rotorInertia;
    let Bp = B.shell.I[0][0] + B.shell.m * R * R - G * P.rotorInertia;
    let Jr = B.shell.I[1][1] + B.shell.m * R * R;
    let K = 0;
    let zc = 0;
    const carBody = swing ? { m: B.car.m, c: posed.c, I: posed.I } : B.car;
    for (const b of [B.pend, carBody]) {
      const r = mv(R0, b.c);
      const Iw = mm(mm(R0, b.I), mt(R0));
      Ap += Iw[0][0] + b.m * ((R + r[2]) ** 2 + r[1] ** 2);
      Bp += b.m * R * (R + r[2]);
      Jr += Iw[1][1] + b.m * ((R + r[2]) ** 2 + r[0] ** 2);
      K += GRAV * b.m * -r[2];
      if (b === carBody) zc = r[2];
    }
    return {
      Ap, Bp, K, Jr, Kr: K, cr: B.car.m * (R + zc), mcg: B.car.m * GRAV, mc: B.car.m,
      wn: Math.sqrt(K / Ap), wr: Math.sqrt(K / Jr), depth: K / GRAV / (B.pend.m + B.car.m),
    };
  }

  // ------------------------------------------------------------------ rigid-body model
  // State y: [x, y, q0..q3 (pendulum), alpha (shell vs pendulum about the axle), wx, wy, wz (pendulum, world), alpha']
  class BallModel {
    constructor(P, env) {
      this.P = P;
      this.env = env;
      this.R = P.R;
      this.G = P.gear;
      const B = bodiesFor(P, env);
      this.sh = B.shell;
      this.pe = B.pend;
      this.ca = B.car;
      this.M = B.shell.m + B.pend.m + B.car.m;
      this.imuPos = P.imuPos;
      this.curve = motorCurve(P, env);
      this.cd = P.stepperDamping;
      this.radPerStep = TAU / P.stepsPerRev;
    }

    // Pull-out torque of the main stepper at the current rotor speed, and the torque it applies.
    motor(alpha, ad, mc) {
      const thm = -this.G * alpha;
      const wm = -this.G * ad;
      const Tmax = this.curve.torqueAt(wm / this.radPerStep);
      return { tau: Tmax * Math.sin(50 * (mc.thetaCmd - thm)) - this.cd * (wm - mc.omegaCmd), Tmax };
    }

    deriv(y, ws, mc, out) {
      const Rp = quatMat([y[2], y[3], y[4], y[5]]);
      const alpha = y[6];
      const ad = y[10];
      const w = [y[7], y[8], y[9]];
      const e = [Rp[0][0], Rp[1][0], Rp[2][0]];
      const Rs = mm(Rp, rotX(alpha));
      const R = this.R;
      const G = this.G;
      const env = this.env;
      const Rz = [0, 0, R];
      const wxe = cross(w, e);
      const wsh = add(w, scl(e, ad));
      const abC = scl(cross(wxe, EZ), R * ad);
      const M = [[0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]];
      const f = [0, 0, 0, 0];
      const accs = [];

      const trans = (rho, colA, m, ab) => {
        const J = [cross(E3[0], rho), cross(E3[1], rho), cross(E3[2], rho), colA];
        const F = sub([0, 0, -m * GRAV], scl(ab, m));
        for (let i = 0; i < 4; i++) {
          for (let j = i; j < 4; j++) {
            const v = m * dot(J[i], J[j]);
            M[i][j] += v;
            if (j !== i) M[j][i] += v;
          }
          f[i] += dot(J[i], F);
        }
        if (out) accs.push({ J, ab, m });
      };
      const rot = (col3, Iw, wb, wb0, T) => {
        const Om = [E3[0], E3[1], E3[2], col3];
        const IO = Om.map((o) => mv(Iw, o));
        const Iwb = mv(Iw, wb0);
        const rhs = sub(sub(T, mv(Iw, wb)), cross(wb0, Iwb));
        for (let i = 0; i < 4; i++) {
          for (let j = i; j < 4; j++) {
            const v = dot(Om[i], IO[j]);
            M[i][j] += v;
            if (j !== i) M[j][i] += v;
          }
          f[i] += dot(Om[i], rhs);
        }
      };

      // pendulum
      const rp = mv(Rp, this.pe.c);
      const colP = cross(e, Rz);
      trans(add(rp, Rz), colP, this.pe.m, add(abC, cross(w, cross(w, rp))));
      let wsTorque = 0;
      if (this.P.wsMode === "swing") {
        // Weight rotates about the CAD Y axis through the origin. The stepper prescribes the angle.
        const posed = carriageAt(this.P, this.ca, ws.s);
        const rc = mv(Rp, posed.c);
        const ey = [Rp[0][1], Rp[1][1], Rp[2][1]];
        const thd = ws.sd;
        const thdd = ws.sdd;
        const aRel = add(scl(cross(ey, rc), thdd), scl(cross(ey, cross(ey, rc)), thd * thd));
        const cor = scl(cross(w, cross(ey, rc)), 2 * thd);
        trans(add(rc, Rz), colP, this.ca.m, add(abC, add(cross(w, cross(w, rc)), add(cor, aRel))));
        const Icw = mm(mm(Rp, posed.I), mt(Rp));
        rot([0, 0, 0], Icw, add(scl(ey, thdd), scl(cross(w, ey), thd)), add(w, scl(ey, thd)), [0, 0, 0]);
        rot([0, 0, 0], mm(mm(Rp, this.pe.I), mt(Rp)), [0, 0, 0], w, [0, 0, 0]);
        const tauG = dot(cross(rc, [0, 0, -this.ca.m * GRAV]), ey);
        const aboutAxis = posed.I[1][1] + this.ca.m * (posed.c[0] ** 2 + posed.c[2] ** 2);
        wsTorque = tauG + aboutAxis * thdd;
      } else {
        // carriage slides along the axle
        const rc = mv(Rp, add(this.ca.c, [ws.s, 0, 0]));
        trans(add(rc, Rz), colP, this.ca.m,
          add(add(abC, cross(w, cross(w, rc))), add(scl(wxe, 2 * ws.sd), scl(e, ws.sdd))));
        const Ipc = mm(mm(Rp, [0, 1, 2].map((i) => [0, 1, 2].map((j) => this.pe.I[i][j] + this.ca.I[i][j]))), mt(Rp));
        rot([0, 0, 0], Ipc, [0, 0, 0], w, [0, 0, 0]);
      }
      // shell
      const rs = mv(Rs, this.sh.c);
      const rhoS = add(rs, Rz);
      trans(rhoS, cross(e, rhoS), this.sh.m, add(add(abC, scl(cross(wxe, rs), ad)), cross(wsh, cross(wsh, rs))));
      const Is = mm(mm(Rs, this.sh.I), mt(Rs));
      const tauSpin = -env.spinTorque * Math.tanh(wsh[2] / env.spinRate);
      rot(e, Is, scl(wxe, ad), wsh, [0, 0, tauSpin]);
      // main rotor (inertia about its axis only; its mass is in the pendulum)
      const Ir = this.P.rotorInertia;
      const Irw = [0, 1, 2].map((i) => [0, 1, 2].map((j) => Ir * e[i] * e[j]));
      rot(scl(e, -G), Irw, scl(wxe, -G * ad), sub(w, scl(e, G * ad)), [0, 0, 0]);

      // rolling resistance at the centre, along the rolling direction
      const vc = scl(cross(wsh, EZ), R);
      const sp = norm(vc);
      if (sp > 1e-9) {
        const Frr = scl(vc, (-env.rollRes * this.M * GRAV * Math.tanh(sp / 0.01)) / sp);
        const Jc = [cross(E3[0], Rz), cross(E3[1], Rz), cross(E3[2], Rz), cross(e, Rz)];
        for (let i = 0; i < 4; i++) f[i] += dot(Jc[i], Frr);
      }
      // main stepper through the gear, bearing drag. Coupling 0: the pinion does not turn the ring.
      const mot = this.motor(alpha, ad, mc);
      f[3] += -G * mot.tau * env.mainCoupling - env.bearingDamp * ad;

      // The carriage can lean the ball toward +x, but the other way it stops after a few degrees.
      const lean = Math.asin(clamp(e[2], -1, 1));
      const leanStop = (env.leanStopDeg || 0) / DEG;
      if (env.leanStopDeg && lean > leanStop) {
        const axis = cross(e, EZ);
        const nAxis = norm(axis) || 1;
        const dir = scl(axis, 1 / nAxis);
        const rate = dot(w, dir);
        const tauStop = -80 * (lean - leanStop) - 1.5 * rate;
        f[0] += dir[0] * tauStop;
        f[1] += dir[1] * tauStop;
        f[2] += dir[2] * tauStop;
      }

      const ud = solve(M, f);
      const qd = [
        0.5 * (-w[0] * y[3] - w[1] * y[4] - w[2] * y[5]),
        0.5 * (w[0] * y[2] + w[1] * y[5] - w[2] * y[4]),
        0.5 * (-w[0] * y[5] + w[1] * y[2] + w[2] * y[3]),
        0.5 * (w[0] * y[4] - w[1] * y[3] + w[2] * y[2]),
      ];
      if (out) {
        out.M = M;
        const wd = [ud[0], ud[1], ud[2]];
        const ac = add(abC, scl(cross(add(wd, scl(e, ud[3])), EZ), R));
        const ri = mv(Rp, this.imuPos);
        out.aImu = add(add(ac, cross(wd, ri)), cross(w, cross(w, ri)));
        let Fg = [0, 0, this.M * GRAV];
        for (const a of accs) {
          let acc = a.ab;
          for (let k = 0; k < 4; k++) acc = add(acc, scl(a.J[k], ud[k]));
          Fg = add(Fg, scl(acc, a.m));
        }
        // force the weight-shift pinion has to push along the rail
        let aCar = accs[1].ab;
        for (let k = 0; k < 4; k++) aCar = add(aCar, scl(accs[1].J[k], ud[k]));
        out.Fws = this.ca.m * dot(add(aCar, [0, 0, GRAV]), e);
        out.N = Fg[2];
        out.Ft = Math.hypot(Fg[0], Fg[1]);
        out.tau = mot.tau;
        out.Tmax = mot.Tmax;
        out.wsTorque = wsTorque;
        out.vc = vc;
        out.Rp = Rp;
        out.wsh = wsh;
      }
      return [vc[0], vc[1], qd[0], qd[1], qd[2], qd[3], ad, ud[0], ud[1], ud[2], ud[3]];
    }
  }

  // ------------------------------------------------------------------ firmware Stepper (port of steppers.h)
  class Stepper {
    constructor(maxSpeed, accel) {
      this.maxSpeed = maxSpeed;
      this.accel = accel;
      this.goal = 0;
      this.speed = 0;
      this.pos = 0;
      this.phase = 0;
      this.target = 0;
      this.posMode = false;
      this.lo = -Infinity;
      this.hi = Infinity;
      this.lastAcc = 0;
    }
    setVelocity(v) {
      this.posMode = false;
      this.goal = clamp(v, -this.maxSpeed, this.maxSpeed);
    }
    moveTo(t) {
      this.target = t;
      this.posMode = true;
    }
    update(dt) {
      const old = this.speed;
      let goal = this.goal;
      if (this.posMode) {
        const d = this.target - this.pos;
        if (d === 0) {
          this.speed = 0;
          this.lastAcc = (this.speed - old) / dt;
          return;
        }
        goal = Math.sign(d) * Math.min(this.maxSpeed, Math.sqrt(2 * this.accel * Math.abs(d)));
      }
      const dv = this.accel * dt;
      if (goal > this.speed + dv) this.speed += dv;
      else if (goal < this.speed - dv) this.speed -= dv;
      else this.speed = goal;
      this.lastAcc = (this.speed - old) / dt;
    }
    blocked() {
      const fwd = this.speed > 0;
      return (fwd ? this.pos >= this.hi : this.pos <= this.lo) || (this.posMode && this.pos === this.target);
    }
    advance(dt) {
      if (this.speed === 0) return;
      const fwd = this.speed > 0;
      this.phase += Math.abs(this.speed) * dt;
      while (this.phase >= 1) {
        if (this.blocked()) {
          this.phase = 0;
          return;
        }
        this.phase -= 1;
        this.pos += fwd ? 1 : -1;
      }
    }
    contPos() {
      if (this.speed === 0 || this.blocked()) return this.pos;
      return this.pos + (this.speed > 0 ? this.phase : -this.phase);
    }
  }

  // ------------------------------------------------------------------ MPU6050 model
  // Mounting measured on the hard floor and fixed from here on. Sensor X lies along the axle, sensor Z
  // is up at rest, with the small tilt from the rest and rocking tests. The driving firmware's pitch
  // formula (atan2(-ax, az)) therefore reads the axle lean, and its roll formula reads the swing.
  const AXLE_IN_SENSOR = [0.983, -0.138, -0.124];
  const UP_AT_REST = [0.123, -0.009, 0.992];

  function mountBasis(primary, up) {
    const x = scl(primary, 1 / norm(primary));
    const z = scl(sub(up, scl(x, dot(x, up))), 1);
    const zn = scl(z, 1 / norm(z));
    const y = cross(zn, x);
    return [x, y, zn];
  }

  // Rows are the sensor axes expressed in the pendulum frame at rest, so Rsb * v_body = v_sensor.
  function sensorMount(R0) {
    const upB = mtv(R0, EZ);
    const Bb = mountBasis([1, 0, 0], upB);
    const Bs = mountBasis(AXLE_IN_SENSOR, UP_AT_REST);
    return mm(mt(Bs), Bb);
  }

  class Imu {
    constructor(P, Rmount, seed) {
      this.r = P.imuPos;
      this.R0 = Rmount;
      this.Rsb = sensorMount(Rmount);
      this.f = [0, 0, GRAV];
      this.n = rng(seed);
      // Bias measured at rest, both sessions: about −3.8 °/s on X. Each calib test removes its own.
      this.gbias = [-3.8, -0.01, -0.78].map((d) => d / DEG);
      this.accNoise = 0.0014 * GRAV;
      this.gyroNoise = 0.023 / DEG;
    }
    toSensor(vWorld, Rp) {
      return mv(this.Rsb, mtv(Rp, vWorld));
    }
    // DLPF_CFG 4 (21 Hz) as a first-order low-pass on the specific force.
    fast(aWorld, Rp, dt) {
      const s = this.toSensor(add(aWorld, [0, 0, GRAV]), Rp);
      const k = dt / (dt + 1 / (TAU * 21));
      this.f = this.f.map((v, i) => v + k * (s[i] - v));
    }
    sample(wWorld, Rp) {
      const g = this.toSensor(wWorld, Rp);
      return {
        ax: this.f[0] + this.n() * this.accNoise,
        ay: this.f[1] + this.n() * this.accNoise,
        az: this.f[2] + this.n() * this.accNoise,
        gx: g[0] + this.gbias[0] + this.n() * this.gyroNoise,
        gy: g[1] + this.gbias[1] + this.n() * this.gyroNoise,
        gz: g[2] + this.gbias[2] + this.n() * this.gyroNoise,
        Rsb: this.Rsb,
        bias: this.gbias,
      };
    }
    // What the flashed firmware reports: pitch from ax (the axle), roll from ay (the swing).
    firmwareTilt(Rp) {
      const g = this.toSensor([0, 0, GRAV], Rp);
      return { pitch: Math.atan2(-g[0], g[2]) * DEG, roll: Math.atan2(g[1], Math.abs(g[2])) * DEG };
    }
    // Pendulum swing about the axle, and axle lean, measured from the rest pose. Independent of the board.
    mechTilt(Rp) {
      const e = [Rp[0][0], Rp[1][0], Rp[2][0]];
      const z = [Rp[0][2], Rp[1][2], Rp[2][2]];
      const z0 = [this.R0[0][2], this.R0[1][2], this.R0[2][2]];
      const zp = sub(z, scl(e, dot(e, z)));
      const zp0 = sub(z0, scl(e, dot(e, z0)));
      const pitch = Math.atan2(dot(cross(zp0, zp), e), dot(zp0, zp)) * DEG;
      const roll = (Math.asin(clamp(-e[2], -1, 1)) - Math.asin(clamp(-this.R0[2][0], -1, 1))) * DEG;
      return { pitch, roll };
    }
  }

  const wrapDeg = (d) => {
    while (d <= -180) d += 360;
    while (d > 180) d -= 360;
    return d;
  };

  // ------------------------------------------------------------------ controllers
  function limitPid() {
    return { i: 0, ep: 0 };
  }
  function limitReduction(p, e, kp, ki, kd, iMax, outMax, dt) {
    if (e <= 0) {
      p.ep = e;
      p.i *= 0.88;
      if (p.i < 1e-4) p.i = 0;
      return 0;
    }
    const de = clamp((e - p.ep) / dt, -400, 400);
    p.ep = e;
    p.i = clamp(p.i + e * dt, 0, iMax);
    return clamp(kp * e + ki * p.i + kd * de, 0, outMax);
  }

  // Exact port of serviceControl() in firmware/ball_controller.ino.
  function firmwareController(name, over) {
    const o = Object.assign({
      mainAccel: 800, mainMax: 600, wsAccel: 1500, wsMax: 400, fbMax: 100,
      plTh: 90, plKp: 0.05, plKi: 0.001, plKd: 0.015,
      rollPid: false, rollKp: 5, rollKi: 0, rollKd: 0.5, rollSpMax: 30,
      rollTh: 30, rlKp: 0.05, rlKi: 0.001, rlKd: 0.015,
    }, over);
    let pp, rp, rl;
    return {
      name, o,
      kind: "firmware",
      reset(sim) {
        pp = limitPid();
        rp = { i: 0, ep: 0 };
        rl = limitPid();
        sim.main.accel = o.mainAccel;
        sim.main.maxSpeed = o.mainMax;
        sim.weight.accel = o.wsAccel;
        sim.weight.maxSpeed = o.wsMax;
      },
      tick(c) {
        const dt = c.Ts;
        const pitch = c.imu.pitch;
        const roll = c.imu.roll;
        let drive = 0;
        if (c.drive === 0) {
          pp = limitPid();
        } else {
          let e = 0;
          if (c.drive > 0 && pitch < -o.plTh) e = -o.plTh - pitch;
          else if (c.drive < 0 && pitch > o.plTh) e = pitch - o.plTh;
          const red = limitReduction(pp, e, o.plKp, o.plKi, o.plKd, 120, 1, dt);
          drive = clamp(c.drive * clamp(o.fbMax, 0, 100) * 0.01 * (1 - red), -100, 100);
        }
        c.main.setVelocity((drive / 100) * o.mainMax);

        if (o.rollPid) {
          let out = 0;
          if (c.steer === 0) {
            rp = { i: 0, ep: 0 };
            rl = limitPid();
          } else {
            const sp = (c.steer / 100) * o.rollSpMax;
            const e = wrapDeg(sp - roll);
            const de = clamp((e - rp.ep) / dt, -400, 400);
            rp.ep = e;
            rp.i = clamp(rp.i + e * dt, -50, 50);
            out = clamp(o.rollKp * e + o.rollKi * rp.i + o.rollKd * de, -100, 100);
            let le = 0;
            if (sp > 0.5 && roll > o.rollTh) le = roll - o.rollTh;
            else if (sp < -0.5 && roll < -o.rollTh) le = -o.rollTh - roll;
            out *= clamp(1 - limitReduction(rl, le, o.rlKp, o.rlKi, o.rlKd, 120, 1, dt), 0, 1);
            if (Math.abs(out) < 2) out = 0;
          }
          c.weight.setVelocity((out / 100) * o.wsMax);
        } else {
          c.weight.moveTo(c.center + Math.trunc((c.steer * c.half) / 100));
        }
      },
    };
  }

  // Zero-vibration shaper: two copies of the reference, the second delayed half a damped period.
  function zvShaper(w, zeta) {
    const wd = w * Math.sqrt(1 - zeta * zeta);
    const K = Math.exp((-zeta * Math.PI) / Math.sqrt(1 - zeta * zeta));
    return { delay: Math.PI / wd, a1: 1 / (1 + K), a2: K / (1 + K) };
  }

  // Open loop, no sensors: firmware-style ramps, then ZV-shaped so the pendulum ends each move without swinging.
  function shapedController(name, over) {
    const o = Object.assign({ mainAccel: 350, mainMax: 600, wsAccel: 1500, wsMax: 400, zeta: 0.03, shapeSteer: true, freqScale: 1 }, over);
    let lin, drv, wgt, hist;
    return {
      name, o,
      kind: "shaped",
      reset(sim) {
        lin = sim.lin;
        drv = zvShaper(lin.wn * o.freqScale, o.zeta);
        wgt = zvShaper(lin.wr * o.freqScale, o.zeta);
        hist = [];
        this.ramp = 0;
        this.wramp = 0;
        sim.main.maxSpeed = o.mainMax;
        sim.main.accel = 1e5;
        sim.weight.accel = o.wsAccel;
        sim.weight.maxSpeed = o.wsMax;
      },
      tick(c) {
        const Ts = c.Ts;
        const goal = (c.drive / 100) * o.mainMax;
        this.ramp += clamp(goal - this.ramp, -o.mainAccel * Ts, o.mainAccel * Ts);
        const wgoal = (c.steer * c.half) / 100;
        const wa = o.wsAccel * 0.5;
        const wv = Math.min(o.wsMax, Math.sqrt(2 * wa * Math.abs(wgoal - this.wramp)));
        this.wramp += clamp(wgoal - this.wramp, -wv * Ts, wv * Ts);
        hist.push({ t: c.t, v: this.ramp, w: this.wramp });
        while (hist.length > 2 && hist[1].t <= c.t - Math.max(drv.delay, wgt.delay) - Ts) hist.shift();
        const past = (d, key) => {
          for (let i = hist.length - 1; i >= 0; i--) if (hist[i].t <= c.t - d + 1e-9) return hist[i][key];
          return 0;
        };
        c.main.setVelocity(drv.a1 * this.ramp + drv.a2 * past(drv.delay, "v"));
        const wt = o.shapeSteer ? wgt.a1 * this.wramp + wgt.a2 * past(wgt.delay, "w") : this.wramp;
        c.weight.moveTo(c.center + Math.round(wt));
      },
    };
  }

  // Gyro + accelerometer attitude. th is the pendulum swing about the axle, ph the axle lean, both in the
  // pendulum frame. The board's own pitch/roll formulas are swapped relative to these because sensor X is the axle.
  function attitudeEstimator(lin, P) {
    const unit = (a) => scl(a, 1 / norm(a));
    return {
      g: [0, 0, 1], th: 0, ph: 0, v: 0, vPrev: 0, af: 0, thd: 0, phd: 0,
      update(c, tau) {
        const s = c.imu;
        const Ts = c.Ts;
        const b = s.bias || [0, 0, 0];
        const w = [s.gx - b[0], s.gy - b[1], s.gz - b[2]];
        let g = unit(add(this.g, scl(cross(this.g, w), Ts)));
        const R = s.Rsb;
        const wb = mtv(R, w);
        const gb = mtv(R, g);
        const fwd = mv(R, [0, 1, 0]);
        const right = cross(fwd, g);
        this.thd = -wb[0];
        this.phd = wb[1];
        const ad = -((c.main.speed * TAU) / P.stepsPerRev) / P.gear;
        this.v = -P.R * (this.thd + ad);
        this.af += ((this.v - this.vPrev) / Ts - this.af) * 0.3;
        this.vPrev = this.v;
        const aLat = -dot(w, g) * this.v;
        const f = sub([s.ax, s.ay, s.az], add(scl(fwd, this.af), scl(right, aLat)));
        const fn = norm(f);
        // trust the accelerometer less while it reads far from 1 g (step jolts, bumps)
        const k = (Ts / tau) * Math.exp(-((fn - GRAV) ** 2) / 2);
        g = unit(add(g, scl(sub(scl(f, 1 / fn), g), k)));
        this.g = g;
        this.th = Math.atan2(gb[1], gb[2]);
        this.ph = Math.atan2(gb[0], gb[2]);
      },
    };
  }

  // LQR on the linearized pendulum: pitch loop commands the main motor acceleration, roll loop the carriage
  // acceleration. Both run at the firmware's 50 Hz and need the MPU6050 gyro (firmware reads only the accel).
  function lqrController(name, over) {
    const o = Object.assign({
      topSpeed: 600, mainMax: 850, maxPitch: 15, maxPitchRate: 120, speedErr: 0.25, intErr: 1, maxAlphaAcc: 25,
      rollMax: 22, rollErr: 7, maxRollRate: 120, shiftErr: 8, maxShiftAcc: 0.35, wsMax: 400, tau: 1.0, refAccel: 0.9,
    }, over);
    let Kp, Kr, est, lin, P, integ, vref;
    return {
      name, o,
      kind: "lqr",
      reset(sim) {
        lin = sim.lin;
        P = sim.P;
        const r = 1 / o.maxAlphaAcc ** 2;
        const Ap = [[0, 1, 0, 0], [-lin.K / lin.Ap, 0, 0, 0], [0, 0, 0, 0], [0, 0, 1, 0]];
        const Bp = [0, -lin.Bp / lin.Ap, 1, 0];
        const vmax = (o.topSpeed * TAU) / P.stepsPerRev / P.gear;
        Kp = dlqr(Ap, Bp, [1 / (o.maxPitch / DEG) ** 2, 1 / (o.maxPitchRate / DEG) ** 2,
          1 / (o.speedErr * vmax) ** 2, 1 / (o.intErr) ** 2], r, FW.CONTROL_TS);
        const Ar = [[0, 1, 0, 0], [-lin.Kr / lin.Jr, 0, lin.mcg / lin.Jr, 0], [0, 0, 0, 1], [0, 0, 0, 0]];
        const Br = [0, -lin.cr / lin.Jr, 0, 1];
        Kr = dlqr(Ar, Br, [1 / (o.rollErr / DEG) ** 2, 1 / (o.maxRollRate / DEG) ** 2,
          1 / (o.shiftErr * 1e-3) ** 2, 1 / 0.05 ** 2], 1 / o.maxShiftAcc ** 2, FW.CONTROL_TS);
        this.Kp = Kp;
        this.Kr = Kr;
        est = attitudeEstimator(lin, P);
        integ = 0;
        vref = 0;
        sim.main.maxSpeed = o.mainMax;
        sim.weight.maxSpeed = o.wsMax;
      },
      est: () => est,
      tick(c) {
        const Ts = c.Ts;
        est.update(c, o.tau);
        const radStep = TAU / P.stepsPerRev;
        const vmax = (o.topSpeed * radStep) / P.gear;
        vref += clamp((c.drive / 100) * vmax - vref, -o.refAccel * vmax * Ts, o.refAccel * vmax * Ts);
        const ad = -((c.main.speed * radStep) / P.gear);
        const adRef = -vref;
        const x = [est.th, est.thd, ad - adRef, integ];
        let u = -(Kp[0] * x[0] + Kp[1] * x[1] + Kp[2] * x[2] + Kp[3] * x[3]);
        u = clamp(u, -o.maxAlphaAcc, o.maxAlphaAcc);
        // parked: stop chasing sensor noise with single full steps
        const parked = c.drive === 0 && Math.abs(vref) < 1e-3 && Math.abs(est.thd) < 0.15 &&
          Math.abs(c.main.speed) < 40;
        if (parked) {
          integ = 0;
          c.main.accel = 400;
          c.main.setVelocity(0);
        } else {
          const aSteps = (-P.gear * u) / radStep;
          let goal = c.main.speed + aSteps * Ts;
          const sat = Math.abs(goal) > o.mainMax;
          goal = clamp(goal, -o.mainMax, o.mainMax);
          if (!sat) integ = clamp(integ + (ad - adRef) * Ts, -2, 2);
          c.main.accel = Math.abs(aSteps) + 1;
          c.main.setVelocity(goal);
        }

        const mm_ = P.wsMmPerStep * 1e-3;
        const sMax = c.half * mm_;
        let phRef = ((c.steer / 100) * o.rollMax) / DEG;
        let sRef = (lin.Kr * phRef) / lin.mcg;
        if (Math.abs(sRef) > sMax * 0.95) {
          sRef = Math.sign(sRef) * sMax * 0.95;
          phRef = (sRef * lin.mcg) / lin.Kr;
        }
        const s = (c.weight.contPos() - c.center) * mm_;
        const sd = c.weight.speed * mm_;
        const xr = [est.ph - phRef, est.phd, s - sRef, sd];
        let ur = -(Kr[0] * xr[0] + Kr[1] * xr[1] + Kr[2] * xr[2] + Kr[3] * xr[3]);
        ur = clamp(ur, -o.maxShiftAcc, o.maxShiftAcc);
        const wa = ur / mm_;
        c.weight.accel = Math.abs(wa) + 1;
        c.weight.setVelocity(c.weight.speed + wa * Ts);
      },
    };
  }

  const PRESETS = {
    fw_default: () => firmwareController("Firmware as flashed (open loop)"),
    fw_limit: () => firmwareController("Firmware + pitch limit 30° + roll PID", { plTh: 30, plKp: 0.05, plKd: 0.015, rollPid: true }),
    fw_soft: () => firmwareController("Firmware, MAIN_ACCEL 250", { mainAccel: 250 }),
    shaped: () => shapedController("Input shaping (ZV), no sensors"),
    lqr: () => lqrController("LQR + gyro (state feedback)"),
  };

  // ------------------------------------------------------------------ simulation runtime
  class Sim {
    constructor(opts = {}) {
      this.P = opts.params || PARAMS;
      this.env = Object.assign({}, DEFAULT_ENV, opts.env || {});
      this.dt = opts.dt || 1 / 4000;
      this.seed = opts.seed || 1;
      this.historySec = opts.historySec || 30;
      this.controller = opts.controller || PRESETS.fw_default();
      this.reset();
    }

    reset() {
      const P = this.P;
      this.model = new BallModel(P, this.env);
      this.trim = this.env.trimSteps === "auto" ? autoTrimSteps(P, this.env) : Number(this.env.trimSteps) || 0;
      this.travel = P.wsTravelSteps;
      this.center0 = Math.trunc(this.travel / 2);
      this.center = this.center0 + this.trim;
      const sRest = P.wsMode === "swing" ? this.trim * P.wsRadPerStep : this.trim * P.wsMmPerStep * 1e-3;
      this.lin = P.wsMode === "swing" ? linearModel(P, this.env, sRest) : linearModel(P, this.env);
      const rest = restRotation(P, this.env, sRest);
      this.R0 = rest.R;
      this.y = [0, 0, ...rest.q, 0, 0, 0, 0, 0];
      this.main = new Stepper(FW.MAIN_MAX_SPEED, FW.MAIN_ACCEL);
      this.weight = new Stepper(FW.WEIGHT_MAX_SPEED, FW.WEIGHT_ACCEL);
      this.weight.pos = this.center;
      this.weight.target = this.center;
      this.weight.lo = P.wsMarginSteps;
      this.weight.hi = this.travel - P.wsMarginSteps;
      this.imu = new Imu(P, this.R0, this.seed);
      this.fwImu = { pitch: 0, roll: 0, init: false };
      this.t = 0;
      this.nextUpd = 0;
      this.nextCtl = 0;
      this.drive = 0;
      this.steer = 0;
      this.obs = {};
      this.hist = [];
      this.flipped = false;
      this.lostSteps = 0;
      this.wsSkip = false;
      this.ftLP = 0;
      this.nLP = this.model.M * GRAV;
      this.gripLP = 0;
      this.slipWarn = false;
      this.dist = 0;
      this.controller.reset(this);
    }

    setController(c) {
      this.controller = c;
      this.controller.reset(this);
    }

    setCommand(drive, steer) {
      this.drive = Math.round(clamp(drive, -100, 100));
      this.steer = Math.round(clamp(steer, -100, 100));
    }

    weightProfile() {
      const w = this.weight;
      const moving = w.speed !== 0 && !w.blocked();
      const perStep = this.P.wsMode === "swing" ? this.P.wsRadPerStep : this.P.wsMmPerStep * 1e-3;
      return {
        s: (w.contPos() - this.center0) * perStep,
        sd: moving ? w.speed * perStep : 0,
        sdd: moving ? w.lastAcc * perStep : 0,
      };
    }

    controlTick() {
      const Rp = this.obs.Rp || quatMat(this.y.slice(2, 6));
      const s = this.imu.sample([this.y[7], this.y[8], this.y[9]], Rp);
      const pn = wrapDeg(Math.atan2(-s.ax, s.az) * DEG);
      const rn = wrapDeg(Math.atan2(s.ay, Math.abs(s.az)) * DEG);
      const f = this.fwImu;
      if (!f.init) {
        f.pitch = pn;
        f.roll = rn;
        f.init = true;
      } else {
        f.pitch = wrapDeg(f.pitch + FW.IMU_ALPHA * wrapDeg(pn - f.pitch));
        f.roll = wrapDeg(f.roll + FW.IMU_ALPHA * wrapDeg(rn - f.roll));
      }
      const imu = Object.assign({ pitch: f.pitch, roll: f.roll }, s);
      this.controller.tick({
        t: this.t, Ts: FW.CONTROL_TS, drive: this.drive, steer: this.steer, imu,
        main: this.main, weight: this.weight, center: this.center, travel: this.travel,
        half: Math.min(this.center - this.P.wsMarginSteps, this.travel - this.P.wsMarginSteps - this.center),
      });
      this.record(imu);
    }

    record(imu) {
      const o = this.obs;
      if (!o.Rp) return;
      const tilt = this.imu.mechTilt(o.Rp);
      const fwdAxis = cross(EZ, [o.Rp[0][0], o.Rp[1][0], o.Rp[2][0]]);
      const heading = Math.atan2(fwdAxis[0], fwdAxis[1]);
      const v = o.vc;
      const speed = v[0] * Math.sin(heading) + v[1] * Math.cos(heading);
      const slip = this.slipSteps();
      const est = this.controller.est ? this.controller.est() : null;
      const h = {
        t: this.t, drive: this.drive, steer: this.steer,
        pitch: tilt.pitch, roll: tilt.roll, pitchFw: imu.pitch, rollFw: imu.roll,
        pitchEst: est ? est.th * DEG : null, rollEst: est ? est.ph * DEG : null,
        speed, heading, yawRate: 0, x: this.y[0], y: this.y[1],
        shift: this.P.wsMode === "swing"
          ? (this.weight.contPos() - this.center) * this.P.wsRadPerStep * DEG
          : (this.weight.contPos() - this.center) * this.P.wsMmPerStep,
        mainSps: this.main.speed, torqueUse: Math.abs(o.tau) / o.Tmax,
        slip, grip: this.gripLP, wsUse: o.wsUse,
      };
      const prev = this.hist[this.hist.length - 1];
      if (prev) {
        let dh = heading - (prev.heading % TAU);
        while (dh > Math.PI) dh -= TAU;
        while (dh < -Math.PI) dh += TAU;
        h.heading = prev.heading + dh;
        h.yawRate = (dh / (h.t - prev.t)) * DEG;
        this.dist += Math.hypot(h.x - prev.x, h.y - prev.y);
      }
      if (Math.abs(tilt.pitch) > 135) this.flipped = true;
      const lost = Math.abs(4 * Math.round(slip / 4));
      if (lost > this.lostSteps) this.lostSteps = lost;
      if (this.gripLP > this.env.mu) this.slipWarn = true;
      this.hist.push(h);
      const keep = this.historySec / FW.CONTROL_TS;
      if (this.hist.length > keep * 1.2) this.hist.splice(0, this.hist.length - keep);
    }

    // Main rotor lag behind the commanded step position, in full steps. Whole multiples of 4 are lost steps.
    slipSteps() {
      const thm = -this.P.gear * this.y[6];
      return (this.main.pos * this.model.radPerStep - thm) / this.model.radPerStep;
    }

    stepPhysics() {
      const h = this.dt;
      if (this.t >= this.nextUpd - 1e-12) {
        this.main.update(FW.STEPPER_TS);
        this.weight.update(FW.STEPPER_TS);
        this.nextUpd += FW.STEPPER_TS;
      }
      if (this.t >= this.nextCtl - 1e-12) {
        this.controlTick();
        this.nextCtl += FW.CONTROL_TS;
      }
      this.main.advance(h);
      this.weight.advance(h);
      const w0 = this.weightProfile();
      const wsAt = (tau) => ({ s: w0.s + w0.sd * tau + 0.5 * w0.sdd * tau * tau, sd: w0.sd + w0.sdd * tau, sdd: w0.sdd });
      const rp = this.model.radPerStep;
      const mc = { thetaCmd: this.main.pos * rp, omegaCmd: this.main.speed * rp };
      const y = this.y;
      const m = this.model;
      const out = {};
      const k1 = m.deriv(y, wsAt(0), mc, out);
      const y2 = y.map((v, i) => v + 0.5 * h * k1[i]);
      const k2 = m.deriv(y2, wsAt(h / 2), mc);
      const y3 = y.map((v, i) => v + 0.5 * h * k2[i]);
      const k3 = m.deriv(y3, wsAt(h / 2), mc);
      const y4 = y.map((v, i) => v + h * k3[i]);
      const k4 = m.deriv(y4, wsAt(h), mc);
      for (let i = 0; i < y.length; i++) y[i] += (h / 6) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]);
      const qn = Math.hypot(y[2], y[3], y[4], y[5]);
      for (let i = 2; i < 6; i++) y[i] /= qn;
      this.imu.fast(out.aImu, out.Rp, h);
      // friction needed / available, low-passed over 0.1 s so the full-step torque ripple averages out
      const k = h / 0.1;
      this.ftLP += k * (out.Ft - this.ftLP);
      this.nLP += k * (out.N - this.nLP);
      this.gripLP = this.ftLP / Math.max(this.nLP, 1e-6);
      // weight-shift motor: torque needed versus its pull-out torque
      let need;
      if (this.P.wsMode === "swing") {
        const gear = this.P.wsGear || 1;
        need = Math.abs(out.wsTorque || 0) / gear + Math.abs(this.P.rotorInertia * w0.sdd * gear);
      } else {
        const r = this.P.wsPitchRadius;
        need = Math.abs(out.Fws * r + (this.P.rotorInertia * w0.sdd) / r);
      }
      const avail = this.model.curve.torqueAt(this.weight.speed);
      out.wsUse = need / avail;
      if (out.wsUse > 1) this.wsSkip = true;
      this.obs = out;
      this.t += h;
    }

    advance(T) {
      const end = this.t + T - 1e-12;
      while (this.t < end) this.stepPhysics();
    }

    // Snapshot for drawing.
    pose() {
      const Rp = quatMat(this.y.slice(2, 6));
      return {
        x: this.y[0], y: this.y[1], Rp, alpha: this.y[6], s: this.weightProfile().s,
        R0: this.R0, P: this.P, flipped: this.flipped,
      };
    }
  }

  const api = {
    Sim, BallModel, Stepper, Imu, PRESETS, FLOORS, DEFAULT_ENV, FW, linearModel, restRotation, dlqr, autoTrimSteps, motorCurve,
    firmwareController, shapedController, lqrController, quatMat, mv, mtv, DEG,
  };
  if (typeof module !== "undefined") module.exports = api;
  else root.BallSim = api;
})(this);
