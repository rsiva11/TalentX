"""Artificial learning-exercise data; never import applicant or employee records."""
import numpy as np

FEATURE_NAMES = ("practice_sessions", "study_hours", "completed_exercises")

def synthetic_dataset(samples: int, seed: int):
    if not 200 <= samples <= 2000 or not 0 <= seed <= 2**32 - 1:
        raise ValueError("Invalid synthetic experiment settings")
    rng = np.random.default_rng(seed)
    sessions = rng.integers(0, 21, size=samples)
    study_hours = rng.uniform(0, 40, size=samples)
    exercises = rng.integers(0, 31, size=samples)
    features = np.column_stack((sessions, study_hours, exercises))
    # The label is an artificial rule with noise; NOT an employment outcome.
    signal = (sessions / 20 * .35 + study_hours / 40 * .30
              + exercises / 30 * .35 + rng.normal(0, .11, samples))
    labels = (signal >= .5).astype(int)
    return features, labels
