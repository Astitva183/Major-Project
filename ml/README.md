# CC-SK4 entry points

From the repository root with [restored assets](../docs/skill_model/restore.md), run `python -m evaluation.primary_trace` to follow one frozen prediction and `python -m evaluation.parity` to check every archived score vector.

[skills.py](../backend/app/services/ranking/skills.py) checks the mapping and checkpoint, loads the [evidence model](sk3/model.py) on the [shared backbone](skills/model.py), then applies [context](../backend/app/services/context_rank.py). The [graph loader](../backend/app/services/context_graph.py) checks the overlay. The earlier package names identify the stage that supplied each component. They are independent of UI choices.

## Training lineage

These are research steps in dependency order. Use a separate research checkout with the original inputs, permissions and locks. Running writers over demonstration assets could invalidate them. Run modules from the root with `python -m`.

1. Import O*NET with [import_onet](../scripts/import_onet.py) and inspect the [base graph](../scripts/build_graph.py). [skills.data](skills/data.py) screens the panel and masks links. [skills.study](skills/study.py) calls [Word2Vec and TransE utilities](representations.py), trains the shared joint model and fits controls. See the [split protocol](../docs/skill_model/protocol.md).
2. [sk2.source](sk2/source.py), [sk2.split](sk2/split.py) and [sk2.pretrain](sk2/pretrain.py) supply the retained graph, deterministic split and encoding helpers. The development loader verifies mask.npy and development.json against the audit. No SK2 network runs in production.
3. Run `ml.sk3.data`, then `ml.sk3.fit` for the [evidence head](../docs/skill_model/sk3/protocol.md). The backbone stays frozen. The [recorded results](../docs/skill_model/sk3/results.json) include historical controls. Use the archival revision for the complete SK2 comparison.
4. [sk4.build](sk4/build.py) constructs or checks the overlay. Study order is `ml.sk4.diagnose`, `ml.sk4.study`, `ml.sk4.report`, then `ml.sk4.verify` with prepared evidence. See the [context protocol](../docs/skill_model/sk4/protocol.md). The selected coefficient and graph are locked. No request updates weights.

For equations and a numerical example see the [methodology](../docs/primary_methodology.md). The demo ZIP omits training inputs.
