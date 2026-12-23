"""Inductive student-profile / public occupational-graph GCN research ranker."""

import torch
from torch import nn
from torch_geometric.nn import GCNConv


class GCNRanker(nn.Module):
    """Two graph convolutions over public occupation/concept edges.

    Profiles are encoded separately; no held-out student interactions enter
    graph message passing. Returns logits (not calibrated probabilities).
    """

    def __init__(self, node_dim, profile_dim, hidden_dim=64, latent_dim=32, dropout=0.1):
        super().__init__()
        self.conv1 = GCNConv(node_dim, hidden_dim)
        self.conv2 = GCNConv(hidden_dim, latent_dim)
        self.dropout = nn.Dropout(dropout)
        self.student = nn.Sequential(
            nn.Linear(profile_dim, hidden_dim), nn.ReLU(), nn.Linear(hidden_dim, latent_dim)
        )
        self.head = nn.Linear(latent_dim, 1)

    def career_embeddings(self, graph):
        x = self.dropout(torch.relu(self.conv1(graph.x, graph.edge_index)))
        return self.conv2(x, graph.edge_index)[graph.occupation_indices]

    def forward(self, profiles, occupation_indices, graph, career_embeddings=None):
        careers = self.career_embeddings(graph) if career_embeddings is None else career_embeddings
        pair = self.student(profiles) * careers[occupation_indices]
        return self.head(pair).squeeze(-1)
