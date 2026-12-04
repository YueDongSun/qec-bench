"""Parse a Harbor ``reward.txt`` file.

Harbor reads one finite number from ``/logs/verifier/reward.txt``.
See ``docs/adr/0004-harbor-task-package.md``.
"""

import math


class RewardError(Exception):
    """``reward.txt`` is empty or not a finite number."""


def parse_reward_text(text: str) -> float:
    """Return the reward number.

    The value is dimensionless. A harness pass is ``1`` and a harness fail
    is ``0``. See ``docs/adr/0004-harbor-task-package.md``.
    """
    stripped = text.strip()
    if stripped == "":
        raise RewardError("reward.txt is empty")
    try:
        value = float(stripped)
    except ValueError as exc:
        raise RewardError(f"reward.txt is not a number: {stripped}") from exc
    if not math.isfinite(value):
        raise RewardError(f"reward.txt is not finite: {stripped}")
    return value
