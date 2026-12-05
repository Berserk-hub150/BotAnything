# Architecture

BotAnything separates environment state, observations, actions and policy decisions. The core is dependency-free.

## Implement a new environment

Implement reset(seed), step(action) and render(). Reset returns a dictionary; step returns a Transition with the next observation, reward, termination and success. Implement a policy exposing act(observation). Call execute(environment, policy, seed, max_steps) to use the common bounded runner.

The built-in CLI currently supports five presets. New external environments can use the Python API; automatic discovery and registration are not implemented yet.

## Training

The trainer evaluates candidate parameters against the same seeded episodes. Selection prioritizes success count, cumulative reward and proximity to the starting parameter. This is parameter search, not neural-network training. Evaluate separately on held-out seeds before claiming generalization.

## Export

The CLI copies the dependency-free core and embeds the saved bot specification into an executable Python file. No network or AI API is required.

## Roadmap

- Computer vision observation adapters and explicit region selection.
- Authorized local application and browser testing adapters.
- Action allowlists, rate limits and emergency stop for live adapters.
- Optional local language-model planning with structured action validation.
- Reinforcement learning, benchmark datasets, and visual workflow editor.

Real-time games need low-latency policies; a language model should not be called on every frame.
