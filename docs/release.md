# Academic release candidate 1.0.0

Historical candidate at `871c207`. This record predates unified rankings. See [current verification](verification.md) for the later successful GMF evidence check. Earlier failures below refer to the candidate.

**Scope.** Supervised local demonstration and source submission. The hosted explanation check remains open. No production deployment, new independent evaluation, new model selection or access to the original test partition occurred.

## Audit findings and actions

| Area | Finding and decision |
|---|---|
| Dependencies | The previous training range admitted a Torch build incompatible with the recorded PyG version. Pin the training pair to 2.10.0 and 2.8.1. Isolate the original public embedding build as described in the README. |
| Launch | Independent manual processes were easy to leave running. The new launcher checks ports and the optional bundle, isolates frontend environment variables, disables provider credentials by default and stops its children on exit or startup failure. |
| External generation | Reject untrusted browser origins explicitly, suppress transport logs, retain single-attempt behavior and allow 45 seconds for the provider within the longer browser deadline. Keep external requests optional. Origin checks alone cannot authorize a non-browser client. |
| Data handling | Reviewed résumé size and signature checks, worker isolation and timeouts, profile editing, account consent, owner-scoped persistence, deletion and research separation. Use disposable accounts for review. No account database or résumé belongs in the submission. |
| Unused code | Removed the empty future prompt package and unused speculative recommendation schema. Live contracts are in preview, graph preview, explanations, gaps and learning schemas. No active endpoint used the removed types. |
| Documentation | Replaced stale setup and project inventory, separated historical implementation notes, corrected graph and research status, and provided a reproducible diagram and schema index. |
| Open limits | No OCR, independently adjudicated skill benchmark, validated career suitability, external research cohort or production security sign-off. Check [deployment gates](deployment.md) before any public rollout. |

This is a repository review with automated tests, dependency checks and targeted code inspection. It does not certify the absence of defects or supply a penetration test, accessibility certification or independent academic review.

## Reproduction checklist

1. Use the [README setup](../README.md#installation) in a fresh checkout. Supply the public O*NET archive and obtain the pinned public encoder. The release check used an existing verified archive and cached model. No public download availability claim follows.
2. Run the offline suite and [browser checks](professor_demo.md#rehearse-before-presenting). The core application and dashboard do not require the private bundle. Use the separately prepared machine for the live fictional simulation.
3. Verify the two research reports against [archived test aggregates](../evaluation/scibs_results.md) and [development results](scibs_dev/README.md). Do not rerun either experiment as an installation step.
4. For an approved adult-only, cost-permitted test run the [separate live Gemini browser check](gemini.md#repeat-the-live-browser-regression). Metadata connectivity and successful fallback do not establish live explanation success. See the [release verification record](verification.md).
5. Before tagging, require the offline suite, checkout reproduction, private demo checks and a successful live explanation with citation rendering. Leave the academic tag pending if any check fails.

## Submission contents

Use a Git archive of the reviewed commit. Avoid compressing the working directory. The package includes [technical chapters](dissertation.md), [indexed diagrams and source schema](figures/README.md), [review script and viva bank](viva.md), aggregate reports, software and reviewed fictional examples. Keep the release candidate distinct from a final tagged submission.

```bash
git status --short
git archive --format=zip --prefix=Career-Compass/ -o ../Career-Compass-academic-rc1.zip HEAD
unzip -l ../Career-Compass-academic-rc1.zip
```

Review the paths before sharing. Exclude real credentials, uploads, datasets, runtime storage, databases, indexes, caches and weights. Example environment files contain blank credentials. Empty template files, public reviewed resource metadata, source code, aggregate measurements and synthetic test cases are intentional. No external submission has been made.
