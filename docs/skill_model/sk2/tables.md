# Locked comparisons

Single recorded origin. Coverage is the fraction of codes appearing at least once in the first five. Times in ms are warm single-query medians averaged over runs, excluding sorting. Ablated contributions reuse joint logits.

## final

Method | P@5 | R@5 | NDCG@5 | P@10 | R@10 | NDCG@10 | MRR | Coverage | ms | Joint − method MRR 95% CI
---|---|---|---|---|---|---|---|---|---|---
uniform | 0.00219 | 0.01094 | 0.00645 | 0.00197 | 0.01969 | 0.00931 | 0.01060 | 0.00543 | 0.001 | [0.03170, 0.05692]
lexical | 0.00044 | 0.00219 | 0.00109 | 0.00044 | 0.00438 | 0.00187 | 0.00391 | 0.43913 | 0.159 | [0.03995, 0.06214]
direct | 0.00000 | 0.00000 | 0.00000 | 0.00000 | 0.00000 | 0.00000 | 0.00141 | 0.41196 | 0.092 | [0.04243, 0.06493]
MiniLM | 0.00219 | 0.01094 | 0.00835 | 0.00241 | 0.02407 | 0.01242 | 0.01514 | 0.74130 | 0.016 | [0.02848, 0.05127]
reference | 0.01080 | 0.05398 | 0.03391 | 0.00963 | 0.09628 | 0.04746 | 0.04741 | 0.46123 | 0.619 | [-0.00237, 0.01749]
joint | 0.01327 | 0.06637 | 0.04127 | 0.01167 | 0.11670 | 0.05736 | 0.05491 | 0.58986 | 0.634 | [0.00000, 0.00000]
remove_GMF | 0.01284 | 0.06419 | 0.04050 | 0.01065 | 0.10649 | 0.05395 | 0.05331 | 0.34384 | — | [-0.00907, 0.01241]
remove_GCN | 0.00306 | 0.01532 | 0.00920 | 0.00270 | 0.02699 | 0.01298 | 0.01666 | 0.32609 | — | [0.02703, 0.05077]
gcn | 0.01561 | 0.07805 | 0.05024 | 0.01342 | 0.13421 | 0.06839 | 0.06427 | 0.53949 | 0.631 | [-0.02068, 0.00172]
gmf | 0.00744 | 0.03720 | 0.02256 | 0.00722 | 0.07221 | 0.03371 | 0.03576 | 0.58732 | 0.036 | [0.01006, 0.02889]
free | 0.00700 | 0.03501 | 0.02170 | 0.00635 | 0.06346 | 0.03067 | 0.03323 | 0.72101 | 0.635 | [0.01155, 0.03253]
randomized | 0.00627 | 0.03136 | 0.01991 | 0.00686 | 0.06856 | 0.03161 | 0.03391 | 0.63188 | 0.635 | [0.01141, 0.03122]

## visible

Method | P@5 | R@5 | NDCG@5 | P@10 | R@10 | NDCG@10 | MRR | Coverage | ms | Joint − method MRR 95% CI
---|---|---|---|---|---|---|---|---|---|---
uniform | 0.00223 | 0.01114 | 0.00657 | 0.00200 | 0.02004 | 0.00948 | 0.01077 | 0.00543 | 0.001 | [0.07954, 0.11406]
lexical | 0.16927 | 0.84633 | 0.77790 | 0.09198 | 0.91982 | 0.80199 | 0.76987 | 0.65000 | 0.212 | [-0.69535, -0.62840]
direct | 0.17461 | 0.87305 | 0.80732 | 0.09510 | 0.95100 | 0.83263 | 0.79891 | 0.65978 | 0.119 | [-0.72486, -0.65921]
MiniLM | 0.13274 | 0.66370 | 0.58296 | 0.07372 | 0.73719 | 0.60673 | 0.57489 | 0.85326 | 0.015 | [-0.50823, -0.42794]
reference | 0.01425 | 0.07127 | 0.04362 | 0.01381 | 0.13808 | 0.06497 | 0.05983 | 0.45797 | 0.618 | [0.03372, 0.06198]
joint | 0.02955 | 0.14774 | 0.09553 | 0.02279 | 0.22791 | 0.12092 | 0.10762 | 0.57210 | 0.634 | [0.00000, 0.00000]
remove_GMF | 0.02643 | 0.13215 | 0.08873 | 0.02146 | 0.21455 | 0.11528 | 0.10463 | 0.35290 | — | [-0.01157, 0.01685]
remove_GCN | 0.00238 | 0.01188 | 0.00644 | 0.00260 | 0.02598 | 0.01097 | 0.01405 | 0.33333 | — | [0.07696, 0.11046]
gcn | 0.04202 | 0.21010 | 0.14240 | 0.03289 | 0.32888 | 0.18047 | 0.15489 | 0.55036 | 0.632 | [-0.06577, -0.02943]
gmf | 0.01321 | 0.06607 | 0.04079 | 0.01099 | 0.10987 | 0.05513 | 0.05137 | 0.58080 | 0.033 | [0.04188, 0.07115]
free | 0.01143 | 0.05716 | 0.03431 | 0.00980 | 0.09800 | 0.04752 | 0.04415 | 0.71051 | 0.633 | [0.04768, 0.07933]
randomized | 0.01173 | 0.05865 | 0.03562 | 0.01024 | 0.10245 | 0.04968 | 0.04640 | 0.61703 | 0.635 | [0.04776, 0.07543]

