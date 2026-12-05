# BotAnything

> Turn anything into a bot.

An experimental, local-first framework for building autonomous bots with interchangeable environments, policies and actions. The goal is to make bot development reusable across games and authorized automation tasks.

## Quick start (Python 3.10+)

```bash
git clone https://github.com/Berserk-hub150/BotAnything.git
cd BotAnything
python -m pip install -e .
botanything demo platformer
botanything create "Play Geometry Dash" --output bot.json
botanything train bot.json
botanything run bot.json
botanything export bot.json --output my_bot.py
python my_bot.py
```

The Geometry Dash preset runs an **included offline, simplified platformer simulation**, not the commercial game. This makes development and benchmarking reproducible without modifying game memory or submitting automated scores.

Other local demos: `flappy`, `grid`, `target`, `collector`. Use `botanything demo --help` for options.

## Design

```mermaid
flowchart LR
    A[Goal / bot spec] --> B[Policy]
    C[Environment] --> D[Observation]
    D --> B
    B --> E[Action]
    E --> C
    C --> F[Reward / outcome]
    F --> G[Trainer]
    G --> B
```

- **Create:** translate supported goal keywords into a validated JSON bot specification.
- **Run:** execute a bounded observe-act-evaluate loop.
- **Train:** search policy parameters across deterministic simulator seeds.
- **Export:** generate a standalone Python runner with its simulator and policy.
- **Extend:** implement the environment and policy interfaces for your own software.

This initial version uses deterministic heuristic policies and parameter search, not a universal LLM or reinforcement-learning model. Arbitrary natural-language goals, commercial-game adapters and universal desktop control are future work. Only automate software you own or have permission to test; do not use automation for competitive cheating, spam or evasion.

## Experimental desktop bot maker

Create visual rules from your own screenshots, map detected images to keypresses or clicks, and preview the bot in dry-run mode before enabling input. Install with `python -m pip install -e ".[desktop]"` and see [desktop setup](docs/desktop.md).

## Development

```bash
python -m unittest discover -s tests -v
```

See [architecture](docs/architecture.md) for extension points.

## License

[MIT](LICENSE)
