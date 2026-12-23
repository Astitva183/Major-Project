# Measured walkthrough · fictional Spatial thinker

[Audit and notation](README.md) · [Generator](../../scripts/audit_methodology.py)

One fictional input, no observed outcomes. Display rounding follows calculation. All vector positions below are in storage order.

```text
bundle SHA-256 aca6c57bf4d79ec0c9340d206b5583a7e433ffbe8d039661e9ec92b421ffe5b0
graph nodes {'Interest': 50, 'Skill': 35, 'Activity': 41, 'Occupation': 1016, 'Software': 8908}
graph edges {'HAS_SPECIFIC_INTEREST': 73062, 'USES_SOFTWARE': 31821, 'HAS_WORK_ACTIVITY': 74702, 'HAS_TRANSFERABLE_SKILL': 45500, 'HAS_ESSENTIAL_SKILL': 18200, 'HAS_CAREER_INTEREST': 8307}
eligible edges {'HAS_SPECIFIC_INTEREST': 2129, 'USES_SOFTWARE': 31821, 'HAS_WORK_ACTIVITY': 22570, 'HAS_TRANSFERABLE_SKILL': 6974, 'HAS_ESSENTIAL_SKILL': 5909, 'HAS_CAREER_INTEREST': 1958}
isolated before loops 96 normalized entries 80222
Winner and Mathematics skill degrees without loops 35 237
normalized edge, first feature, message component 0.010803395882248878 -0.01620766520500183 -0.00017509782628621906
isolated occupations 93
interests ['writing', 'mathematics', 'biology', 'teaching']
raw answers 4 4 4 4 4 4 4 4 4 4 3 3 3 5 3 3 5 3 3 3 4 4 4 4 4 4 4 4 4 4 6 6 6 2 6 6 2 6 6 6 7 7 7 1 7 7 1 7 7 7 6 6 6 2 6 6 2 6 6 6
keyed items 4 4 4 4 4 4 4 4 4 4 3 3 3 3 3 3 3 3 3 3 4 4 4 4 4 4 4 4 4 4 6 6 6 6 6 6 6 6 6 6 7 7 7 7 7 7 7 7 7 7 6 6 6 6 6 6 6 6 6 6
reordered means = 6.000000 7.000000 4.000000 6.000000 3.000000 4.000000
six standardized and flags = 0.967839 2.028041 -1.089589 0.942042 -0.971363 -0.728390 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000
GMF appends these 6 blocks then 60 zeros to that 12-vector
-1.178629 -1.591313 -1.085903 -1.379046 -0.716425 -0.924617 -0.044542 -0.748394 -1.106264 -0.081130
-0.692201 -1.364886 -0.689231 -1.249678 -0.421910 -0.596223 -0.744789 -0.646631 -1.084886 -0.481252
-0.645864 -0.818346 -0.608423 -0.970008 -0.228804 -0.337930 -0.839717 -0.536666 -0.801574 -0.542750
0.661372 0.567999 0.878514 0.396006 0.823322 0.928103 0.845507 1.137038 0.747095 1.011829
1.340226 1.366404 1.536840 1.077000 1.602015 1.731458 1.751948 1.717980 1.563422 2.032771
0.581715 0.479737 0.723293 0.300910 0.940867 0.846430 1.108740 0.968710 0.684434 1.238547
shared winner 15-2021.00 panel index 6 graph row 264
```

## combined_center at the shared winner

```text
SX first 6 = 0.005360 0.009103 -0.006411 0.001537 -0.004377 -0.001467
H1 first 6 = 0.065099 0.119946 0.125743 -0.074024 -0.024090 0.091495
S ReLU(H1) first 6 = 0.097338 0.096363 0.064138 0.000000 0.046584 0.002542
H2 first 6 = 0.074987 0.196862 0.193591 -0.056325 -0.101366 0.188912
centered H2 first 6 = -0.006525 -0.015714 -0.016758 -0.004949 0.014664 -0.010990
student hidden ReLU first 6 = 0.606805 0.798550 0.000000 1.164381 0.736389 0.000000
graph / factor norms 0.05702268332242966 2.0332295894622803
student projection = -0.672217 -2.680909 1.358472 -2.268547 3.063363 3.788686 0.476007 0.967923 -2.152656 0.482900 1.812438 1.015997 1.223735 -1.528744 -1.241619 1.633662 1.522214 0.335536 -1.513465 0.258248 0.118847 1.450592 1.478737 2.732978 -2.313464 0.617424 1.497171 -0.014008 1.494137 2.783329 0.743813 1.672472
interaction first 6 = 0.274034 -0.145299 -0.372680 0.992936 0.442879 0.061386
weighted product sums by groups of 8 = 0.323670 0.374933 0.442662 1.524054
combined intercept = -2.081652
centered graph part of score = 0.001152
panel SD graph term = 0.221776
panel SD factor term = 1.119628
latent score = 0.583668
centered thresholds = -1.443351 -0.446241 0.463737 1.425855
logits = 2.027019 1.029908 0.119931 -0.842188
P(Y > 1,2,3,4) = 0.883605 0.736898 0.529947 0.301074
expected rating = 3.451524
```

