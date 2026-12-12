"""Small host-side equivalence check; this does not benchmark ESP hardware."""

import copy
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from export_esp_policy import generate, validate


MODEL = {
    "schema_version": 1,
    "observation_names": ["pitch", "roll", "command"],
    "observation_mean": [1, -2, 0],
    "observation_std": [2, .5, 1],
    "observation_clip": 2,
    "layers": [
        {"weights": [[.5, -.25, .1], [-.4, .3, .2]], "bias": [.2, -.1], "activation": "tanh"},
        {"weights": [[1, -.5], [.3, .7]], "bias": [-.1, .2], "activation": "relu"},
        {"weights": [[2, -1], [-.2, 3]], "bias": [.1, -.1], "activation": "identity"},
    ],
    "action_low": [-1, -.5],
    "action_high": [1, .5],
}


def reference(observation):
    values = [max(-2, min(2, (x - mean) / std)) for x, mean, std in zip(
        observation, MODEL["observation_mean"], MODEL["observation_std"])]
    for layer in MODEL["layers"]:
        values = [sum(a * b for a, b in zip(row, values)) + bias
                  for row, bias in zip(layer["weights"], layer["bias"])]
        if layer["activation"] == "tanh":
            values = [math.tanh(x) for x in values]
        elif layer["activation"] == "relu":
            values = [max(0, x) for x in values]
    return [max(lo, min(hi, x)) for x, lo, hi in zip(values, MODEL["action_low"], MODEL["action_high"])]


class PolicyExportTest(unittest.TestCase):
    def test_rejects_invalid_model(self):
        for key, value in [
            ("observation_std", [1, 0, 1]),
            ("observation_std", [1, 1e-60, 1]),
            ("observation_mean", [0, float("nan"), 0]),
            ("action_high", [-2, .5]),
            ("observation_names", ["duplicate", "duplicate", "command"]),
        ]:
            with self.subTest(key=key, value=value):
                model = copy.deepcopy(MODEL)
                model[key] = value
                with self.assertRaises(ValueError):
                    validate(model)
        model = copy.deepcopy(MODEL)
        model["layers"][0]["weights"][0].pop()
        with self.assertRaises(ValueError):
            validate(model)

    @unittest.skipUnless(shutil.which("c++"), "A C++ compiler is required")
    def test_cpp_matches_reference(self):
        observations = [[1, -2, 0], [3, -1, .5], [-8, 7, -5], [100, -200, 100]]
        rows = ",".join("{" + ",".join(f"{float(x)}f" for x in row) + "}" for row in observations)
        with tempfile.TemporaryDirectory(prefix="rcb-esp-check-") as directory:
            root = Path(directory)
            (root / "policy.h").write_text(generate(MODEL, "ball_policy", "synthetic-fixture"))
            (root / "check.cpp").write_text(
                '#include "policy.h"\n#include <cstdio>\n#include <limits>\n'
                'int main(){float xs[][3]={' + rows + '};float out[2];'
                'for(auto &x:xs){if(!ball_policy::evaluate(x,out))return 2;'
                'std::printf("%.9g %.9g\\n",out[0],out[1]);}'
                'float bad[]={0,std::numeric_limits<float>::quiet_NaN(),0};'
                'out[0]=out[1]=99;'
                'if(ball_policy::evaluate(bad,out)||out[0]!=0||out[1]!=0)return 3;}\n')
            subprocess.run(["c++", "-std=c++11", "-O2", "-Wall", "-Wextra", "-Werror",
                            str(root / "check.cpp"), "-o", str(root / "check")],
                           check=True, capture_output=True, text=True)
            result = subprocess.run([str(root / "check")], check=True, capture_output=True, text=True)
            actual = [[float(x) for x in line.split()] for line in result.stdout.splitlines()]
            self.assertEqual(len(actual), len(observations))
            error = max(abs(a - b) for row, observation in zip(actual, observations)
                        for a, b in zip(row, reference(observation)))
            self.assertLess(error, 1e-6)
            print(json.dumps({"synthetic_fixture_max_absolute_error": error, "esp_hardware_tested": False}))


if __name__ == "__main__":
    unittest.main()
