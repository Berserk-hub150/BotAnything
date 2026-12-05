"""Optional screenshot-based automation for authorized desktop applications.

Run with python -m botanything.desktop. Default is dry-run.
"""
import argparse
import json
from pathlib import Path
import time

KEYS = {"space", "up", "down", "left", "right", "w", "a", "s", "d"}


def validate(config):
    region = config["region"]
    if (not isinstance(region, list) or len(region) != 4 or
            any(type(n) is not int for n in region) or
            min(region[:2]) < 0 or min(region[2:]) < 1):
        raise ValueError("region must be [left, top, width, height]")
    rules = config["rules"]
    if not isinstance(rules, list) or not 1 <= len(rules) <= 32:
        raise ValueError("Provide 1 to 32 rules")
    for rule in rules:
        if rule["action"] != "click" and rule["action"] not in KEYS:
            raise ValueError("Action must be click or a supported key")
        if not isinstance(rule["template"], str) or not rule["template"]:
            raise ValueError("Each rule needs a template image path")
        if not 0.6 <= rule.get("threshold", 0.9) <= 1:
            raise ValueError("threshold must be between 0.6 and 1")
        if not 0.1 <= rule.get("cooldown", 0.5) <= 60:
            raise ValueError("cooldown must be between 0.1 and 60 seconds")
    return config


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--steps", type=int, default=100)
    parser.add_argument("--interval", type=float, default=0.1)
    parser.add_argument("--execute", action="store_true", help="Enable real input (dry-run by default)")
    args = parser.parse_args(argv)
    if not 1 <= args.steps <= 3000 or not 0.05 <= args.interval <= 60:
        parser.error("steps must be 1..3000; interval must be 0.05..60 seconds")
    try:
        config = validate(json.loads(args.config.read_text(encoding="utf-8")))
        import cv2
        import numpy as np
        import pyautogui as gui
        gui.FAILSAFE = True
        x, y, w, h = config["region"]
        sw, sh = gui.size()
        if x+w > sw or y+h > sh:
            raise ValueError("Region must fit inside the primary screen")
        templates = []
        for rule in config["rules"]:
            template = cv2.imread(str(args.config.parent / rule["template"]), cv2.IMREAD_GRAYSCALE)
            if template is None:
                raise ValueError("Could not read " + rule["template"])
            th, tw = template.shape
            if th > h or tw > w or template.std() < 1:
                raise ValueError("Template must fit the region and have nonuniform pixels")
            templates.append(template)
        last = [-float("inf")] * len(templates)
        print("LIVE INPUT" if args.execute else "DRY RUN (no clicks or keypresses)", flush=True)
        if args.execute:
            if input("Type RUN to enable input on your authorized application: ") != "RUN":
                return
            print("Starting in 3 seconds. Move mouse to a screen corner to stop.", flush=True)
            time.sleep(3)
        for step in range(args.steps):
            gui.failSafeCheck()
            screenshot = gui.screenshot(region=(x, y, w, h))
            frame = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2GRAY)
            now = time.monotonic()
            for i, (rule, template) in enumerate(zip(config["rules"], templates)):
                if now-last[i] < rule.get("cooldown", 0.5):
                    continue
                heatmap = cv2.matchTemplate(frame, template, cv2.TM_CCOEFF_NORMED)
                _, score, _, (mx, my) = cv2.minMaxLoc(heatmap)
                if score < rule.get("threshold", 0.9):
                    continue
                th, tw = template.shape
                px, py = x+mx+tw//2, y+my+th//2
                action = rule["action"]
                print(json.dumps({"step": step, "action": action, "confidence": round(score, 3),
                                  "position": [px, py], "executed": args.execute}), flush=True)
                if args.execute:
                    if action == "click":
                        gui.click(px, py)
                    else:
                        gui.press(action)
                last[i] = now
                break
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("Stopped.")
    except ImportError:
        parser.exit(2, "Install optional dependencies: python -m pip install -e .[desktop]\n")
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(2, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
