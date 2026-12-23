"""Keeps use inside Cloudflare's free daily allowance.

On Cloudflare's free plan, calls past the allowance fail. On a paid plan they are
billed. This stops before either, but it only knows about calls made with this copy
of the program: the Cloudflare dashboard has the true total.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

FREE_NEURONS_PER_DAY = 10_000


class OutOfAllowance(Exception):
    """The next call could go past today's free allowance."""


class Budget:
    def __init__(self, path, limit=FREE_NEURONS_PER_DAY):
        self.path = Path(path)
        self.limit = limit

    @staticmethod
    def _today():
        # The allowance starts again at midnight UTC
        return datetime.now(timezone.utc).date().isoformat()

    def _days(self):
        return json.loads(self.path.read_text()) if self.path.exists() else {}

    def used(self):
        return self._days().get(self._today(), 0.0)

    def check(self, most):
        """Raise unless a call costing `most` neurons would still fit today."""
        if self.used() + most > self.limit:
            raise OutOfAllowance(
                f"Stopped to stay free: {self.used():,.0f} of {self.limit:,} neurons used today, and the next call "
                f"could need {most:,.0f}. The allowance starts again at midnight UTC.")

    def add(self, neurons):
        days = self._days()
        days[self._today()] = days.get(self._today(), 0.0) + neurons
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(days, indent=1))
