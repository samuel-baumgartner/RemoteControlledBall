#pragma once
// Recording buffer and the on-board analysis of every test. No hardware access, so calib/test/ can
// compile it on a PC and feed it twin data.
#include <math.h>

constexpr float ACC_LSB = 8192.0f;  // ±4 g
constexpr float GYR_LSB = 65.5f;    // ±500 °/s
constexpr float BALL_R = 0.0975f;
constexpr float GEAR = 60.0f / 16.0f;
constexpr float M_PER_STEP = 2.0f * PI * BALL_R / (200.0f * GEAR);
constexpr float WS_MM_PER_STEP = 15.0f * PI / 200.0f;  // 15T module 1 pinion
constexpr float QUIET_S = 0.8f;  // every test starts with the ball still: gyro bias and "up" come from here
constexpr float HOLD_DRIVE_S = 5.4f;  // how long the hold-the-push test powers the main motor

int32_t travel = 0;

// ---------------------------------------------------------------- recording buffer

struct __attribute__((packed)) Sample {
  uint16_t t_ms;
  int16_t a[3];
  int16_t g[3];
  int16_t sps;   // main motor, full steps/s
  int16_t wpos;  // weight, full steps from the centre
};
constexpr size_t kMaxSamples = 1500;
Sample buf[kMaxSamples];
size_t n_samples = 0;
uint32_t sample_us = 10000;

inline float tS(size_t i) { return buf[i].t_ms * 1e-3f; }

size_t idxAt(float t) {
  size_t i = 0;
  while (i < n_samples && tS(i) < t) i++;
  return i;
}

void accOf(size_t i, float o[3]) {
  for (int k = 0; k < 3; k++) o[k] = buf[i].a[k] / ACC_LSB;
}

void gyrOf(size_t i, const float b[3], float o[3]) {
  for (int k = 0; k < 3; k++) o[k] = buf[i].g[k] / GYR_LSB - b[k];
}

float dot3(const float a[3], const float b[3]) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }

void cross3(const float a[3], const float b[3], float o[3]) {
  o[0] = a[1] * b[2] - a[2] * b[1];
  o[1] = a[2] * b[0] - a[0] * b[2];
  o[2] = a[0] * b[1] - a[1] * b[0];
}

float norm3(float a[3]) {
  const float n = sqrtf(dot3(a, a));
  if (n > 1e-9f) {
    for (int k = 0; k < 3; k++) a[k] /= n;
  }
  return n;
}

void meanAcc(float t0, float t1, float o[3]) {
  o[0] = o[1] = o[2] = 0;
  int n = 0;
  for (size_t i = idxAt(t0); i < n_samples && tS(i) < t1; i++, n++) {
    float a[3];
    accOf(i, a);
    for (int k = 0; k < 3; k++) o[k] += a[k];
  }
  for (int k = 0; k < 3; k++) o[k] /= n ? n : 1;
}

void meanGyr(float t0, float t1, float o[3]) {
  const float z[3] = {0, 0, 0};
  o[0] = o[1] = o[2] = 0;
  int n = 0;
  for (size_t i = idxAt(t0); i < n_samples && tS(i) < t1; i++, n++) {
    float g[3];
    gyrOf(i, z, g);
    for (int k = 0; k < 3; k++) o[k] += g[k];
  }
  for (int k = 0; k < 3; k++) o[k] /= n ? n : 1;
}

// Axis the gyro turns around most (largest eigenvector of sum g g^T): the axle while the pendulum swings.
void mainAxis(float t0, float t1, const float b[3], float v[3]) {
  float C[3][3] = {};
  for (size_t i = idxAt(t0); i < n_samples && tS(i) < t1; i++) {
    float g[3];
    gyrOf(i, b, g);
    for (int r = 0; r < 3; r++)
      for (int c = 0; c < 3; c++) C[r][c] += g[r] * g[c];
  }
  v[0] = 0.58f, v[1] = 0.57f, v[2] = 0.58f;
  for (int it = 0; it < 40; it++) {
    float w[3];
    for (int r = 0; r < 3; r++) w[r] = C[r][0] * v[0] + C[r][1] * v[1] + C[r][2] * v[2];
    if (norm3(w) < 1e-9f) return;
    for (int k = 0; k < 3; k++) v[k] = w[k];
  }
}

