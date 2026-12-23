"""Cold-student, feature-conditioned generalized matrix factorization."""

from torch import nn


class GMF(nn.Module):
    """Replace ID-only student factors with a learned profile projection.

    Known occupation factors are learned from explicit student-career judgments.
    Elementwise latent product and a linear head implement generalized MF.
    """

    def __init__(self, profile_dim, occupation_count, latent_dim=32):
        super().__init__()
        self.student = nn.Linear(profile_dim, latent_dim)
        self.career = nn.Embedding(occupation_count, latent_dim)
        self.head = nn.Linear(latent_dim, 1)

    def forward(self, profiles, occupation_indices):
        interaction = self.student(profiles) * self.career(occupation_indices)
        return self.head(interaction).squeeze(-1)
