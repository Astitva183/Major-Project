# CC-SK3 evidence and retrieval ledger

Joint is the SK1 baseline on visible inputs. On masked inputs all neural backbones were retrained and SK3 denotes head transfer. Coverage is the fraction of 920 codes in the union of top fives. Times are warm medians in milliseconds for one query with cached representations.

## full · 164 occupations

Mean shortlist size 142.37, candidate recall 0.95732 [0.92683, 0.98780]. Full scoring retains all 920.

Method | MRR | Recall@5 | NDCG@5 | Support | Omitted | Coverage | ms | 95% CI for SK3 minus method MRR
---|---|---|---|---|---|---|---|---
joint | 0.12665 | 0.18902 | 0.11477 | 0.55366 | 0.47744 | 0.37500 | 0.62442 | [0.66980, 0.77054]
gcn | 0.17671 | 0.26220 | 0.16729 | 0.57154 | 0.47287 | 0.39891 | 0.62375 | [0.61376, 0.72842]
gmf | 0.20283 | 0.26829 | 0.19946 | 0.54573 | 0.44268 | 0.45870 | 0.62113 | [0.58679, 0.70364]
free | 0.22445 | 0.32317 | 0.23009 | 0.55813 | 0.46128 | 0.46739 | 0.62808 | [0.56275, 0.68094]
randomized | 0.20388 | 0.29268 | 0.20641 | 0.55508 | 0.46555 | 0.47065 | 0.62183 | [0.58486, 0.69821]
SK2 | 0.11372 | 0.14634 | 0.09906 | 0.53780 | 0.46616 | 0.38913 | 0.63721 | [0.67942, 0.78692]
SK3 | 0.84747 | 0.89024 | 0.85096 | 0.78333 | 0.53140 | 0.52935 | 0.79871 | [0.00000, 0.00000]
add-42 | 0.84755 | 0.89024 | 0.85096 | 0.78333 | 0.53140 | 0.52935 | 0.78671 | [-0.00026, 0.00001]
add-43 | 0.84755 | 0.89024 | 0.85096 | 0.78333 | 0.53140 | 0.52935 | 0.79250 | [-0.00026, 0.00001]
add-44 | 0.84755 | 0.89024 | 0.85096 | 0.78333 | 0.53140 | 0.52935 | 0.79546 | [-0.00026, 0.00001]
gate-42 | 0.84747 | 0.89024 | 0.85096 | 0.78333 | 0.53140 | 0.52935 | 0.79750 | [0.00000, 0.00000]
gate-43 | 0.84747 | 0.89024 | 0.85096 | 0.78333 | 0.53140 | 0.52935 | 0.79004 | [0.00000, 0.00000]
gate-44 | 0.84747 | 0.89024 | 0.85096 | 0.78333 | 0.53140 | 0.52935 | 0.79100 | [0.00000, 0.00000]
direct | 0.76650 | 0.81098 | 0.77269 | 0.78354 | 0.56463 | 0.33152 | 0.00487 | [0.04714, 0.11838]
MiniLM | 0.29642 | 0.35366 | 0.28600 | 0.61707 | 0.44970 | 0.45543 | 0.01392 | [0.48709, 0.61212]
shortlist | 0.12731 | 0.18902 | 0.11477 | 0.55366 | 0.47744 | 0.37500 | 0.69804 | [0.66926, 0.77005]

## short · 164 occupations

Mean shortlist size 139.44, candidate recall 0.76220 [0.69512, 0.82317]. Full scoring retains all 920.

Method | MRR | Recall@5 | NDCG@5 | Support | Omitted | Coverage | ms | 95% CI for SK3 minus method MRR
---|---|---|---|---|---|---|---|---
joint | 0.06514 | 0.09146 | 0.05394 | 0.56341 | 0.46585 | 0.36739 | 0.62683 | [0.37281, 0.50109]
gcn | 0.10300 | 0.15244 | 0.09496 | 0.57805 | 0.45671 | 0.38261 | 0.62262 | [0.33365, 0.46305]
gmf | 0.11532 | 0.13415 | 0.10424 | 0.58171 | 0.44482 | 0.42935 | 0.64125 | [0.31938, 0.45252]
free | 0.12226 | 0.14634 | 0.10816 | 0.58780 | 0.46951 | 0.45435 | 0.61517 | [0.31647, 0.44190]
randomized | 0.09948 | 0.14634 | 0.09538 | 0.57317 | 0.44146 | 0.42609 | 0.62442 | [0.33625, 0.46653]
SK2 | 0.07523 | 0.10366 | 0.06639 | 0.57439 | 0.47226 | 0.38913 | 0.63271 | [0.35882, 0.49267]
SK3 | 0.50098 | 0.56707 | 0.50532 | 0.78780 | 0.45762 | 0.44457 | 0.78462 | [0.00000, 0.00000]
add-42 | 0.50104 | 0.56707 | 0.50532 | 0.78780 | 0.45762 | 0.44457 | 0.78017 | [-0.00027, 0.00010]
add-43 | 0.50104 | 0.56707 | 0.50532 | 0.78780 | 0.45762 | 0.44457 | 0.77354 | [-0.00027, 0.00010]
add-44 | 0.50106 | 0.56707 | 0.50532 | 0.78780 | 0.45762 | 0.44457 | 0.77346 | [-0.00029, 0.00009]
gate-42 | 0.50098 | 0.56707 | 0.50532 | 0.78780 | 0.45762 | 0.44457 | 0.77942 | [0.00000, 0.00000]
gate-43 | 0.50098 | 0.56707 | 0.50532 | 0.78780 | 0.45762 | 0.44457 | 0.77875 | [0.00000, 0.00000]
gate-44 | 0.50097 | 0.56707 | 0.50532 | 0.78780 | 0.45762 | 0.44457 | 0.77713 | [-0.00000, 0.00004]
direct | 0.44978 | 0.50000 | 0.45407 | 0.78780 | 0.55762 | 0.22717 | 0.00450 | [0.02534, 0.07855]
MiniLM | 0.11577 | 0.15854 | 0.10980 | 0.60915 | 0.43506 | 0.35978 | 0.01333 | [0.32068, 0.45257]
shortlist | 0.06583 | 0.09146 | 0.05394 | 0.56341 | 0.46585 | 0.36739 | 0.69483 | [0.37186, 0.49999]