// The axle is close to horizontal: drop the part along "up".
void flatten(float v[3], const float up[3]) {
  const float d = dot3(v, up);
  for (int k = 0; k < 3; k++) v[k] -= d * up[k];
  norm3(v);
}

// A world-fixed direction seen from the sensor turns by -w*dt (Rodrigues).
void propagate(float v[3], const float w_dps[3], float dt) {
  float k[3] = {w_dps[0], w_dps[1], w_dps[2]};
  const float ang = -norm3(k) * dt / RAD_TO_DEG;
  if (fabsf(ang) < 1e-9f) return;
  float kv[3];
  cross3(k, v, kv);
  const float c = cosf(ang), s = sinf(ang), kd = dot3(k, v) * (1.0f - c);
  for (int i = 0; i < 3; i++) v[i] = v[i] * c + kv[i] * s + k[i] * kd;
  norm3(v);
}

// Walks the recording with "up" tracked by the gyro from the still start (yaw doesn't leak in), pulled
// slowly (2 s) towards the accelerometer whenever it reads close to 1 g.
template <typename F>
void walkUp(const float b[3], const float up0[3], F fn) {
  float up[3] = {up0[0], up0[1], up0[2]};
  for (size_t i = 0; i < n_samples; i++) {
    float g[3], a[3];
    gyrOf(i, b, g);
    if (i) {
      const float dt = tS(i) - tS(i - 1);
      propagate(up, g, dt);
      accOf(i, a);
      if (fabsf(norm3(a) - 1.0f) < 0.1f) {
        const float k = fminf(1.0f, dt / 2.0f);
        for (int c = 0; c < 3; c++) up[c] += k * (a[c] - up[c]);
        norm3(up);
      }
    }
    fn(i, tS(i), up, g);
  }
}

// Swing angle of the pendulum about axle a: how far "up" turned around a since the start.
float angleAbout(const float up0[3], const float up[3], const float a[3]) {
  float p0[3] = {up0[0], up0[1], up0[2]}, p[3] = {up[0], up[1], up[2]}, c[3];
  flatten(p0, a);
  flatten(p, a);
  cross3(p0, p, c);
  return atan2f(dot3(c, a), dot3(p0, p)) * RAD_TO_DEG;
}

// ---------------------------------------------------------------- tests

enum class Kind : uint8_t { None, Rest, Rock, Weight, Drive, Turn, Hold };

const char *kindName(Kind k) {
  switch (k) {
    case Kind::Rest: return "rest";
    case Kind::Rock: return "rock";
    case Kind::Weight: return "weight";
    case Kind::Drive: return "drive";
    case Kind::Turn: return "turn";
    case Kind::Hold: return "hold";
    default: return "none";
  }
}

struct {
  Kind kind = Kind::None;
  uint32_t t0_ms = 0;
  float T = 0;
  float A = 250, V = 400, C = 4, dir = 1, side = 1, D = 6;
  int pulses = 0;  // main STEP pulses actually sent during the test (microstep-scaled back to full steps)
  String floor = "hard";
  const char *phase = "";
} test;

bool have_rest = false;
float rest_bias[3] = {0, 0, 0};
float rest_up[3] = {0, 0, 1};

uint32_t result_seq = 0;
constexpr int kHistory = 12;
String history[kHistory];
int history_n = 0;

void addResult(const String &json) {
  if (history_n == kHistory) {
    for (int i = 1; i < kHistory; i++) history[i - 1] = history[i];
    history_n--;
  }
  history[history_n++] = json;
  result_seq++;
}

float tUp() { return test.V / test.A; }
float turnStart() { return QUIET_S + tUp() + 1.5f; }

String num(float v, int d = 2) { return isfinite(v) ? String(v, d) : String("null"); }

String vec(const float v[3], int d = 3) { return "[" + num(v[0], d) + "," + num(v[1], d) + "," + num(v[2], d) + "]"; }

