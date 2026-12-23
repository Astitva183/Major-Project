"""Scoring for raw, uniformly anchored demonstration prompts only."""

import torch

# English, foreign language, athletics, science, spatial, math -> model column.
ORDER = (2, 4, 5, 3, 1, 0)


def score_answers(answers):
    """Key the two reversed positions per domain once. Archived items are already keyed."""
    items = torch.tensor(answers, dtype=torch.float32).reshape(1, 6, 10)
    items[:, :, [3, 6]] = 8 - items[:, :, [3, 6]]
    six = torch.empty(1, 6)
    six[:, ORDER] = items.mean(2)
    return six, items.flatten(1)
