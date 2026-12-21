"""Repeatable tests for the timing model."""
from random import Random
import unittest

from src.rhythm import TypingRhythm


class RhythmTests(unittest.TestCase):
    """Compare contexts using identical random inputs."""

    def test_boundaries(self):
        """Sentence breaks and new lines pause longer than ordinary letters."""
        def sample(pair):
            """Replay one interval with the same starting tempo."""
            return TypingRhythm(Random(42)).interval(*pair)

        plain = sample('ab')
        self.assertGreater(sample(' b'), plain)
        self.assertGreater(sample(', '), plain)
        self.assertGreater(sample('. '), sample(', '))
        self.assertGreater(sample('\nb'), plain)
        for pair in ('.5', ',2', '!!', '  ', '.\n'):
            self.assertEqual(sample(pair), plain)

    def test_variation_and_bounds(self):
        """Keep varied timing within the configured responsiveness limits."""
        rhythm = TypingRhythm(Random(17))
        values = [rhythm.interval('a', 'b') for _ in range(1000)]
        self.assertGreater(len(set(values)), 100)
        self.assertTrue(all(65 <= delay <= 850 for delay in values))
        self.assertNotEqual(rhythm.pace, 1.0)
