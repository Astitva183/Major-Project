# SK4 behavior audit · fictional cases

[Methodology and score equations](../primary_methodology.md) · [Full 200-row record](discipline_audit.json) · [Executable checks](../../evaluation/discipline_audit.py)

**Decision.** Keep the existing weights, terms, eligibility rules and ranking. These are fixed examples for software inspection. Field names are descriptive labels only. None supplies a target, required occupation, relevance judgment or degree. No participant, SCIBS or historical evaluation records enter the audit.

Run `HF_HUB_OFFLINE=1 .venv/bin/python -m evaluation.discipline_audit` with the verified local SK4 assets. The script verifies the archived record when present. The full record stores claims, status, optional reviewed context, original-to-canonical labels and zero-based concept indices, excluded claims, ten ordered occupations per profile and their raw branch terms, standardized neural term, gated evidence, context, final score, screened degree, US zone and largest positive education response when available. Each matched observation is [label, source file, row, value]. Software and task paths can have no numerical rating. Positions 9–10 are diagnostic only. The API still returns eight.

## Independent numerical checks

The reference path reads frozen tensor state and materializes both interactions in float64. It applies masked softmax over present relations directly, expands the two affine message transforms, builds query hit matrices from the sparse public links, recomputes IDF, median-degree discount, positive coefficients, gate and population standardization, then joins context to visible source rows. The suite uses zero or one context per case. The existing numerical trace separately exercises two weighted roles.

All 20 × 920 scores were finite. The ordinary and traced float32 passes had identical values and stable order. All 160 displayed positions matched the inspection endpoint exactly, with identical API responses before and after inspection. The independent path agreed within absolute 0.00001 across every tested field. Maximum score deviation was 0.000007492, raw logit deviation 0.000006584 and attention deviation 0.000000114. Different operation ordering and precision allow small rounding differences. Exact parity concerns the two serving paths. The float64 check shares the verified assets and input mapping. The separate [lineage check](../../evaluation/primary_trace.py) reconstructs the graph means and presence masks and compares the selected SK1 backbone.

## Observed first positions

Z is standardized joint GCN–GMF. E is gated evidence. C includes the context multiplier. The total uses full precision. Numbers are internal ranking units within a query.

| Fictional case | First occupation | Z | E | C | Total | Interpretation |
|---|---|---:|---:|---:|---:|---|
| Computer Science | Bioinformatics Technicians | 1.937 | 30.797 | 0.000 | 32.734 | All five terms overlap. No biology preference was supplied. |
| Software Engineering | Computer Systems Engineers/Architects | 2.050 | 26.068 | 8.000 | 36.118 | Software design has direct support. Architecture experience was never asserted. |
| Artificial Intelligence | Data Scientists | 2.212 | 29.246 | 6.480 | 37.938 | Shared ML tools do not distinguish AI research from analytics. |
| Data Science | Data Scientists | 2.235 | 29.178 | 8.000 | 39.413 | All six terms and the analysis activity match. Statistical proficiency is unknown. |
| Cybersecurity | Computer Network Support Specialists | 1.826 | 27.719 | 8.000 | 37.545 | Network support shares the security activity. All ten results fall in SOC 15. |
| Electronics and Communication | Electro-Mechanical and Mechatronics Technologists and Technicians | 2.061 | 30.380 | 3.500 | 35.940 | The telecom field supplied only 3.5 points. No hardware specialization was measured. |
| Electrical Engineering | Fuel Cell Engineers | 2.059 | 30.693 | 0.000 | 32.752 | The first job lacks the chosen design activity. The second receives eight points. |
| Mechanical Engineering | Energy Engineers, Except Wind and Solar | 2.116 | 30.200 | 6.420 | 38.736 | Mechanical Design was excluded. A mechanical knowledge match still contributes. |
| Civil Engineering | Water/Wastewater Engineers | 1.537 | 29.667 | 8.000 | 39.204 | Design activity matches. Professional registration is unassessed. |
| Commerce and Finance | Cost Estimators | 1.796 | 29.795 | 8.000 | 39.591 | Financial analysis is also used for estimation. No accountancy credential is implied. |
| Healthcare and Life Sciences | Biological Science Teachers, Postsecondary | 1.802 | 30.489 | 7.960 | 40.251 | Teaching ranks first without a teaching preference. The largest education share is doctoral. |
| Agriculture | Bioinformatics Technicians | 1.348 | 30.815 | 0.000 | 32.162 | No top-ten job supports crop evaluation. The three shared terms dominate. |
| Arts and Design | Environmental Restoration Planners | 1.356 | 30.782 | 8.000 | 40.138 | All three tools and visual work match. Restoration expertise was never supplied. |
| Humanities | Park Naturalists | 0.862 | 32.012 | 8.000 | 40.874 | The broad writing and research combination also supports park interpretation. |
| Sparse | Judicial Law Clerks | 1.533 | 32.009 | 0.000 | 33.542 | Writing alone does not establish legal training. |
| Interdisciplinary | Epidemiologists | 1.800 | 30.053 | 6.000 | 37.853 | The medical field changes support. Epidemiology qualifications remain unknown. |
| Conflicting | Climate Change Policy Analysts | 1.910 | 31.474 | 0.000 | 33.384 | The opposed SQL reports cancel and Writing is unknown. Only Python enters. |
| Tool alone | Security Guards | 0.708 | 31.673 | 0.000 | 32.381 | One workplace example cannot establish a preferred security role. |
| Tool with general skills | Digital Forensics Analysts | 0.909 | 29.924 | 0.000 | 30.832 | Adding general skills changes first place. All ten still list Wireshark. |
| General skills | Community Health Workers | 1.698 | 32.013 | 0.000 | 33.711 | Communication skills are widely shared. No health preference was supplied. |

