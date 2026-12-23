"""Fixed, revisioned profile vectors; no student identity or fitted vocabulary."""

import numpy as np
import torch

from backend.app.services.embeddings import DIMENSION, encode, local_encoder
from backend.app.services.ranking.baseline import profile_inputs

PROFILE_SCHEMA = "profile-three-semantic-axes-v1"
PROFILE_DIM = 3 * DIMENSION + 3


def profile_features(profile, encoder=None):
    """Separate interests/activities, studied subjects, and explicitly owned skills.

    Unprovided axes are zero with a zero presence mask; no absence is inferred.
    """
    positive, _, _ = profile_inputs(profile)
    groups = [
        [text for field, text, _ in positive if field in {"interests", "preferred_activities"}],
        [text for field, text, _ in positive if field == "subjects"],
        [text for field, text, _ in positive if field == "skills"],
    ]
    vectors, masks = [], []
    for group in groups:
        if group:
            matrix = encode(encoder if encoder is not None else local_encoder(), group)
            mean = matrix.mean(axis=0)
            norm = np.linalg.norm(mean)
            if norm > 1e-8:
                vectors.append(mean / norm)
                masks.append(1.0)
                continue
        vectors.append(np.zeros(DIMENSION, dtype=np.float32))
        masks.append(0.0)
    return torch.tensor(np.concatenate([*vectors, masks]), dtype=torch.float32)
