"""Command-line interface."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import time

from . import core


def export(spec, output):
    source = Path(core.__file__).read_text(encoding="utf-8")
    trailer = "\n\nif __name__ == '__main__':\n    print(json.dumps(run(BotSpec(**" + repr(asdict(spec)) + ")), indent=2))\n"
    Path(output).write_text(source + trailer, encoding="utf-8")


def display(tick, action, environment, result):
    print(f"\nStep {tick} | {action} | reward {result.reward}")
    print(environment.render())
    time.sleep(0.035)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="botanything")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("create", help="Generate a bot from supported goal keywords")
    p.add_argument("goal")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--output", default="bot.json")
    p = sub.add_parser("train", help="Tune policy parameters on seeded simulations")
    p.add_argument("spec")
    p.add_argument("--episodes", type=int, default=8)
    p.add_argument("--output", help="Write trained spec here instead of overwriting input")
    p = sub.add_parser("run", help="Execute a saved bot")
    p.add_argument("spec")
    p.add_argument("--render", action="store_true")
    p = sub.add_parser("demo", help="Run an included offline simulator")
    p.add_argument("environment", choices=list(core.PRESETS))
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--render", action="store_true")
    p = sub.add_parser("export", help="Export a self-contained Python bot")
    p.add_argument("spec")
    p.add_argument("--output", default="my_bot.py")
    args = parser.parse_args(argv)
    try:
        if args.command == "create":
            spec = core.create(args.goal, args.seed)
            spec.save(args.output)
            result = asdict(spec)
        elif args.command == "train":
            spec, result = core.train(core.BotSpec.load(args.spec), args.episodes)
            spec.save(args.output or args.spec)
        elif args.command in ("run", "demo"):
            spec = (core.BotSpec.load(args.spec) if args.command == "run" else
                    core.BotSpec(args.environment, core.PRESETS[args.environment], args.seed))
            result = core.run(spec, display if args.render else None)
        else:
            export(core.BotSpec.load(args.spec), args.output)
            result = {"exported": args.output}
    except (ValueError, TypeError, OSError, RuntimeError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    print(json.dumps(result, indent=2))