## gmf_both at the shared winner

```text
student projection = 1.049446 -0.048069 -1.486870 -3.270995 0.908886 0.099855 -0.548135 4.926018 -2.200172 2.188966 -2.700107 -0.121504 -1.118940 -5.139003 -2.231457 1.262851 -4.312482 -1.023119 -0.597757 3.836030 -0.375265 2.786339 -1.756010 -0.905143 3.930135 -1.747035 -0.678146 -1.668569 -3.139815 -2.436415 1.531424 -0.602907
interaction first 6 = 0.330330 0.024996 -0.016134 0.605095 -0.000273 0.001016
weighted product sums by groups of 8 = 0.604309 0.760886 0.948570 1.073727
combined intercept = -2.099477
latent score = 1.288015
centered thresholds = -1.298632 -0.437493 0.433231 1.302894
logits = 2.586647 1.725507 0.854783 -0.014879
P(Y > 1,2,3,4) = 0.929997 0.848837 0.701570 0.496280
expected rating = 3.976684
```

## Semantic paths for the same occupation

- mathematics → Mathematics (exact, similarity n/a) → HAS_ESSENTIAL_SKILL, IM 5.0, normalized 1.0, contribution 1.0. Essential Skills.txt row 2590.
- biology → Science (semantic, similarity 0.672012) → HAS_ESSENTIAL_SKILL, IM 3.62, normalized 0.724, contribution 0.486537. Essential Skills.txt row 2592.

Alignment 1.486537, preparation 0.0. Mean position (2 + 2) / 2 = 2.0. Shared set size 27.

Input notice for writing — broad_match.

Input notice for teaching — broad_match.

## Full-catalogue semantic display

1. 19-2012.00 Physicists (1.555884, 0.0)
2. 15-2021.00 Mathematicians (1.486537, 0.0)
3. 15-2041.01 Biostatisticians (1.46161, 0.0)
4. 19-1029.04 Biologists (1.433247, 0.0)
5. 19-1021.00 Biochemists and Biophysicists (1.414411, 0.0)
6. 19-2011.00 Astronomers (1.39521, 0.0)
7. 17-2031.00 Bioengineers and Biomedical Engineers (1.369055, 0.0)
8. 19-1042.00 Medical Scientists, Except Epidemiologists (1.358253, 0.0)

## Panel ordered by fusion

Parentheses give pure ranks. Shared ranks are recomputed on the intersection. A dash means no eligible match.

