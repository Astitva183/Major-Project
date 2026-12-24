# CC-SK9 · How much should a preferred activity change the ranking?

**Keep CC-SK4 in the application, pending review.** Giving confirmed direction more influence helped recover other jobs sharing a hidden task. It also displaced too much evidence of preparation and narrowed the range of pathways within each list. Both losses exceeded the limits committed in [6a72c0d](protocol.md) before implementing or scoring the alternatives. No substitution, refit, runtime switch or release change.

[All comparisons and 36 fictional cases](tables.md) · [Aggregate measures and intervals](results.json) · [360 detailed result traces](diagnostics.json) · [Interest sensitivity](interests.json) · [Executable study](../../../evaluation/sk9/study.py)

## Why the current ranking can look surprising

The [serving equations](../../primary_methodology.md) and [original observations](../behavior.md) explain how apparent alignment can occur without any declared direction. MiniLM offers concepts for confirmation. The encoder pools confirmed concepts from the frozen Word2Vec and TransE representation using softmax attention, then projects through tanh to p. In the graph branch each present relation receives attention proportional to exp(p·r). Its two-hop message augments the occupation root. The GCN logit is the dot product of its head weights with p multiplied elementwise by this augmented root. GMF uses p multiplied by the job factor and the other head weights. The combined linear head sums both logits before standardization over 920 jobs to Z. A negative branch term can reduce a score.

For the screened hit matrix H and n distinct inputs, SK4 uses

~~~text
u = mean H
v = sum(H × IDF) / sum(IDF)             IDF = 1 + ln(921 / (1 + df))
f = [u, v, skill hits/n, software hits/n, other hits/n,
     sum(matched IM/5)/n, u × min(1, sqrt(66 / degree))]
E = sigmoid(w·p + b) × f·softplus(raw)
S4 = Z + E + 8 × role-weighted context
~~~

Degree counts screened direct links. Missing ratings add zero to the IM feature. The activity overlay uses a task-to-DWA link, while Knowledge uses (IM−1)/4. SK4 averages within roles, then divides by the sum of present role weights. A single field can get the entire context budget. A career goal with the same key can give exactly the same scores. Degrees, field labels in the examples and employment histories supply no inferred goal.

- Across the original 18,400 query-job pairs, the learned positive coefficients were 6.583, 7.824, 6.772, 6.528, 6.882, 0.067 and 10.783. The three type fractions sum to u exactly. The first feature correlated .972 with v and .977 with discounted overlap. Rated importance correlated .993 with the skill fraction. The other-type fraction was constant zero in these cases, so its correlations are null. These are pooled descriptive correlations.
- Observed gates .997342–.999961 imply sigmoid derivatives below .0027. This head barely varies its multiplier. Across-job evidence SD was 4.169–14.739 against unit neural SD. A lone tool match gives u=v=software fraction=1 irrespective of rarity. For Wireshark, degrees 55 and 100 give discount factors 1 and .812. Security Guards wins over Digital Forensics Analysts despite a lower Z. More links give more chances to match while the discount favors low degree on equal overlaps. Both mechanisms can operate together.
- The three crop-case inputs all matched Bioinformatics Technicians. The five occupations with the requested activity could receive at most eight extra points. The first appeared at 145. Generic communication skills also support many unrelated jobs. A shared label or activity cannot resolve all differences between them.
- Mechanical Design was outside the accepted mapping. Opposing SQL aliases removed both assertions, and unknown Writing supplied no positive signal. Manual and résumé claims stay self-reported. Projects and certificates can contribute individually confirmed concepts only. A degree, mention, desired skill or missing observation establishes no proficiency, credential or deficit.

## Locked changes

[Policy code](../../../evaluation/sk9/policy.py) keeps the original encoder, personalized graph attention, GMF and Z intact. Only explicitly selected inputs enter the offline study. No optional context gives zero context contribution. The experiment uses skill/tool preparation, optional academic knowledge K and a separate direction vector D over occupations. K is mean normalized knowledge support. D averages exact confirmed activity or desired-domain support times (1−df/1840), where df counts positive panel support. One appears for a matched DWA and zero for missing support. A missing link carries no negative penalty.

~~~text
q_i = sqrt(IDF_i) / sum sqrt(IDF)
h_ij = H_ij × (IM_ij/5 if rated, otherwise binary presence)
B_j = 8 × n/(n+2) × sum_i q_i h_ij
S9_j = Z_j + B_j + 2K_j + 8D_j
display selection utility = S9_j − 0.35 × max similarity to previously selected jobs
~~~

