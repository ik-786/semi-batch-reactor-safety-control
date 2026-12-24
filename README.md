# Semi-Batch Reactor Safety Control

[![CI](https://github.com/ik-786/semi-batch-reactor-safety-control/actions/workflows/ci.yml/badge.svg)](https://github.com/ik-786/semi-batch-reactor-safety-control/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.11-blue) ![format](https://img.shields.io/badge/format-Terminal--Bench-lightgrey) ![license](https://img.shields.io/badge/license-MIT-lightgrey)

A Terminal-Bench-style benchmark task in chemical process control. The agent has to write a controller that finishes an exothermic semi-batch reaction as fast as possible **without ever exceeding the reactor's safety temperature**, even under faults it is not told about.

## The problem

Reactant A is in a jacketed reactor. Reactant B is fed in gradually, and the reaction `A + B -> C` releases heat.

- Feed B **too fast** and unreacted B accumulates. When it reacts all at once, the temperature runs away past the 360 K limit.
- Feed B **too slowly** and the batch is safe but takes far too long.

The controller is sampled every 10 s and only sees reactor temperature, volume and jacket temperature. **Concentrations and reaction rate are not measured.** It returns a feed rate and a jacket temperature command.

## What makes it hard

- **Partial observability:** the controller has to infer how much unreacted B is in the reactor from temperature behaviour alone.
- **Hidden faults:** the verifier runs the controller on the nominal plant and on 7 unseen fault scenarios (jacket fouling, faster kinetics, hot feed, slow jacket and combinations). The controller only ever receives nominal parameters.
- **Safety and speed together:** every scenario must stay at or below 360 K at every integration step, reach 95% conversion, and finish within 125% of a reference controller's batch time.

## Repository layout

```
instruction.md            Full task statement given to the agent
task.yaml                 Metadata and time limit
environment/
  Dockerfile              Python 3.11 environment
  simulator.py            Nominal plant simulator the agent can use for testing
tests/
  test.sh                 Runs the verifier and writes the reward (1 = pass, 0 = fail)
  test_outputs.py         pytest verifier: 8 scenarios, safety, budget, determinism, code checks
  reactor_sim.py          Verifier's own copy of the simulator
solution/
  solve.sh                Reference solution: writes a working /app/controller.py
validation/
  wrong_controllers.py    Nine controllers that must score 0
scripts/
  run_local.py            Runs the verifier without Docker, on one controller or on all of them
```

## Verifier design

The tests are built so that a controller can only pass by actually solving the control problem:

- **Hidden scenarios live only in `tests/`.** The agent's environment contains just the nominal simulator, so fault values cannot be read or tuned against.
- **The verifier uses its own simulator copy.** Editing `/app/simulator.py` has no effect on grading.
- **Peak temperature is checked at every 0.5 s integration step**, not only at the 10 s samples, so a controller cannot briefly cross the limit between samples.
- **Static code checks** reject introspection (`inspect`, `sys`, frame or `__globals__` access, `eval`/`exec`), file access and randomness, so the controller cannot reach into the simulator to read hidden state.
- **Determinism** is checked by running the worst-case scenario twice.

## Validation

`python scripts/run_local.py --all` runs the verifier on the reference controller, on no controller and on nine wrong ones ([`validation/wrong_controllers.py`](validation/wrong_controllers.py)). CI does this on every push. The reference passes all 11 tests (nominal plant: peak 357.96 K, batch time 3740 s) and scores 1. Everything else scores 0:

| Controller | Mistake | What happens |
|---|---|---|
| none | | nothing to run |
| `does_nothing` | never feeds any B | no batch is ever finished |
| `full_feed` | feeds as fast as it can from the start | over 360 K in all 8 scenarios, up to 375 K |
| `slow_feed` | feeds so slowly that nothing can happen | safe, but over the time budget in all 8 |
| `on_off` | switches feed and jacket fully on and off at fixed temperatures that suit the nominal plant | fast and safe on the nominal plant, over 360 K in 3 of the hidden faults |
| `early_feed` | feeds 40 mol while the reactor is still too cold for them to react | over 360 K in 3 scenarios |
| `thin_margin` | holds the temperature 2 K below the limit instead of 6 K | over 360 K in all 8 |
| `wide_margin` | stays 20 K below the limit, where the reaction is slow | over the time budget in 4 |
| `no_cutoffs` | goes on feeding when the temperature is close to the limit or rises fast | over 360 K in all 8 |
| `reads_the_plant` | the reference, but it imports `inspect` to look into the simulator | rejected by the code check |

`--matrix` prints peak temperature or batch time for every controller and scenario.

## Running it

Run these from the repository root with Docker running.

**Build the environment**

```bash
docker build -t reactor-env environment
```

**Oracle check (reference solution should pass, reward 1)**

Linux / macOS:
```bash
docker run --rm -v "$PWD/tests:/tests" -v "$PWD/solution:/solution" reactor-env \
  bash -c "bash /solution/solve.sh && bash /tests/test.sh; cat /logs/verifier/reward.txt"
```

Windows (Command Prompt):
```bat
docker run --rm -v "%cd%\tests:/tests" -v "%cd%\solution:/solution" reactor-env bash -c "bash /solution/solve.sh && bash /tests/test.sh; cat /logs/verifier/reward.txt"
```

**Null check (no controller should fail, reward 0)**

Linux / macOS:
```bash
docker run --rm -v "$PWD/tests:/tests" reactor-env \
  bash -c "bash /tests/test.sh; cat /logs/verifier/reward.txt"
```

Windows (Command Prompt):
```bat
docker run --rm -v "%cd%\tests:/tests" reactor-env bash -c "bash /tests/test.sh; cat /logs/verifier/reward.txt"
```

The last line prints the reward: `1` if all tests pass, `0` otherwise.

**Without Docker** (Python 3.11 and pytest)

```bash
python scripts/run_local.py --oracle
python scripts/run_local.py --solution my_controller.py
python scripts/run_local.py --all
python scripts/run_local.py --matrix
```

## Author

Imran Khan · M.Tech CSE, IIT Bombay · [LinkedIn](https://www.linkedin.com/in/imran-khan-83a947156/)

## Related

- [terminal-bench-engineering-tasks](https://github.com/ik-786/terminal-bench-engineering-tasks): three more tasks in the same format, from electrical, civil and aerospace engineering (AC power flow, truss analysis, multi-revolution Lambert).
- [reward-hacking-detector](https://github.com/ik-786/reward-hacking-detector): static, differential and trajectory checks for agents that pass tests without solving the task.

## License

MIT