## Training ledger

Design | Arm | Seed | Queries | Active scalars | Epoch | Validation MRR | Fit seconds | Bytes
---|---|---|---|---|---|---|---|---
reference | reference | 42 | 10588 | 32896 | 3 | 0.05040 | 1.428 | 2802240
sparse | sparse | 42 | 2649 | 32896 | 14 | 0.05564 | 0.515 | 2802240
six | six | 42 | 3530 | 32896 | 11 | 0.05774 | 0.606 | 2802240
typed | joint | 42 | 10588 | 33152 | 3 | 0.06278 | 1.687 | 2908312
shuffle | joint | 42 | 10588 | 33152 | 3 | 0.05534 | 1.644 | 2908312
onehop | joint | 42 | 10588 | 32096 | 3 | 0.04364 | 1.573 | 2903928
individual | joint | 42 | 10588 | 33350 | 3 | 0.05325 | 2.314 | 4344456
initialized | joint | 42 | 10588 | 33350 | 3 | 0.05291 | 2.314 | 4344456
gated | joint | 42 | 10588 | 33383 | 12 | 0.06186 | 2.360 | 4344740
pair | joint | 42 | 10588 | 33383 | 1 | 0.02377 | 2.970 | 4344740
combined | joint | 42 | 10588 | 33383 | 3 | 0.05170 | 3.167 | 4344740
typed | gcn | 42 | 10588 | 3680 | 10 | 0.05895 | 1.546 | 2908312
typed | gmf | 42 | 10588 | 30816 | 4 | 0.04282 | 0.701 | 2908312
typed | free | 42 | 10588 | 33152 | 10 | 0.03426 | 1.659 | 2908312
typed | randomized | 42 | 10588 | 33152 | 3 | 0.04130 | 1.657 | 2908312
reference | reference | 43 | 10588 | 32896 | 3 | 0.05572 | 1.440 | 2802240
typed | joint | 43 | 10588 | 33152 | 2 | 0.06055 | 1.654 | 2908312
typed | gcn | 43 | 10588 | 3680 | 13 | 0.06637 | 1.552 | 2908312
typed | gmf | 43 | 10588 | 30816 | 3 | 0.04157 | 0.701 | 2908312
typed | free | 43 | 10588 | 33152 | 3 | 0.04389 | 1.683 | 2908312
typed | randomized | 43 | 10588 | 33152 | 3 | 0.03859 | 1.656 | 2908312
reference | reference | 44 | 10588 | 32896 | 5 | 0.04946 | 1.419 | 2802240
typed | joint | 44 | 10588 | 33152 | 3 | 0.05855 | 1.651 | 2908312
typed | gcn | 44 | 10588 | 3680 | 9 | 0.06427 | 1.549 | 2908312
typed | gmf | 44 | 10588 | 30816 | 2 | 0.04533 | 0.700 | 2908312
typed | free | 44 | 10588 | 33152 | 4 | 0.03419 | 1.667 | 2908312
typed | randomized | 44 | 10588 | 33152 | 4 | 0.03596 | 1.659 | 2908312

## Fictional API examples

Top occupation with count of matching published facts. The columns use different training graphs. A single observation may recur across suggested occupations.

Profile | Encoded | Frozen SK1 | Locked SK2 | Top-five fact counts SK1 → SK2
---|---|---|---|---
software | 6 | Computer and Information Research Scientists (6) | Validation Engineers (5) | 27 → 26
data | 6 | Data Scientists (6) | Digital Forensics Analysts (2) | 20 → 20
mechanical | 5 | Chemical Engineers (5) | Computer Hardware Engineers (4) | 23 → 23
electrical | 5 | Biochemists and Biophysicists (2) | Geoscientists, Except Hydrologists and Geographers (2) | 11 → 11
commerce | 6 | Accountants and Auditors (4) | Credit Analysts (3) | 19 → 21
health | 6 | Dermatologists (6) | Histology Technicians (4) | 30 → 24
creative | 4 | Special Effects Artists and Animators (4) | Prepress Technicians and Workers (3) | 19 → 18
short | 1 | Clinical Data Managers (1) | Diagnostic Medical Sonographers (1) | 5 → 5
ai | 5 | Computer and Information Research Scientists (5) | Database Architects (3) | 17 → 16
civil | 5 | Computer Hardware Engineers (3) | Marine Engineers and Naval Architects (4) | 20 → 20