String header() {
  String j = "{\"test\":\"";
  j += kindName(test.kind);
  j += "\",\"floor\":\"" + test.floor + "\",\"samples\":" + String(n_samples);
  j += ",\"rateHz\":" + num(n_samples > 1 ? (n_samples - 1) / (tS(n_samples - 1) - tS(0)) : 0, 1);
  return j;
}

String analyzeRest() {
  float up[3], b[3];
  meanAcc(0, 99, up);
  meanGyr(0, 99, b);
  float sa = 0, sg = 0;
  for (size_t i = 0; i < n_samples; i++) {
    float a[3], g[3];
    accOf(i, a);
    gyrOf(i, b, g);
    for (int k = 0; k < 3; k++) {
      sa += (a[k] - up[k]) * (a[k] - up[k]);
      sg += g[k] * g[k];
    }
  }
  const float n = n_samples ? 3.0f * n_samples : 1.0f;
  String j = header();
  j += ",\"pitchRaw\":" + num(atan2f(-up[0], up[2]) * RAD_TO_DEG, 1);
  j += ",\"rollRaw\":" + num(atan2f(up[1], fabsf(up[2])) * RAD_TO_DEG, 1);
  float u[3] = {up[0], up[1], up[2]};
  const float g = norm3(u);
  j += ",\"gravityG\":" + num(g, 3) + ",\"up\":" + vec(u);
  j += ",\"gyroBias\":" + vec(b, 2);
  j += ",\"accNoiseMg\":" + num(sqrtf(sa / n) * 1000.0f, 1) + ",\"gyroNoiseDps\":" + num(sqrtf(sg / n), 3) + "}";
  for (int k = 0; k < 3; k++) {
    rest_bias[k] = b[k];
    rest_up[k] = u[k];
  }
  have_rest = true;
  return j;
}

// Free swing after the hand lets go: half swings between direction changes of the swing rate.
String analyzeRock() {
  float b[3], a[3], up0[3];
  meanGyr(0, QUIET_S, b);
  meanAcc(0, QUIET_S, up0);
  norm3(up0);
  mainAxis(QUIET_S, 99, b, a);
  flatten(a, up0);
  struct Seg {
    float area, tPeak, peak, t0, t1;
    int sign;
  };
  constexpr int kSeg = 24;
  constexpr float TH = 4.0f;  // °/s
  Seg seg[kSeg];
  int ns = 0;
  int cur = 0;
  for (size_t i = idxAt(QUIET_S); i + 1 < n_samples; i++) {
    float g[3];
    gyrOf(i, b, g);
    const float r = dot3(g, a);
    const float dt = tS(i + 1) - tS(i);
    if (fabsf(r) > TH) {
      const int s = r > 0 ? 1 : -1;
      if (s != cur) {
        if (ns == kSeg) break;
        seg[ns++] = {0, tS(i), 0, tS(i), tS(i), s};
        cur = s;
      }
      Seg &q = seg[ns - 1];
      q.t1 = tS(i);
      if (fabsf(r) > q.peak) {
        q.peak = fabsf(r);
        q.tPeak = tS(i);
      }
    }
    if (ns) seg[ns - 1].area += r * dt;
  }
  // last run of back-to-back swings (the hand-held part ends with a still pause)
  int best0 = 0, best1 = 0;
  bool chain = false;
  for (int s0 = 0; s0 < ns;) {
    int s1 = s0 + 1;
    while (s1 < ns && seg[s1].t0 - seg[s1 - 1].t1 < 0.35f && fabsf(seg[s1].area) > 1.5f) s1++;
    if (s1 - s0 >= 2) {
      best0 = s0, best1 = s1, chain = true;
    } else if (!chain && s1 - s0 > best1 - best0) {
      best0 = s0, best1 = s1;
    }
    s0 = s1;
  }
  String j = header();
  j += ",\"axis\":" + vec(a);
  String hs = "[", hp = "[";
  float sumHp = 0, sumLoss = 0, sumRatio = 0;
  int nHp = 0, nLoss = 0;
  for (int k = best0; k < best1 && k < best0 + 8; k++) {
    if (k > best0) hs += ",";
    hs += num(fabsf(seg[k].area), 1);
    if (k + 1 < best1) {
      const float d = seg[k + 1].tPeak - seg[k].tPeak;
      if (nHp) hp += ",";
      hp += num(d, 2);
      if (nHp < 4) sumHp += d;
      nHp++;
      if (nLoss < 3) {
        sumLoss += (fabsf(seg[k].area) - fabsf(seg[k + 1].area)) * 0.5f;
        sumRatio += fabsf(seg[k + 1].area) / fmaxf(fabsf(seg[k].area), 1e-3f);
        nLoss++;
      }
    }
  }
  j += ",\"halfSwingsDeg\":" + hs + "],\"halfPeriodsS\":" + hp + "]";
  j += ",\"periodS\":" + num(nHp ? 2.0f * sumHp / min(nHp, 4) : NAN);
  j += ",\"lossPerHalfSwingDeg\":" + num(nLoss ? sumLoss / nLoss : NAN, 1);
  j += ",\"ratioPerHalfSwing\":" + num(nLoss ? sumRatio / nLoss : NAN, 2);
  j += "}";
  return j;
}