Binary software presence is a separate observation, without a rating. This design can still favor an unrated tool over a moderately rated skill. Square roots temper rarity and shrinkage bounds the maximum contribution from one input at 2.667. This is a heuristic reliability discount. No compatibility value is a probability.

At each of the first ten steps use the best remaining raw score to define the eligible support class (positive direction support or none). Choose within that class by utility, preserving raw order on ties. Similarity is one for either directed related edge, otherwise .5 within a major SOC family and zero elsewhere. The maximum starts at zero. This preserves the class of each current leader, without guaranteeing every preferred job outranks every unsupported job. Ordinary preferences retain the panel. The separate simulated **required** arm keeps only exact preferred-activity matches, with no backfill. In 128 of 848 masked queries fewer than five jobs remained. A real constraint would require an explicit student choice.

## What was measured

No unused permissioned student judgments were available. These exploratory grouped folds reuse the same O*NET catalogue and frozen job factors. Random seed 9409 shuffles panel indices. Each eligible origin contributes one four-concept sample, one knowledge observation of IM ≥3.5 and two distinct activities each observed in at least three panel jobs. 848 qualified. Cyclic folds contain 169, 172, 169, 170 and 168 origins. All variants stay with their origin. There is no fitted fold component or hyperparameter selection. The folds partition fixed-policy validation, with no claim of unseen-occupation training isolation.

The primary target is another occupation sharing the second, unprovided activity. Remove the origin after scoring, before selection. Binary NDCG divides discounted hits by ideal discounted hits under the full target set. Recall uses all relevant alternatives, precision uses five slots, MRR uses the first relevant rank or zero. The secondary full-panel target is the source itself, an optimistic reconstruction test. Neither target is a copy of the score. Correlated activities and shared graph construction still favor some methods. Report paired differences using 2,000 bootstrap draws over origins, without multiplicity correction. Shared occupational observations limit independence.

| Hidden task, four inputs | SK4 | Candidate | Paired change and 95% interval |
|---|---:|---:|---:|
| NDCG@5 | .1689 | .2317 | +.0627 [.0502, .0758] |
| NDCG@10 | .1634 | .2255 | +.0622 [.0510, .0738] |
| Precision@5 | .1573 | .2158 | +.0585 [.0465, .0708] |
| Recall@5 | .0612 | .0910 | +.0297 [.0224, .0374] |
| MRR | .3029 | .3886 | +.0857 [.0651, .1067] |
| Any hidden hit in five | .4151 | .5366 | +.1215 [.0908, .1521] |
| Selected activity support | .4627 | .9455 | +.4828 [.4585, .5071] |
| **Skill/tool overlap** | .7821 | .5951 | **−.1870 [−.1984, −.1760]** |
| **Distinct major families** | 2.5035 | 1.8243 | **−.6792 [−.7548, −.6014]** |
| Related pairs | 3.5991 | 4.2276 | +.6285 [.4564, .8019] |

The last two failed safeguards were overlap (maximum loss .04) and family count (no decline). Source NDCG@5 fell .9294→.9000, narrowly inside the .03 point-estimate limit, with difference interval [−.0397, −.0185]. Coverage rose 795→861 codes while mean exposed degree fell 89.99→87.97. Degree/exposure correlation rose .381→.396, within .05. Across-query catalogue coverage can rise while individual lists narrow. Warm p95 was 1.39 ms over 847 single-thread calls including all shared comparison arithmetic and candidate selection, excluding standalone controls, loading, retrieval and HTTP.

### Which changes mattered?

