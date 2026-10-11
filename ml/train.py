"""Planned GCN/GMF/fusion experiment training.

Inputs: permissioned labels, locked train/validation splits and experiment config.
Outputs: checkpoints and reproducibility manifest with validation evidence.
Requires baselines, defined objectives, suitable hardware and training extras.
Never train or claim performance from catalogue-only or invented student labels.
"""
