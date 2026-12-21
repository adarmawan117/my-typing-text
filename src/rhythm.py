"""Context-sensitive timing for copy typing, in milliseconds."""
from random import Random


class TypingRhythm:
    """Keep nearby keystrokes at a similar pace without retaining text."""

    def __init__(self, rng=None):
        """Allow seeded samples in tests."""
        self.rng = rng if rng is not None else Random()
        self.pace = 1.0

    def interval(self, current, following):
        """Return the bounded delay before the next character."""
        self.pace = 0.85 * self.pace + 0.15 * self.rng.uniform(0.5, 1.5)
        base = 185 * self.pace * self.rng.lognormvariate(0, 0.27)
        pause = self._pause(current, following)
        return max(65, min(850, round(base + pause)))

    def _pause(self, current, following):
        """Pause at boundaries, not inside decimals or punctuation runs."""
        if current == '\n':
            return self.rng.randint(240, 470)
        if current in '.!?…' and following in ' \t':
            return self.rng.randint(200, 400)
        if current in ',;:' and following in ' \t':
            return self.rng.randint(80, 190)
        if current in ' \t' and not following.isspace():
            if self.rng.random() < 0.08:
                return self.rng.randint(180, 370)
            return self.rng.randint(20, 80)
        return 0
