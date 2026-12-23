# Experiment configurations

The offline training CLI defines default and bounded hyperparameters. Each
local run records its actual configuration, source hashes, validation and
split metadata in its ignored artifact manifest. See docs/learned_models.md.
Track reviewed non-secret settings only; no private datasets or weights.
