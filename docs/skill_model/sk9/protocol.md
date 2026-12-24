# CC-SK9 prospective decision record

Base e50242d. Freeze this file in its own commit before implementation or candidate scores. No training, student data, SCIBS partitions, historical query files or tuning. The previously examined O*NET 31.0 panel is development material. No unused independent student judgments are established. The 20 archived cases plus new scripted discipline, sparse and conflict probes are diagnostics only. No discipline label enters a score.

## Sampling and targets

Exploratory five-fold grouped cross-validation by origin occupation. Shuffle panel indices using Python Random(9409), assign cyclic folds, sample once per eligible origin in shuffled order. Use four distinct visible Skill/Software concepts, one Knowledge IM ≥3.5 as preparation and two distinct DWAs each present in at least three panel jobs (sample from sorted keys). First DWA is desired, second is hidden. Keep all variants of an origin together. Fixed rules require no fitting. Report out-of-fold predictions pooled by origin and separate fold results. The backbone already knows the panel. This measures neither inductive transfer nor human relevance.

Rank all 920 with stable panel ties. Primary task excludes the origin after scoring and grades every other occupation sharing the unseen second DWA as relevant. Re-run diversification without origin. Secondary task retrieves the single origin on the full panel (optimistic visible overlap). Repeat with first two and first one preparation concepts, and separately four without either context. No target-derived candidate filtering in ordinary arms. Report hard restriction separately on explicitly simulated must-have first activity, no relaxation or padding with unrelated jobs.

## Locked arms

Compare verified standalone GCN and GMF, frozen joint alone, direct graph hit share, learned gated evidence alone, SK3, deployed SK4 (knowledge and activity 1 to 2, multiplier 8), and direct and evidence controls with identical SK4 context. Keep joint population Z unchanged in all candidates. Let n count confirmed distinct skills/tools. Test in sequence

1. Replace gated E with monotone 8E/sum(softplus coefficients), preserving learned feature ratios.
2. Instead use 8 times mean binary hit, removing repeated features and degree discount.
3. Weight hits by sqrt(IDF), dividing by total weights, then separately multiply rated hits by stored IM/5. Presence alone remains binary when unrated.
4. Shrink that evidence by n/(n+2), retaining SK4 context.
5. Separate roles, adding 2 times mean preparation knowledge strength and 8 times mean direction support. Then weight direction terms individually by 1−0.5df/920 (panel frequency). No inference from software or degree. Confirmed direction uses exact DWA or normalized Knowledge only.
6. Sole promotion candidate adds greedy MMR to step 5 with frequency weighting. Within identical positive direction support status subtract at most 0.35 for redundancy (maximum of 1 for either related edge and 0.5 for same major SOC across already chosen jobs). Never let a weaker support class pass a supported leader through this penalty. Apply through position ten. Separately examine exact mandatory activity restriction.

## Measurements and gates

For both tasks report binary NDCG@5/10, P/R@5 and MRR. Also report hidden activity hit@5, mean visible hit fraction, selected activity support, distinct major families and related pairs in five, panel coverage, screened degree versus exposure Pearson correlation and mean exposed degree. Break down by SOC major as discipline proxy. Use paired percentile 95% intervals over 2,000 origin resamples (seed 9409). Warm local single-query p95 includes ranking, excludes loading and I/O.

Require all versus SK4 on the four-concept task for promotion

- Hidden NDCG@5 gain ≥0.01 with paired lower bound above zero and hidden hit gain ≥0.01.
- Visible activity support gain ≥0.05, skill support loss ≤0.04 and origin NDCG@5 loss ≤0.03.
- Hidden NDCG@5 loss ≤0.02 on each sparse and context-free variant and ≤0.05 in every major with ≥20 origins.
- Mean distinct families cannot decline, coverage ≥95% of baseline, degree correlation increase ≤0.05, warm p95 under 100 ms on at least 100 calls.
- Finite reconstructed scores within 1e-5, both branches active, source integrity and workflow checks pass.

These margins require practical recovery beyond visible matching while bounding preparation, access and concentration costs. No substitution of a better ablation after inspection. Failure retains SK4 and leaves all candidate controls offline. Success permits exploration only, subject to review.