// Signed angle from u0 to u around n.
float signedAngle(const float u0[3], const float u[3], const float n[3]) {
  float c[3];
  cross3(u0, u, c);
  const float ang = acosf(constrain(dot3(u0, u), -1.0f, 1.0f)) * RAD_TO_DEG;
  return dot3(c, n) < 0 ? -ang : ang;
}

String analyzeWeight() {
  float u0[3], um[3], up[3], ub[3], n[3];
  meanAcc(0.2f, 0.9f, u0);
  meanAcc(4.0f, 4.9f, um);
  meanAcc(8.0f, 8.9f, up);
  meanAcc(12.0f, 12.9f, ub);
  norm3(u0), norm3(um), norm3(up), norm3(ub);
  cross3(um, up, n);
  norm3(n);
  auto posAt = [](float t) { size_t i = idxAt(t); return i < n_samples ? buf[i].wpos * WS_MM_PER_STEP : NAN; };
  const float rm = signedAngle(u0, um, n), rp = signedAngle(u0, up, n);
  const float sm = posAt(4.8f), sp = posAt(8.8f);
  String j = header();
  j += ",\"rollMinusDeg\":" + num(rm, 1) + ",\"rollPlusDeg\":" + num(rp, 1) + ",\"rollBackDeg\":" + num(signedAngle(u0, ub, n), 1);
  j += ",\"shiftMinusMm\":" + num(sm, 1) + ",\"shiftPlusMm\":" + num(sp, 1);
  j += ",\"degPerMm\":" + num((rp - rm) / (sp - sm), 3) + ",\"travelSteps\":" + String(travel) + "}";
  return j;
}

