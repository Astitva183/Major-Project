# Academic release 1.0.0 · source submission

**Scope.** Supervised local review of [joint GCN–GMF](methodology/joint/README.md). Start with the [single walkthrough](methodology/joint/supervisor.md), [technical chapters](dissertation.md), [figure index](figures/README.md) and [viva questions](viva.md). The [verification record](verification.md) separates this offline release from earlier live provider checks. External services are unnecessary for the methodology demonstration.

## Final audit decisions

| Area | Release boundary |
|---|---|
| Data and models | The public importer and graph index feed frozen inference. SCIBS provenance, provisional mappings and preprocessing are documented from code and archived aggregates. No participant files, new fits, revised splits or new outcome estimates |
| Serving | Optional model imports are lazy. Verify the owner-only joint bundle digest on each call and match catalogue generation. Cache fixed model states only. Keep default semantic exploration, the historical simulator, baselines and consent controls |
| Dependencies and cleanup | Retained optional training, graph, extraction, retrieval and provider dependencies used by preserved workflows. Removed the unused docstring-only ranking router and duplicate scoring logic. Replaced the redundant application presentation in the viva guide with one methodology walkthrough |
| Claims | Historical figures remain labeled. The joint study uses 43 reused validation students. The original test used 44 other students. No joint test estimate exists |
| Remaining work | Fresh approved cohort, independent mapping and instrument review, same-loss controls and prespecified threshold. See the [future study](methodology/joint/independent.md) and separate [production gates](deployment.md) |

## Reproduce the source package

Use the reviewed Git revision on the tagged machine. Never compress the workspace. From the root run

```sh
git archive --format=zip --prefix=Career-Compass/ -o artifacts/Career-Compass-academic-v1.0.0.zip academic-v1.0.0
unzip -tq artifacts/Career-Compass-academic-v1.0.0.zip
shasum -a 256 artifacts/Career-Compass-academic-v1.0.0.zip
```

Inspect the tracked [inventory](repository_tree.txt) before sharing. Keep the ZIP local. Exclude real environment files, credentials, uploads, study records, weights, databases, raw datasets, generated indexes and dependency caches. Blank configuration examples, annotation templates, public resource metadata, synthetic tests, aggregate reports and fictional traces are intentional. [Installation](../README.md#installation) covers public prerequisites. Reproducing live predictions requires the separately authorized private checkpoint. Without it present the archived trace explicitly as recorded evidence. No private artifact is distributed with the archive.
