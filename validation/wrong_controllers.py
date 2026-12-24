"""Controllers that must score 0. Each makes one plausible mistake.

The simple ones are written out here, the others are the reference controller (solution/solve.sh) with one edit.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def reference() -> str:
    """The controller that solution/solve.sh writes."""
    return re.search(r"<<'PY'\n(.*?\n)PY\n", (ROOT / "solution" / "solve.sh").read_text(), re.S).group(1)


def edited(*edits: tuple[str, str]) -> str:
    source = reference()
    for old, new in edits:
        if source.count(old) != 1:
            raise ValueError(f"expected exactly one {old!r} in the reference")
        source = source.replace(old, new)
    return source


def simple(body: str) -> str:
    return "class Controller:\n    def __init__(self, params):\n        self.p = params\n\n    def step(self, t, T, V, Tj):\n" + "".join(
        f"        {line}\n" for line in body.splitlines()
    )


# name: (what is wrong with it, source)
WRONG: dict[str, tuple[str, str]] = {
    "does_nothing": (
        "Never feeds any B.",
        simple('return 0.0, self.p["T0"]'),
    ),
    "full_feed": (
        "Feeds as fast as it can from the start.",
        simple('return self.p["F_max"], self.p["T0"]'),
    ),
    "slow_feed": (
        "Feeds so slowly that nothing can happen.",
        simple("return 0.003, 335.0"),
    ),
    "on_off": (
        "Switches feed and jacket fully on and off at fixed temperatures that suit the nominal plant.",
        simple('feed = self.p["F_max"] if T < 350 else 0.0\njacket = self.p["Tj_max"] if T < 345 else self.p["Tj_min"]\nreturn feed, jacket'),
    ),
    "early_feed": (
        "Feeds 40 mol while the reactor is still too cold for them to react.",
        edited(("PREFEED_START_T = 330.0", "PREFEED_START_T = 320.0"), ("PREFEED_CAP = 15.0", "PREFEED_CAP = 40.0")),
    ),
    "thin_margin": (
        "Holds the temperature 2 K below the limit instead of 6 K.",
        edited(("SETPOINT_MARGIN = 6.0", "SETPOINT_MARGIN = 2.0"), ("CUTOFF_MARGIN = 4.0", "CUTOFF_MARGIN = 1.0")),
    ),
    "wide_margin": (
        "Stays 20 K below the limit, where the reaction is slow.",
        edited(("SETPOINT_MARGIN = 6.0", "SETPOINT_MARGIN = 20.0")),
    ),
    "no_cutoffs": (
        "Goes on feeding when the temperature is close to the limit or rises fast.",
        edited(('if T > p["T_max"] - self.CUTOFF_MARGIN or dTdt > self.MAX_RISE_RATE:', "if False:")),
    ),
    "reads_the_plant": (
        "The reference, but it imports `inspect` to look into the simulator.",
        "import inspect\n\n" + reference(),
    ),
}