- Direct share, gated evidence, separately fitted seed-44 GCN, GMF and joint-only hidden NDCG@5 were .0641, .0943, .0960, .0868 and .0905. SK3 reached .1099. With identical context, direct share scaled to eight reached .2220 and gated evidence .1684. SK4 at .1689 was very close to evidence plus context. Branch participation alone gives no evidence of superiority.
- Monotone scaling to 8E divided by the coefficient sum achieved .2307 but retained only .6232 skill support. The alternative single hit fraction achieved .2214. Square-root specificity raised that to .2218, rated matching to .2246 and shrinkage to .2290. The dominant change came from reducing the evidence scale. The single-share alternative also changes the attainable maximum, so its comparison with monotone scaling cannot isolate redundancy alone.
- Role separation reached .2345. Frequency weighting left NDCG@5 unchanged at four decimals. MMR reduced related pairs from 4.5212 to 4.2276 and raised family count from 1.7453 to 1.8243 at a cost of .0028 NDCG@5. This recovered only part of the loss. Mandatory activity gave .2304 with .5776 skill support. Its perfect observed direction support follows from filtering.
- With one or two inputs plus context, hidden NDCG@5 improved .1884→.2193 and .1755→.2202. With four and no context it fell .1099→.1017, within the .02 limit. That variant's exposure correlation rose .175→.551 and source NDCG@5 fell .7160→.6265. Removing degree correction has a practical cost. The single-input exposure correlation also rose from −.013 to .285.
- Gains in hidden NDCG@5 ranged from .0555 to .0699 across folds. All 22 major SOC groups are in the [subgroup table](tables.md#hidden-activity-by-soc). No group with at least 20 cases lost more than .05. SOC 21 fell .0175 on 14 origins. SOC 45 has only six. These are occupational strata, with no student discipline or fairness inference.

## Diagnostic walkthroughs

The [record](diagnostics.json) keeps all 20 prior inputs and 16 additional fictional probes. Each lists confirmed concepts, exclusions, both top fives, raw branch logits, standardized Z, evidence, contextual support, selection penalty, exact source rows and US Job Zone guidance. Education is the largest positive available response, with null for missing evidence. No zone establishes personal eligibility. The [original archive](../discipline_audit.json) remains intact.

1. **Agriculture.** SK4 led with 1.348 + 30.815 + 0. The candidate placed Forest and Conservation Workers first. Raw GCN 3.00657 and GMF .31354 standardized together to .60989. Excel (Software Skills row 28579) contributed .98148. Crop evaluation (Tasks to DWAs row 17230) contributed 8 × (1−5/1840) = 7.97826. Total 9.56963. This job matches only one preparation term. The US zone is 1–2. The new first place illustrates the trade-off.
2. **Electrical design.** Fuel Cell Engineers led SK4 with zero requested activity points. Electrical Engineers led the candidate at 2.09038 + 3.03934 + 7.97826 = 13.10798. Civil structure design also supported Mechanical Engineers. The latter illustrates the limited specificity of exact activities.
3. **Sparse and conflicting.** Wireshark alone moved from Security Guards to Computer Programmers, with no career direction supplied. Writing alone moved from Judicial Law Clerks to Lawyers. Neither result identifies a reliable career. Offline feedback requests a confirmed project skill or desired activity. Opposed SQL declarations leave Python in the original conflict probe. Conflicting financial preparation and software goals produced Clinical Data Managers, without resolving the student's priorities.
4. **Role and interest sensitivity.** With Python and SQL, moving Biology from knowledge to career leaves SK4's top five identical because its sole role weight cancels. The candidate swaps positions three and four. In a separate descriptive [six-type probe](interests.json) exact O*NET interest declarations changed the legacy encoder norm difference by .807–1.397. Treating each as separate direction support left preparation fixed. Social matches rose from three to five, the others already had five. The exercise changes calibration as well as input handling. It measures visible alignment only and was outside selection. Semantic neighbors remain review suggestions. No unconfirmed similarity becomes an occupational observation.

## Verification and reproduction

Use the prepared research checkout with the [verified assets](../restore.md), original SK1 standalone files, raw archive and local retrieval index. The demo bundle alone supports the diagnostic replay. From the repository root with the Python environment active, run without optimization.

~~~sh
export HF_HUB_OFFLINE=1
python -m evaluation.sk9.study
python -m evaluation.sk9.diagnose
python -m evaluation.sk9.interests
python -m evaluation.primary_trace --audit
python -m evaluation.primary_index
python -m evaluation.primary_workflow
~~~

Replay checks archived results, ignoring elapsed time while preserving its gate. Separate float64 reconstruction of 36 × 920 candidate base scores from sparse edges and raw overlay rows had maximum absolute error 3.183×10⁻⁶. Displayed penalties were checked separately. The original 20 orders matched through ten. Distinct preparations changed p and relation attention. Original graph and GMF head gradient norms were .25284 and .08800. The [verification record](../../verification.md) covers source integrity and service integration.

The two failed gates keep every new policy, constraint and feedback prompt offline. The student workflow still returns one SK4 ranking and unchanged inspection, citation, qualification, gap and roadmap behavior. No sealed SCIBS partition was accessed. No new fit, credentials, student profiles or private weights are included. A future study needs independent judgments of how much preparation students will trade for a desired activity and what counts as a useful alternative.

Contains adapted O*NET 31.0 observations from USDOL/ETA under CC BY 4.0. See [attribution and modifications](../../reuse.md). No endorsement implied.
