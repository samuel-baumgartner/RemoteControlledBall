// Runs the on-board analysis (calib/src/analysis.h) on a CSV recording on the PC.
//   g++ -std=c++17 -O2 -o /tmp/host_test calib/test/host_test.cpp
//   /tmp/host_test <file.csv> <rest|rock|weight|drive|turn> [A V C dir side D]
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <string>

#define PI 3.14159265358979f
#define RAD_TO_DEG 57.2957795f
template <typename T, typename L, typename H>
T constrain(T v, L lo, H hi) { return v < lo ? lo : v > hi ? hi : v; }
using std::min;

class String {
 public:
  String() = default;
  String(const char *s) : s_(s) {}
  String(const std::string &s) : s_(s) {}
  String(float v, int d) {
    char b[48];
    snprintf(b, sizeof b, "%.*f", d, v);
    s_ = b;
  }
  String(int v) : s_(std::to_string(v)) {}
  String(long v) : s_(std::to_string(v)) {}
  String(unsigned v) : s_(std::to_string(v)) {}
  String(unsigned long v) : s_(std::to_string(v)) {}
  String &operator+=(const String &o) { s_ += o.s_; return *this; }
  String &operator+=(const char *o) { s_ += o; return *this; }
  friend String operator+(String a, const String &b) { return a += b; }
  friend String operator+(String a, const char *b) { return a += b; }
  friend String operator+(const char *a, const String &b) { return String(a) += b; }
  size_t length() const { return s_.size(); }
  const char *c_str() const { return s_.c_str(); }

 private:
  std::string s_;
};

#include "../src/analysis.h"

int main(int argc, char **argv) {
  if (argc < 3) return 1;
  std::ifstream in(argv[1]);
  std::string line;
  std::getline(in, line);
  while (std::getline(in, line) && n_samples < kMaxSamples) {
    std::stringstream ss(line);
    float v[9];
    char comma;
    for (int k = 0; k < 9; k++) {
      ss >> v[k];
      if (k < 8) ss >> comma;
    }
    Sample &s = buf[n_samples++];
    s.t_ms = static_cast<uint16_t>(lroundf(v[0] * 1000));
    for (int k = 0; k < 3; k++) {
      s.a[k] = static_cast<int16_t>(lroundf(v[1 + k] * ACC_LSB));
      s.g[k] = static_cast<int16_t>(lroundf(v[4 + k] * GYR_LSB));
    }
    s.sps = static_cast<int16_t>(v[7]);
    s.wpos = static_cast<int16_t>(v[8]);
  }
  const std::string k = argv[2];
  auto arg = [&](int i, float d) { return argc > i ? std::stof(argv[i]) : d; };
  test.A = arg(3, 250), test.V = arg(4, 400), test.C = arg(5, 4), test.dir = arg(6, 1), test.side = arg(7, 1), test.D = arg(8, 6);
  travel = 181;
  String r;
  if (k == "rest") test.kind = Kind::Rest, r = analyzeRest();
  if (k == "rock") test.kind = Kind::Rock, r = analyzeRock();
  if (k == "weight") test.kind = Kind::Weight, r = analyzeWeight();
  if (k == "drive") test.kind = Kind::Drive, r = analyzeDrive();
  if (k == "turn") test.kind = Kind::Turn, r = analyzeTurn();
  printf("%s\n", r.c_str());
}