## masked · 154 occupations

Mean shortlist size 145.48, candidate recall 0.13636 [0.08442, 0.19481]. Full scoring retains all 920.

Method | MRR | Recall@5 | NDCG@5 | Support | Omitted | Coverage | ms | 95% CI for SK3 minus method MRR
---|---|---|---|---|---|---|---|---
joint | 0.00337 | 0.00000 | 0.00000 | 0.50087 | 0.29740 | 0.34348 | 0.62229 | [-0.00087, -0.00049]
gcn | 0.03938 | 0.03247 | 0.02369 | 0.48918 | 0.30487 | 0.30870 | 0.62133 | [-0.05828, -0.01921]
gmf | 0.00143 | 0.00000 | 0.00000 | 0.39870 | 0.27792 | 0.14239 | 0.61954 | [0.00101, 0.00156]
free | 0.00143 | 0.00000 | 0.00000 | 0.43333 | 0.28442 | 0.14674 | 0.61788 | [0.00101, 0.00155]
randomized | 0.00146 | 0.00000 | 0.00000 | 0.45195 | 0.29481 | 0.21087 | 0.61854 | [0.00097, 0.00153]
SK3 | 0.00269 | 0.00000 | 0.00000 | 0.75671 | 0.33377 | 0.35217 | 0.78504 | [0.00000, 0.00000]
direct | 0.00180 | 0.00000 | 0.00000 | 0.92208 | 0.45325 | 0.17717 | 0.00458 | [0.00065, 0.00118]
MiniLM | 0.01459 | 0.00649 | 0.00649 | 0.62294 | 0.29221 | 0.35000 | 0.01363 | [-0.02601, -0.00390]
shortlist | 0.00390 | 0.00000 | 0.00000 | 0.50087 | 0.29740 | 0.34348 | 0.68721 | [-0.00168, -0.00077]

## Training

Model | Best epoch | Validation MRR | Final epoch CE | Seconds
---|---:|---:|---:|---:
add-42 | 29 | 0.714727 | 0.68329 | 2.160
add-43 | 29 | 0.714727 | 0.68326 | 2.131
add-44 | 29 | 0.714727 | 0.68327 | 2.151
gate-42 | 30 | 0.714782 | 0.68151 | 2.210
gate-43 | 30 | 0.714771 | 0.68168 | 2.239
gate-44 | 30 | 0.714779 | 0.68112 | 2.220
masked-joint | 10 | 0.004850 | 3.54423 | 0.431
masked-gcn | 10 | 0.139683 | 4.45262 | 0.429
masked-gmf | 8 | 0.001441 | 5.04195 | 0.326
masked-free | 7 | 0.001424 | 4.59102 | 0.468
masked-randomized | 10 | 0.001464 | 4.94833 | 0.442

## Fictional checks

Profile | Encoded | SK1 first | SK3 first | Top-five matches before → after
---|---:|---|---|---:
software | 6 | Computer and Information Research Scientists | Bioinformatics Scientists | 27 → 30
data | 6 | Data Scientists | Data Scientists | 20 → 23
mechanical | 5 | Chemical Engineers | Fuel Cell Engineers | 23 → 25
electrical | 5 | Biochemists and Biophysicists | Fuel Cell Engineers | 11 → 20
commerce | 6 | Accountants and Auditors | Tax Examiners and Collectors, and Revenue Agents | 19 → 25
health | 6 | Dermatologists | Orthoptists | 30 → 30
creative | 4 | Special Effects Artists and Animators | Poets, Lyricists and Creative Writers | 19 → 20
ai | 5 | Computer and Information Research Scientists | Data Scientists | 17 → 20
civil | 5 | Computer Hardware Engineers | Fire-Prevention and Protection Engineers | 20 → 25
cybersecurity | 6 | Electronics Engineers, Except Computer | Computer Network Support Specialists | 20 → 29
electronics | 6 | Computer Hardware Engineers | Robotics Engineers | 17 → 22
