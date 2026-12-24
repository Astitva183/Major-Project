# Submission source and release history

**Review pending.** The current local package is `artifacts/Career-Compass-submission-REV.zip` with an adjacent SHA-256 checksum. REV is the short source commit. Use the [restoration guide](skill_model/restore.md) with the existing CC-SK4 offline assets. Begin with the [study guide](README.md) and [cleanup report](file_audit.md).

## Historical packages

The following notes are scoped to their original revisions. The academic tag and existing packages remain separate. The original SK4 source archive was `Career-Compass-sk4.zip`.

**Previous SK3 release.** Follow the restoration instructions in the original Career-Compass-sk3.zip and the local-only Career-Compass-CC-SK3-offline-assets.zip. Verify both adjacent SHA-256 files. [Evidence-aware ranking](skill_model/sk3/README.md) replaces the default without changing academic-v1.0.0. For rollback use 5a7b955 and its SK1 assets separately.

**Historical CC-SK2 supplement.** The source ZIP includes [reported research results](skill_model/sk2/README.md) and excludes private models and splits. Pair it with the unchanged CC-SK1 asset bundle. The earlier Career-Compass-objectives.zip and original academic release remain intact.

**Previous source and separate runtime assets.** The archived two-package guide documents Career-Compass-sk2-study.zip and the local-only Career-Compass-CC-SK1-offline-assets.zip. This update does not replace academic-v1.0.0.

## Earlier CC-SK1 package

Earlier source package · `artifacts/Career-Compass-skills-joint.zip` and `Career-Compass-skills-joint.zip.sha256`. Run `shasum -a 256 -c Career-Compass-skills-joint.zip.sha256` from artifacts. The ZIP comment records the source commit. [Operating requirements](skill_model/README.md#reproduction-and-operation). No private weights, student data or generated indexes are bundled.

## Previous packages

The previous local source package is `artifacts/Career-Compass-profile-guidance.zip` with companion `Career-Compass-profile-guidance.zip.sha256`. It includes [profile-first guidance](profile_guidance.md), the [frontend review and captures](frontend_audit.md), [system audit](system_audit.md) and the [consolidated weighted model implementation](methodology_audit.md), original studies and fictional trace. Verify from `artifacts` with `shasum -a 256 -c Career-Compass-profile-guidance.zip.sha256`. Earlier archives remain separate.

The final ZIP includes the [cold-start study](cold_start/README.md), [numerical audit](verification.md#targeted-corrective-audit) and Unicode correction in addition to the [audited application](final_audit.md) with corrections to résumé review, label matching and the displayed GMF input dimension, plus the [locked plan](methodology/joint/supplement-plan.md) at `c7331b4`, [aggregate research results](methodology/joint/supplement.md) at `b57a256`, their analysis source and updated academic documents. The original tag `academic-v1.0.0` still identifies `c5bdf5a`. Its separate ZIP has SHA-256 `8ff472ef79d3246503225a3f4f3304e830a0e07aab9dca90f5b914f4cdbbd19c`.

Read the [dissertation](dissertation.md#objective-matched-controls-for-combined-loss), [methodology summary](methodology_audit.md) and [viva questions](viva.md#defending-the-supplementary-comparison) alongside the supplementary tables. The original 44-person test and the 43-person development validation answer different questions. The supplement uses the latter only.

**Scope.** Supervised local review of [joint GCN–GMF](methodology_audit.md). Start with the [single walkthrough](methodology/joint/supervisor.md), [technical chapters](dissertation.md), [figure index](figures/README.md) and [viva questions](viva.md). The [verification record](verification.md) separates this offline release from earlier live provider checks. External services are unnecessary for the methodology demonstration.

## Earlier audit decisions before consolidation

| Area | Release boundary |
|---|---|
| Data and models | The public importer and graph index feed frozen inference. SCIBS provenance, provisional mappings and preprocessing are documented from code and archived aggregates. No participant files, new fits, revised splits or new outcome estimates |
| Serving | Optional model imports are lazy. Verify the owner-only joint bundle digest on each call and match catalogue generation. Cache fixed model states only. At the earlier release, retain semantic exploration, the historical simulator, baselines and consent controls |
| Dependencies and cleanup | Retained optional training, graph, extraction, retrieval and provider dependencies used by preserved workflows. Removed the unused docstring-only ranking router and duplicate scoring logic. Replaced the redundant application presentation in the viva guide with one methodology walkthrough |
| Claims | Historical figures remain labeled. The joint study uses 43 reused validation students. The original test used 44 other students. No joint test estimate exists |
| Remaining work | Fresh approved cohort, independent mapping and instrument review, independently frozen comparators and confirmation of the proposed threshold. See the [future study](methodology/joint/independent.md) and separate [production gates](deployment.md) |

## Reproduce the source package

Use the profile guidance commit for the combined submission. The ZIP comment records its Git revision. From a checkout of that commit, write a new archive outside the working tree.

```sh
git archive --format=zip --prefix=Career-Compass/ -o ../Career-Compass-profile-guidance.zip HEAD
unzip -tq ../Career-Compass-profile-guidance.zip
shasum -a 256 ../Career-Compass-profile-guidance.zip
```

Inspect the tracked [repository map and inventory commands](README.md#repository-map) before sharing. Keep the ZIP local. Exclude real environment files, credentials, uploads, study records, weights, databases, raw datasets, generated indexes and dependency caches. Blank configuration examples, annotation templates, public resource metadata, synthetic tests, aggregate reports and fictional traces are intentional. [Installation](../README.md#installation) covers public prerequisites. Reproducing live predictions requires the separately authorized private checkpoint. Without it present the archived trace explicitly as recorded evidence. No private artifact is distributed with the archive.
