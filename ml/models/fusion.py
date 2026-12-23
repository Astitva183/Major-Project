"""Validation-selected weighted fusion of separately fitted GCN and GMF logits."""

from torch import nn


class FusionRanker(nn.Module):
    def __init__(self, gcn, gmf, alpha):
        super().__init__()
        if not 0 <= alpha <= 1:
            raise ValueError("Fusion weight must be between zero and one")
        self.gcn, self.gmf, self.alpha = gcn, gmf, float(alpha)

    def forward(self, profiles, occupation_indices, graph, career_embeddings=None):
        gcn = self.gcn(profiles, occupation_indices, graph, career_embeddings)
        gmf = self.gmf(profiles, occupation_indices)
        return self.alpha * gcn + (1 - self.alpha) * gmf