String analyzeDrive() {
  float b[3], a[3], up0[3];
  meanGyr(0, QUIET_S - 0.1f, b);
  meanAcc(0, QUIET_S - 0.1f, up0);
  norm3(up0);
  const float tu = tUp(), tEnd = QUIET_S + tu + test.C, T = tS(n_samples - 1);
  // the axle from the speed-up, where the pendulum swings most; later the ball's curving can dominate
  mainAxis(QUIET_S, QUIET_S + tu + 0.8f, b, a);
  flatten(a, up0);
  // + = pendulum lags behind the motion
  float s = 0;
  walkUp(b, up0, [&](size_t, float t, const float *up, const float *) {
    if (t >= QUIET_S && t < QUIET_S + tu) s += angleAbout(up0, up, a);
  });
  if (s < 0) {
    for (int k = 0; k < 3; k++) a[k] = -a[k];
  }
  float peakUp = 0, cMean = 0, cMin = 1e9f, cMax = -1e9f, vib = 0, endMean = 0, rLp = 0, heading = 0, t_prev = 0;
  float turned = 0;
  int nc = 0, ne = 0;
  const float c0 = tEnd - fminf(2.2f, test.C);
  walkUp(b, up0, [&](size_t, float t, const float *up, const float *g) {
    const float th = angleAbout(up0, up, a);
    const float dt = t - t_prev;
    if (t >= QUIET_S && t < tEnd + tu) heading += dot3(g, up) * dt;  // + = left
    if (t >= QUIET_S && t < tEnd + tu && t_prev > 0) turned += sqrtf(dot3(g, g)) * dt;
    t_prev = t;
    const float r = dot3(g, a);
    rLp += 0.3f * (r - rLp);
    if (t >= QUIET_S && t < QUIET_S + tu + 0.8f) peakUp = fmaxf(peakUp, fabsf(th));
    if (t >= c0 && t < tEnd) {
      cMean += th;
      cMin = fminf(cMin, th);
      cMax = fmaxf(cMax, th);
      vib += (r - rLp) * (r - rLp);
      nc++;
    }
    if (t >= T - 0.5f) {
      endMean += th;
      ne++;
    }
  });
  cMean /= nc ? nc : 1;
  endMean /= ne ? ne : 1;
  float peakStop = 0, settle = 0;
  walkUp(b, up0, [&](size_t, float t, const float *up, const float *) {
    if (t < tEnd) return;
    const float e = fabsf(angleAbout(up0, up, a) - endMean);
    peakStop = fmaxf(peakStop, e);
    if (e > 3.0f) settle = t - tEnd;
  });
  String j = header();
  j += ",\"accel\":" + num(test.A, 0) + ",\"speed\":" + num(test.V, 0) + ",\"cruiseS\":" + num(test.C, 1) + ",\"dir\":" + num(test.dir, 0);
  j += ",\"axis\":" + vec(a);
  j += ",\"peakSpeedUpDeg\":" + num(peakUp, 1) + ",\"cruiseTiltDeg\":" + num(cMean, 1) + ",\"cruiseSwingDeg\":" + num(cMax - cMin, 1);
  j += ",\"peakAfterStopDeg\":" + num(peakStop, 1) + ",\"calmAfterS\":" + num(settle, 1) + ",\"endAngleDeg\":" + num(endMean, 1);
  j += ",\"vibrationDps\":" + num(nc ? sqrtf(vib / nc) : 0, 1);
  j += ",\"curveDeg\":" + num(fabsf(heading), 0) + ",\"curvesTo\":\"";
  j += heading > 0 ? "left" : "right";
  j += "\"";
  float shiftSum = 0, shiftPeak = 0;
  int ns = 0;
  for (size_t i = 0; i < n_samples; i++) {
    const float t = tS(i);
    if (t < QUIET_S || t >= tEnd + tu) continue;
    shiftSum += buf[i].wpos;
    shiftPeak = fmaxf(shiftPeak, fabsf(buf[i].wpos));
    ns++;
  }
  j += ",\"steerMeanMm\":" + num(ns ? shiftSum / ns * WS_MM_PER_STEP : 0, 1);
  j += ",\"steerPeakSteps\":" + num(shiftPeak, 0);
  j += ",\"commandedDistM\":" + num(test.V * (test.C + tu) * M_PER_STEP, 2) + ",\"speedMs\":" + num(test.V * M_PER_STEP, 2);
  j += ",\"stepsPulsed\":" + String(test.pulses) + ",\"pendulumTurnDeg\":" + num(turned, 1) + ",\"driveResult\":\"";
  if (abs(test.pulses) < 20) {
    j += "no step pulses were sent";
  } else if (turned < 8.0f) {
    j += "step pulses sent, ball did not turn";
  } else {
    j += "ball turned";
  }
  j += "\"}";
  return j;
}