## Where questionable results arise

**Direct evidence and sparsity.** Gate values ranged from 0.997342 to 0.999961. The gate applied almost full evidence across all cases. Evidence SD across candidates ranged from 4.169 to 14.739 versus 1 for the neural term. A single matched term can receive full overlap and specificity fractions. Writing alone put eight Zone 5 jobs in the first ten. A large score under sparse evidence is no confidence estimate.

**Degree and the neural term.** Across 200 slots, 134 codes appeared. Median slot degree was 93.5 versus 66 in the panel. Pearson correlation between screened degree and exposure counts across all 920 codes was .298. More links create more opportunities to match, yet the seventh feature discounts high degree. Security Guards and Digital Forensics Analysts both list Wireshark. Their degrees are 55 and 100. With that single input the adjusted shares are 1 and .812. Evidence favors the former 31.673 to 29.653, overcoming the neural preference .708 to 1.791. This measures catalogue exposure, not student popularity. The paired tool probe shows that adding general skills can reorder strong tool matches without displacing the tool from the top ten. It does not prove that general terms always dominate.

**Context and coverage.** Only five panel occupations have the selected crop activity. A full-panel diagnostic found the highest supported job at rank 145 (Forest and Conservation Workers, 17.463). The eight-point maximum cannot bridge large preparation gaps. Electrical design support moved a candidate to second with 22.937 evidence + 1.474 neural + 8 context, behind 30.693 + 2.059 for the first. In the arts example the first two jobs both earned 8 context points. Direct evidence favored restoration planning over interface design by 4.281 points despite a smaller neural component. Humanities has three historical-research matches in ten. Do not infer a personal preference for every occupation sharing that path.

**Preprocessing and graph filters.** The audit uses confirmed manual labels and reviewed aliases. The browser also verified a semantic candidate and the need to confirm possession. The omitted Mechanical Design label demonstrates a vocabulary boundary. SQL and its expanded conflicting alias were both excluded. Unknown Writing did not enter scoring. Exact duplicate contradictory entries are rejected by profile validation. The minimum observed IM among matched essential and transferable skills was 3.0. No evidence of lower-rated skills bypassing this cutoff was found. A threshold does not establish that a skill is distinctive. Software mentions have no IM. Overlay knowledge uses a different continuous scale.

**Diversity and qualifications.** Cybersecurity and mechanical cases each concentrated in a single major SOC group. No diversity objective is fitted. Zone education, training and experience and directed related-code joins passed for all 200 slots. Only 169 had a positive unsuppressed education share. A missing share cannot be filled in from the zone. US group descriptions and occupational survey responses are distinct. Neither establishes individual readiness, an Indian professional license or guaranteed movement between occupations.

**Research boundary.** No changes to ranking were evaluated or adopted. A future scoring change would need a prospective protocol, identical candidates and input coverage, matched baselines, uncertainty estimates, explicit quality and subgroup safeguards and independently reviewed relevance. These already inspected cases should remain regressions.
