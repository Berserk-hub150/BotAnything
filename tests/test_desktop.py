import unittest

from botanything.desktop import validate


class DesktopConfigTests(unittest.TestCase):
    def test_valid(self):
        config = {"region": [0, 0, 100, 100],
                  "rules": [{"template": "target.png", "action": "click"}]}
        self.assertEqual(validate(config), config)

    def test_invalid_action(self):
        with self.assertRaises(ValueError):
            validate({"region": [0, 0, 100, 100],
                      "rules": [{"template": "x.png", "action": "unknown"}]})

    def test_invalid_region(self):
        with self.assertRaises(ValueError):
            validate({"region": [-1, 0, 100, 100], "rules": []})