String analyzeHold() {
  float b[3], a[3], up0[3];
  meanGyr(0, QUIET_S - 0.1f, b);
  meanAcc(0, QUIET_S - 0.1f, up0);
  norm3(up0);
  const float tEnd = QUIET_S + HOLD_DRIVE_S;
  mainAxis(QUIET_S, QUIET_S + 1.6f, b, a);
  flatten(a, up0);
  float s = 0;
  walkUp(b, up0, [&](size_t, float t, const float *up, const float *) {
    if (t >= QUIET_S && t < QUIET_S + 1.2f) s += angleAbout(up0, up, a);
  });
  if (s < 0) {
    for (int k = 0; k < 3; k++) a[k] = -a[k];
  }
  float mean = 0, lo = 1e9f, hi = -1e9f, heading = 0, turned = 0, t_prev = 0, endMean = 0;
  float shiftSum = 0, shiftPeak = 0, spsPeak = 0;
  int n = 0, ns = 0, ne = 0;
  const float T = tS(n_samples - 1);
  walkUp(b, up0, [&](size_t i, float t, const float *up, const float *g) {
    const float th = angleAbout(up0, up, a);
    const float dt = t - t_prev;
    if (t >= QUIET_S && t < tEnd && t_prev > 0) {
      heading += dot3(g, up) * dt;
      turned += sqrtf(dot3(g, g)) * dt;
    }
    t_prev = t;
    if (t >= QUIET_S + 1.2f && t < tEnd - 0.4f) {
      mean += th;
      lo = fminf(lo, th);
      hi = fmaxf(hi, th);
      n++;
      spsPeak = fmaxf(spsPeak, fabsf(buf[i].sps));
    }
    if (t >= QUIET_S && t < tEnd) {
      shiftSum += buf[i].wpos;
      shiftPeak = fmaxf(shiftPeak, fabsf(buf[i].wpos));
      ns++;
    }
    if (t >= T - 0.5f) {
      endMean += th;
      ne++;
    }
  });
  String j = header();
  j += ",\"holdMeanDeg\":" + num(n ? mean / n : 0, 1);
  j += ",\"holdSwingDeg\":" + num(n ? hi - lo : 0, 1);
  j += ",\"holdMinDeg\":" + num(n ? lo : 0, 1);
  j += ",\"peakSps\":" + num(spsPeak, 0);
  j += ",\"endAngleDeg\":" + num(ne ? endMean / ne : 0, 1);
  j += ",\"curveDeg\":" + num(fabsf(heading), 0) + ",\"curvesTo\":\"";
  j += heading > 0 ? "left" : "right";
  j += "\",\"steerMeanMm\":" + num(ns ? shiftSum / ns * WS_MM_PER_STEP : 0, 1);
  j += ",\"steerPeakSteps\":" + num(shiftPeak, 0);
  j += ",\"stepsPulsed\":" + String(test.pulses) + ",\"pendulumTurnDeg\":" + num(turned, 1) + ",\"driveResult\":\"";
  if (abs(test.pulses) < 20) j += "no step pulses were sent";
  else if (turned < 8.0f) j += "step pulses sent, ball did not turn";
  else j += "ball turned";
  j += "\"}";
  return j;
}

String analyzeTurn() {
  float b[3], up0[3];
  meanGyr(0, QUIET_S - 0.1f, b);
  meanAcc(0, QUIET_S - 0.1f, up0);
  norm3(up0);
  const float t1 = turnStart();
  float yawSum = 0, heading = 0, uS[3] = {0, 0, 0}, uT[3] = {0, 0, 0}, t_prev = 0;
  int ny = 0;
  walkUp(b, up0, [&](size_t, float t, const float *up, const float *g) {
    const float yaw = dot3(g, up);  // + = counter-clockwise seen from above = left
    if (t >= t1) heading += yaw * (t - t_prev);
    t_prev = t;
    if (t >= t1 + test.D * 0.5f && t < t1 + test.D) {
      yawSum += yaw;
      ny++;
      for (int c = 0; c < 3; c++) uT[c] += up[c];
    }
    if (t >= t1 - 1.0f && t < t1) {
      for (int c = 0; c < 3; c++) uS[c] += up[c];
    }
  });
  norm3(uS);
  norm3(uT);
  const float yaw = ny ? yawSum / ny : NAN;
  String j = header();
  j += ",\"speed\":" + num(test.V, 0) + ",\"side\":" + num(test.side, 0) + ",\"turnS\":" + num(test.D, 1);
  j += ",\"yawRateDps\":" + num(fabsf(yaw), 1) + ",\"turnsTo\":\"";
  j += yaw > 0 ? "left" : "right";
  j += "\",\"rollInTurnDeg\":" + num(acosf(constrain(dot3(uS, uT), -1.0f, 1.0f)) * RAD_TO_DEG, 1);
  j += ",\"radiusM\":" + num(test.V * M_PER_STEP / fabsf(yaw / RAD_TO_DEG), 2);
  j += ",\"headingChangeDeg\":" + num(fabsf(heading), 0) + "}";
  return j;
}

