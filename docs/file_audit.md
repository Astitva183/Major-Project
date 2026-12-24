# Repository retention decisions

Apply the first matching row to every path in the [tracked inventory](repository_tree.txt). Categories describe the principal reason for retention. A baseline may also be an active product feature.

| Paths | Category | Reason |
|---|---|---|
| `backend/tests/**`, `frontend/tests/**`, `evaluation/verify*.py`, `evaluation/audit*.py`, `evaluation/trace_lineage.py` | Supporting | Regression, independent arithmetic, browser journeys and provenance |
| `backend/app/services/ranking/baseline.py`, `ml/models/**`, `ml/scibs/models.py`, `ml/scibs_dev/network.py`, `ml/cold_start/**` | Baseline | Lexical, conventional, standalone, historical score blend and transfer comparisons |
| `ml/joint/*report.py`, `ml/joint/trace.py`, `ml/scibs/report.py`, `ml/scibs_dev/charts.py` | Supporting | Aggregate tables, numerical derivations and figures |
| `ml/joint/**` | Essential | Primary sampled model, one-hop comparison, frozen manifests, study and control definitions |
| `ml/scibs/{mapping,data,exploratory,scoring}.py`, `ml/scibs_dev/{data,demo,local}.py`, `ml/scibs_dev/freeze.json`, `ml/export_graph.py`, `ml/prepare_dataset.py` | Essential | Import, panel, input encoding, frozen serving or shared utilities |
| `ml/scibs_dev/experiment.py`, `ml/scibs/__main__.py`, `ml/{train,infer,experiment,features}.py` | Historical | Retain earlier protocols and CLI entry points. The separate binary study does not fit SCIBS ordinal states |
| `backend/**`, `frontend/**`, `scripts/{start,import_onet,embed_catalogue}.py`, `pyproject.toml`, `requirements-dev.lock`, `.gitignore`, `.env.example`, `data/resources/reviewed.json` | Essential | Existing student workflows, configuration, public catalogue, local startup and build inputs |
| `docs/final_audit.md`, `docs/product_definition_draft.md`, `docs/scibs_dev/**`, `docs/methodology/*` excluding the joint subtree, `evaluation/scibs_results.md`, `scripts/audit_methodology.py` | Historical | Earlier decisions, demonstrations and measurements. Use the [current audit](methodology_audit.md) for system boundaries |
| All remaining paths including guides, records, blank templates, tests' fictional inputs, scripts, resource setup, notices, package markers and placeholders | Supporting | Reproduction, attribution, optional integrations and independent validation |
| No paths | Redundant or removable | No demonstrated safe deletion |

**Reference checks.** Examined tracked names, Python definitions and textual consumers, decorators, launch commands, frontend imports, exported symbols, strict TypeScript checks, API routes, test references, published protocols and local Markdown links. These checks are evidence of use, not a proof that every possible path is reachable. CLI modules, framework callbacks, Vite entry points and protocol-locked scripts need no direct application caller. The skill normalization endpoint has no current browser caller but remains a tested API over shared normalization logic. Health checks also serve the launcher.

**Why keep parallel implementations?** The independent NumPy paths deliberately avoid production forward methods. Collapsing them would remove the independent check. Archived studies differ in training budget, label semantics, information boundaries or model family. The research simulator and main API have different responsibilities. No old training command should be run to demonstrate frozen predictions. Keep optional graph, embedding, provider, retrieval and parsing dependencies separate. Run from the checkout because package discovery covers the backend only. The training extra now declares the XML library imported by the mapping module.
