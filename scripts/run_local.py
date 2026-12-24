"""Runs the verifier on this machine, without Docker. Needs Python 3.11 and pytest.

    python scripts/run_local.py --oracle            # reference controller, expect reward 1
    python scripts/run_local.py --null              # no controller, expect reward 0
    python scripts/run_local.py --solution FILE     # any controller
    python scripts/run_local.py --all               # reference, no controller and every wrong controller
    python scripts/run_local.py --matrix            # which scenario catches which wrong controller
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "tests")]
from wrong_controllers import WRONG, reference  # noqa: E402


def reward(source: str | None) -> int:
    """What the verifier says about a controller, or about a missing one."""
    with tempfile.TemporaryDirectory(prefix="reactor_") as app:
        if source is not None:
            Path(app, "controller.py").write_text(source)
        run = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(ROOT / "tests" / "test_outputs.py")],
            env={**os.environ, "APP_DIR": app}, capture_output=True, text=True,
        )
    lines = [line for line in run.stdout.splitlines() if line.strip()]
    print("   ", lines[-1] if lines else run.stderr[-300:])
    return int(run.returncode == 0)


def matrix() -> int:
    from reactor_sim import NOMINAL, simulate
    from test_outputs import SCENARIOS

    print("| controller | " + " | ".join(SCENARIOS) + " |")
    print("|---|" + "---|" * len(SCENARIOS))
    for name, source in [("reference", reference())] + [(n, s) for n, (_, s) in WRONG.items()]:
        module = types.ModuleType(name)
        exec(source, module.__dict__)
        cells = []
        for overrides, budget in SCENARIOS.values():
            r = simulate(module.Controller, overrides)
            if r["peak_T"] > NOMINAL["T_max"]:
                cells.append(f"{r['peak_T']:.1f} K")
            elif r["time"] is None:
                cells.append("unfinished")
            else:
                cells.append(f"{r['time']:.0f} s" + (" (too slow)" if r["time"] > budget else ""))
        print(f"| `{name}` | " + " | ".join(cells) + " |")
    return 0


def main() -> int:
    p = argparse.ArgumentParser()
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--oracle", action="store_true")
    g.add_argument("--null", action="store_true")
    g.add_argument("--solution", type=Path)
    g.add_argument("--all", action="store_true")
    g.add_argument("--matrix", action="store_true")
    a = p.parse_args()
    if a.matrix:
        return matrix()
    if a.solution:
        print(f"reward: {reward(a.solution.read_text())}")
        return 0
    cases = []
    if a.oracle or a.all:
        cases.append(("reference", reference(), 1))
    if a.null or a.all:
        cases.append(("no controller", None, 0))
    if a.all:
        cases += [(name, source, 0) for name, (_, source) in WRONG.items()]
    bad = 0
    for name, source, want in cases:
        got = reward(source)
        print(f"{name}: reward {got}, expected {want}{'' if got == want else '   <-- WRONG'}")
        bad += got != want
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
