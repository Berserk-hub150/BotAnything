import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from botanything.core import BotSpec, create, run, train, PRESETS, make_environment
from botanything.cli import export


class CoreTests(unittest.TestCase):
    def test_goal(self):
        self.assertEqual(create("Play Geometry Dash").environment, "platformer")
        with self.assertRaises(ValueError):
            create("unknown app")

    def test_determinism(self):
        for name, param in PRESETS.items():
            spec = BotSpec(name, param, 9)
            self.assertEqual(run(spec), run(spec))

    def test_platformer(self):
        for seed in range(10):
            self.assertTrue(run(create("Geometry Dash", seed))["success"])

    def test_flappy(self):
        for seed in range(8):
            self.assertTrue(run(create("Flappy Bird", seed))["success"])

    def test_navigation(self):
        for name in ("grid", "target", "collector"):
            for seed in range(10):
                self.assertTrue(run(BotSpec(name, 0, seed))["success"])

    def test_training(self):
        spec, report = train(BotSpec("platformer", 1), 5)
        self.assertEqual(report["successes"], 5)
        self.assertTrue(run(spec)["success"])

    def test_limits(self):
        self.assertTrue(run(BotSpec("platformer", 4, max_steps=1))["truncated"])
        with self.assertRaises(ValueError):
            BotSpec("grid", 0, max_steps=0)
        with self.assertRaises(ValueError):
            make_environment("unknown")

    def test_export(self):
        with tempfile.TemporaryDirectory() as directory:
            spec = create("collector")
            path = Path(directory) / "bot.json"
            spec.save(path)
            self.assertEqual(BotSpec.load(path), spec)
            script = Path(directory) / "standalone.py"
            export(spec, script)
            result = subprocess.check_output([sys.executable, "-I", str(script)], text=True, cwd=directory)
            self.assertEqual(json.loads(result), run(spec))


if __name__ == "__main__":
    unittest.main()
