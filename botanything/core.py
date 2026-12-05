"""Dependency-free environments, policies and training.

This module also serves as the source for standalone exports.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, asdict
import json
import random
from typing import Protocol

PRESETS = {
    "platformer": 4,
    "flappy": -3,
    "grid": 0,
    "target": 0,
    "collector": 0,
}


@dataclass(frozen=True)
class BotSpec:
    environment: str
    parameter: int
    seed: int = 0
    max_steps: int = 1000

    def __post_init__(self):
        if self.environment not in PRESETS:
            raise ValueError("Unknown environment: " + str(self.environment))
        if type(self.parameter) is not int or not -20 <= self.parameter <= 20:
            raise ValueError("parameter must be an integer between -20 and 20")
        if type(self.seed) is not int:
            raise ValueError("seed must be an integer")
        if type(self.max_steps) is not int or not 1 <= self.max_steps <= 100000:
            raise ValueError("max_steps must be between 1 and 100000")

    def save(self, path):
        from pathlib import Path
        Path(path).write_text(json.dumps(asdict(self), indent=2) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path):
        from pathlib import Path
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(**data)


def create(goal: str, seed: int = 0) -> BotSpec:
    """Map known goal phrases to reproducible presets, never execute text."""
    words = goal.casefold().replace("-", " ")
    aliases = {
        "platformer": ("geometry dash", "platformer", "jump"),
        "flappy": ("flappy", "bird"),
        "grid": ("grid", "maze", "navigate"),
        "target": ("target", "click", "pointer"),
        "collector": ("collector", "collect", "coins"),
    }
    for name, keys in aliases.items():
        if any(key in words for key in keys):
            return BotSpec(name, PRESETS[name], seed)
    raise ValueError("Unsupported goal. Choose platformer, flappy, grid, target or collector.")


@dataclass(frozen=True)
class Transition:
    observation: dict
    reward: float
    done: bool
    success: bool = False


class Environment(Protocol):
    def reset(self, seed: int) -> dict: ...
    def step(self, action: str) -> Transition: ...
    def render(self) -> str: ...


class Policy(Protocol):
    def act(self, observation: dict) -> str: ...


class Platformer:
    """Original discrete side-scroller; jump over eight obstacles."""
    def reset(self, seed):
        rng = random.Random(seed)
        self.obstacles = []
        x = 14
        for _ in range(8):
            self.obstacles.append(x)
            x += rng.randint(12, 19)
        self.finish = x + 5
        self.x = self.y = self.v = 0
        self.done = False
        return self.observe()

    def observe(self):
        return {"x": self.x, "y": self.y, "v": self.v,
                "distance": min((x - self.x for x in self.obstacles if x > self.x), default=999)}

    def step(self, action):
        if self.done:
            raise RuntimeError("Episode already ended")
        if action not in ("jump", "wait"):
            raise ValueError("Invalid platformer action")
        if action == "jump" and self.y == 0:
            self.v = 5
        self.y = max(0, self.y + self.v)
        self.v = self.v - 1 if self.y else 0
        self.x += 1
        crash = self.x in self.obstacles and self.y < 3
        success = self.x >= self.finish and not crash
        self.done = crash or success
        return Transition(self.observe(), -10 if crash else 1 + 50 * success, self.done, success)

    def render(self):
        return "x=%d y=%d | %s" % (self.x, self.y, "".join(
            "^" if self.x+i in self.obstacles else "_" for i in range(1, 25)))


class Flappy:
    """Discrete flight simulator with seeded moving gates."""
    def reset(self, seed):
        rng = random.Random(seed)
        self.gates = {x: rng.randint(7, 13) for x in range(12, 133, 12)}
        self.x, self.y, self.v = 0, 10, 0
        self.done = False
        return self.observe()

    def observe(self):
        gate = min((x for x in self.gates if x > self.x), default=144)
        return {"x": self.x, "y": self.y, "v": self.v,
                "distance": gate-self.x, "gap": self.gates.get(gate, 10)}

    def step(self, action):
        if self.done:
            raise RuntimeError("Episode already ended")
        if action not in ("flap", "wait"):
            raise ValueError("Invalid flight action")
        self.v = 2 if action == "flap" else max(-3, self.v - 1)
        self.y += self.v
        self.x += 1
        crash = not 0 <= self.y <= 20 or (
            self.x in self.gates and abs(self.y - self.gates[self.x]) > 4)
        success = self.x >= 144 and not crash
        self.done = crash or success
        return Transition(self.observe(), -10 if crash else 1 + 50 * success, self.done, success)

    def render(self):
        return f"tick={self.x} altitude={self.y} next-gap={self.observe()['gap']}"


MOVES = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
SIZE = 10


class Grid:
    """Grid navigation, target pursuit or multi-goal collection."""
    def __init__(self, mode):
        self.mode = mode

    def reset(self, seed):
        rng = random.Random(seed)
        self.pos = (0, 0)
        cells = [(x, y) for x in range(1, SIZE-1) for y in range(1, SIZE-1)]
        rng.shuffle(cells)
        # Sparse obstacles leave a connected perimeter; ensure every goal is reachable.
        self.walls = set(cells[:10]) if self.mode != "target" else set()
        reachable = {self.pos}
        queue = deque([self.pos])
        while queue:
            p = queue.popleft()
            for dx, dy in MOVES.values():
                n = (p[0]+dx, p[1]+dy)
                if self.valid(n) and n not in reachable:
                    reachable.add(n)
                    queue.append(n)
        if self.mode == "grid":
            self.goals = {(SIZE-1, SIZE-1)}
        else:
            choices = sorted(reachable - {self.pos})
            self.goals = set(rng.sample(choices, 4 if self.mode == "collector" else 1))
        self.done = False
        return self.observe()

    def valid(self, p):
        return 0 <= p[0] < SIZE and 0 <= p[1] < SIZE and p not in self.walls

    def observe(self):
        return {"pos": self.pos, "walls": sorted(self.walls),
                "goals": sorted(self.goals), "size": SIZE}

    def step(self, action):
        if self.done:
            raise RuntimeError("Episode already ended")
        if action not in MOVES:
            raise ValueError("Invalid grid action")
        dx, dy = MOVES[action]
        dest = self.pos[0]+dx, self.pos[1]+dy
        if self.valid(dest):
            self.pos = dest
        hit = self.pos in self.goals
        self.goals.discard(self.pos)
        self.done = not self.goals
        return Transition(self.observe(), 20 if hit else -0.1, self.done, self.done)

    def render(self):
        return "\n".join("".join(
            "@" if (x,y) == self.pos else "#" if (x,y) in self.walls
            else "*" if (x,y) in self.goals else "." for x in range(SIZE))
            for y in range(SIZE))


class Heuristic:
    def __init__(self, spec):
        self.spec = spec

    def act(self, o):
        if self.spec.environment == "platformer":
            return "jump" if o["y"] == 0 and o["distance"] <= self.spec.parameter else "wait"
        if self.spec.environment == "flappy":
            return "flap" if o["y"] + min(o["v"]-1, 0) <= o["gap"] + self.spec.parameter else "wait"
        pos, walls, goals = tuple(o["pos"]), set(map(tuple,o["walls"])), set(map(tuple,o["goals"]))
        queue = deque([(pos, None)])
        seen = {pos}
        while queue:
            p, first = queue.popleft()
            if p in goals and first is not None:
                return first
            for action, (dx, dy) in MOVES.items():
                n = p[0]+dx, p[1]+dy
                if (0 <= n[0] < o["size"] and 0 <= n[1] < o["size"]
                        and n not in walls and n not in seen):
                    seen.add(n)
                    queue.append((n, first or action))
        raise RuntimeError("No reachable goal")


def make_environment(name):
    if name == "platformer":
        return Platformer()
    if name == "flappy":
        return Flappy()
    if name in ("grid", "target", "collector"):
        return Grid(name)
    raise ValueError("Unknown environment: " + str(name))


def execute(environment: Environment, policy: Policy, seed: int, max_steps: int, on_step=None):
    if max_steps < 1:
        raise ValueError("max_steps must be positive")
    observation = environment.reset(seed)
    reward = 0.0
    for tick in range(1, max_steps + 1):
        action = policy.act(observation)
        result = environment.step(action)
        reward += result.reward
        observation = result.observation
        if on_step is not None:
            on_step(tick, action, environment, result)
        if result.done:
            return {"success": result.success, "steps": tick, "reward": round(reward, 4),
                    "truncated": False}
    return {"success": False, "steps": max_steps, "reward": round(reward, 4),
            "truncated": True}


def run(spec: BotSpec, on_step=None):
    return execute(make_environment(spec.environment), Heuristic(spec), spec.seed,
                   spec.max_steps, on_step)


def train(spec: BotSpec, episodes: int = 8):
    if not 1 <= episodes <= 100:
        raise ValueError("episodes must be between 1 and 100")
    values = range(1, 11) if spec.environment == "platformer" else (
        range(-4, 5) if spec.environment == "flappy" else [spec.parameter])
    scores = []
    for parameter in values:
        results = [run(BotSpec(spec.environment, parameter, spec.seed+i, spec.max_steps))
                   for i in range(episodes)]
        scores.append((sum(r["success"] for r in results),
                       sum(r["reward"] for r in results), -abs(parameter-spec.parameter), parameter))
    wins, reward, _, best = max(scores)
    return BotSpec(spec.environment, best, spec.seed, spec.max_steps), {
        "successes": wins, "episodes": episodes, "mean_reward": round(reward/episodes, 4),
        "parameter": best, "candidates": len(scores)}