| Code and title | GCN | GMF = fusion | Shared fusion rank | Semantic rank | Mean | Combined rank |
|---|---:|---:|---:|---:|---:|---:|
| 17-2161.00 Nuclear Engineers | 3.070785 (3) | 4.207321 (1) | 1 | 6 | 3.5 | 2 |
| 15-2021.00 Mathematicians | 3.451524 (1) | 3.976684 (2) | 2 | 2 | 2.0 | 1 |
| 17-2011.00 Aerospace Engineers | 3.109110 (2) | 3.945427 (3) | 3 | 7 | 5.0 | 4 |
| 17-2071.00 Electrical Engineers | 3.044693 (4) | 3.821641 (4) | 4 | 14 | 9.0 | 8 |
| 17-2141.02 Automotive Engineers | 2.867171 (6) | 3.691102 (5) | 5 | 11 | 8.0 | 6 |
| 17-1011.00 Architects, Except Landscape and Naval | 3.027299 (5) | 3.649172 (6) | 6 | 18 | 12.0 | 10 |
| 19-2012.00 Physicists | 2.605532 (9) | 3.429152 (7) | 7 | 1 | 4.0 | 3 |
| 15-2041.00 Statisticians | 2.335499 (13) | 3.243243 (8) | 8 | 3 | 5.5 | 5 |
| 13-2011.00 Accountants and Auditors | 2.404400 (12) | 3.230078 (9) | 9 | 19 | 14.0 | 12 |
| 19-2031.00 Chemists | 2.640467 (7) | 3.050303 (10) | 10 | 8 | 9.0 | 9 |
| 53-5021.00 Captains, Mates, and Pilots of Water Vessels | 2.131386 (16) | 3.041531 (11) | — | — | — | — |
| 13-2051.00 Financial and Investment Analysts | 1.922174 (22) | 2.928400 (12) | 11 | 21 | 16.0 | 16 |
| 19-2011.00 Astronomers | 2.638313 (8) | 2.910527 (13) | 12 | 5 | 8.5 | 7 |
| 15-1252.00 Software Developers | 2.583395 (10) | 2.878129 (14) | 13 | 23 | 18.0 | 20 |
| 17-1012.00 Landscape Architects | 2.236560 (15) | 2.812542 (15) | 14 | 22 | 18.0 | 21 |
| 11-3031.01 Treasurers and Controllers | 1.664107 (30) | 2.744396 (16) | 15 | 17 | 16.0 | 15 |
| 15-2011.00 Actuaries | 1.965777 (19) | 2.718930 (17) | 16 | 16 | 16.0 | 17 |
| 23-1011.00 Lawyers | 2.515998 (11) | 2.571117 (18) | — | — | — | — |
| 49-3023.00 Automotive Service Technicians and Mechanics | 1.935727 (21) | 2.526229 (19) | — | — | — | — |
| 19-2041.00 Environmental Scientists and Specialists, Including Health | 2.277967 (14) | 2.495875 (20) | 17 | 12 | 14.5 | 13 |
| 19-1012.00 Food Scientists and Technologists | 2.007494 (17) | 2.409639 (21) | 18 | 13 | 15.5 | 14 |
| 47-2111.00 Electricians | 1.761398 (27) | 2.399752 (22) | 19 | 24 | 21.5 | 23 |
| 27-2023.00 Umpires, Referees, and Other Sports Officials | 1.436287 (37) | 2.321139 (23) | — | — | — | — |
| 27-2021.00 Athletes and Sports Competitors | 1.831271 (23) | 2.262425 (24) | — | — | — | — |
| 19-3092.00 Geographers | 1.622383 (31) | 2.197871 (25) | 20 | 15 | 17.5 | 19 |
| 29-1021.00 Dentists, General | 1.770428 (25) | 2.190646 (26) | 21 | 27 | 24.0 | 25 |
| 19-1029.04 Biologists | 1.938885 (20) | 2.164813 (27) | 22 | 4 | 13.0 | 11 |
| 29-1123.00 Physical Therapists | 2.005664 (18) | 2.064363 (28) | — | — | — | — |
| 29-2012.00 Medical and Clinical Laboratory Technicians | 1.763056 (26) | 2.063637 (29) | 23 | 26 | 24.5 | 26 |
| 51-4121.00 Welders, Cutters, Solderers, and Brazers | 1.479954 (36) | 2.029455 (30) | — | — | — | — |
| 19-2042.00 Geoscientists, Except Hydrologists and Geographers | 1.734975 (28) | 1.992401 (31) | 24 | 9 | 16.5 | 18 |
| 33-3051.00 Police and Sheriff's Patrol Officers | 1.776650 (24) | 1.869026 (32) | — | — | — | — |
| 29-1221.00 Pediatricians, General | 1.549249 (32) | 1.809561 (33) | 25 | 25 | 25.0 | 27 |
| 13-2072.00 Loan Officers | 1.162616 (43) | 1.778562 (34) | 26 | 20 | 23.0 | 24 |
| 35-2014.00 Cooks, Restaurant | 1.516963 (33) | 1.679751 (35) | — | — | — | — |
| 27-3043.00 Writers and Authors | 1.213588 (39) | 1.559530 (36) | — | — | — | — |
| 47-2152.00 Plumbers, Pipefitters, and Steamfitters | 1.135603 (45) | 1.468743 (37) | — | — | — | — |
| 51-3011.00 Bakers | 1.424701 (38) | 1.433635 (38) | — | — | — | — |
| 29-1131.00 Veterinarians | 1.665627 (29) | 1.422059 (39) | 27 | 10 | 18.5 | 22 |
| 43-6014.00 Secretaries and Administrative Assistants, Except Legal, Medical, and Executive | 1.206409 (42) | 1.401961 (40) | — | — | — | — |
| 27-1022.00 Fashion Designers | 1.512270 (34) | 1.355749 (41) | — | — | — | — |
| 39-9011.00 Childcare Workers | 1.502555 (35) | 1.355363 (42) | — | — | — | — |
| 35-9021.00 Dishwashers | 1.042205 (47) | 1.331279 (43) | — | — | — | — |
| 27-1023.00 Floral Designers | 1.209546 (41) | 1.330080 (44) | — | — | — | — |
| 39-5012.00 Hairdressers, Hairstylists, and Cosmetologists | 1.211409 (40) | 1.266515 (45) | — | — | — | — |
| 27-2031.00 Dancers | 1.113965 (46) | 1.230883 (46) | — | — | — | — |
| 25-4022.00 Librarians and Media Collections Specialists | 1.147651 (44) | 1.189091 (47) | — | — | — | — |
| 39-5092.00 Manicurists and Pedicurists | 1.031891 (48) | 1.169320 (48) | — | — | — | — |

Occupation names and reorganized observations from [O*NET 31.0](https://www.onetcenter.org/database.html), USDOL/ETA, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). No endorsement implied.
