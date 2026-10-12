# Professor-demo fictional profile review

Run 2026-10-12 against the real loopback POST `/recommendations/preview` and imported O*NET 31.0, 1,016 occupations. Before: commit `41061d1`, method `lexical-exploration-v1`. After: `lexical-exploration-v2` in this milestone. Catalogue generation: `995e0b74d4e8f4cf3935edfdcfaded9896d3c8277daa130102d4d9ae62ddef89`. No catalogue changes or downloads.

## Scope and review criteria

These 13 deliberately authored fictional profiles span arts, agriculture, health, law, commerce, engineering, education and animal care, including outside-degree exploration, no answers, common-only input and unknown/absent skills. Reviewed nonpersonal inputs are in `evaluation/fixtures/professor_profiles.json`. This convenience set is an engineering review, not a representative student dataset or independent evaluation. It has no suitability labels, accuracy, precision, recall or outcome metrics. The same examples informed fixes, so they are not a held-out test.

For each ranked result review: (1) relevance to stated intent, allowing adjacent exploration but flagging ambiguous word matches; (2) exact source/input/factor traceability rather than fluency; (3) repeated base occupations and remaining similar roles; (4) self-report/exposure versus externally confirmed competence and entry requirements; (5) correct abstention and no penalty for unknown/absent skills. Relevance judgments below are this repository review’s qualitative judgments, not expert ground truth.

## Changes and tradeoffs

- Ignore generic relationship definitions for ranking; retain them in career detail. Named elements and actual occupation titles/descriptions still contribute. This removes out-of-context example words but loses valid paraphrase/definition-only matches.
- Declared possession/absence matches only named essential/transferable skill elements. It can no longer turn a title or interest into a preparation claim. Unknown skills remain unused.
- Add symmetric finite variants teacher/teachers→teach and mathematical→mathematics; no other synonym expansion.
- Keep one strongest representative per O*NET base code (before the decimal). Prefer .00 only when factors tie; preserve higher-scoring specialization. Re-sort implicitly by the original order of retained candidates. Require at least five distinct bases, never pad. This can abstain on a legitimate narrow family and does not guarantee semantic diversity.
- Weight/order unchanged: title 4, description 3, named relationship 2; A descending then P descending then title/ID. Relationship-definition weight 1 is removed. All returned contributions remain inspectable.

## Reproduce

Start the normal backend with the ignored imported catalogue, then run:

```powershell
.\.venv\Scripts\python.exe -B -m scripts.review_demo --output .dist/demo-after.json
```

The command sends only the fixed fictional set, writes ignored JSON, and checks every returned reason against live GET career details, student input and factor sums. Final run: **13 successful HTTP POSTs; 140 reason checks passed**. Before/after top suggestions and actual reason text/locators are recorded below; no student request logging was added. v1 can be reproduced in an isolated checkout of `41061d1` with the same imported source and fixture inputs; avoid overwriting the current checkout.

## sparse

No answers yet.

```json
{}
```

**Review:** Expected abstention both times; no interests or preparation invented.

| Version | Status | Matched occupation count before family selection | Returned |
| --- | --- | ---: | ---: |
| Before v1 | insufficient_information | 0 | 0 |
| After v2 | insufficient_information | 0 | 0 |

| Rank | Before | After |
| ---: | --- | --- |

<details>
<summary>Before v1: actual reasons and notices</summary>


</details>


<details>
<summary>After v2: actual reasons and notices</summary>


</details>

## common_skill

Commerce student with only a common declared skill.

```json
{"education": {"level": "Undergraduate", "field_of_study": "Commerce"}, "skills": [{"name": "Writing", "possession": "has_skill"}]}
```

**Review:** Expected abstention both times. Writing is common, not sufficient alone. v2 counts only named skill elements, reducing candidate inflation (715→593).

| Version | Status | Matched occupation count before family selection | Returned |
| --- | --- | ---: | ---: |
| Before v1 | insufficient_information | 715 | 0 |
| After v2 | insufficient_information | 593 | 0 |

| Rank | Before | After |
| ---: | --- | --- |

<details>
<summary>Before v1: actual reasons and notices</summary>

- Notice: `skills` “Writing”: `broad_match`.

</details>


<details>
<summary>After v2: actual reasons and notices</summary>

- Notice: `skills` “Writing”: `broad_match`.

</details>

## art_outside_degree

Computer science undergraduate exploring visual art, no skills supplied.

```json
{"education": {"level": "Undergraduate", "field_of_study": "Computer science", "stage": "studying"}, "interests": ["painting", "illustration"]}
```

**Review:** Persistent poor tail: ranks 2–5 are coating/construction paint work, ranks 7–8 hazardous removal/taping. These are literal paint matches, not illustration intent. Fine Artists remains first. No degree exclusion. Use more specific wording; polysemy unresolved.

| Version | Status | Matched occupation count before family selection | Returned |
| --- | --- | ---: | ---: |
| Before v1 | ready | 8 | 8 |
| After v2 | ready | 8 | 8 |

| Rank | Before | After |
| ---: | --- | --- |
| 1 | Fine Artists, Including Painters, Sculptors, and Illustrators (27-1013.00) | Fine Artists, Including Painters, Sculptors, and Illustrators (27-1013.00) |
| 2 | Coating, Painting, and Spraying Machine Setters, Operators, and Tenders (51-9124.00) | Coating, Painting, and Spraying Machine Setters, Operators, and Tenders (51-9124.00) |
| 3 | Helpers--Painters, Paperhangers, Plasterers, and Stucco Masons (47-3014.00) | Helpers--Painters, Paperhangers, Plasterers, and Stucco Masons (47-3014.00) |
| 4 | Painters, Construction and Maintenance (47-2141.00) | Painters, Construction and Maintenance (47-2141.00) |
| 5 | Painting, Coating, and Decorating Workers (51-9123.00) | Painting, Coating, and Decorating Workers (51-9123.00) |
| 6 | Art, Drama, and Music Teachers, Postsecondary (25-1121.00) | Art, Drama, and Music Teachers, Postsecondary (25-1121.00) |
| 7 | Hazardous Materials Removal Workers (47-4041.00) | Hazardous Materials Removal Workers (47-4041.00) |
| 8 | Tapers (47-2082.00) | Tapers (47-2082.00) |

<details>
<summary>Before v1: actual reasons and notices</summary>


**1. Fine Artists, Including Painters, Sculptors, and Illustrators (27-1013.00)** — A=8, P=0 (matching points only).

- interest_alignment: `interests` “painting” → “painting” (all_tokens, tokens paint); actual fact: “Fine Artists, Including Painters, Sculptors, and Illustrators”. [title; Occupation Data.txt; occupation 27-1013.00]; contribution 4.
- interest_alignment: `interests` “illustration” → “illustration” (all_tokens, tokens illustration); actual fact: “Fine Artists, Including Painters, Sculptors, and Illustrators”. [title; Occupation Data.txt; occupation 27-1013.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**2. Coating, Painting, and Spraying Machine Setters, Operators, and Tenders (51-9124.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “painting” → “painting” (all_tokens, tokens paint); actual fact: “Coating, Painting, and Spraying Machine Setters, Operators, and Tenders”. [title; Occupation Data.txt; occupation 51-9124.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**3. Helpers--Painters, Paperhangers, Plasterers, and Stucco Masons (47-3014.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “painting” → “painting” (all_tokens, tokens paint); actual fact: “Helpers--Painters, Paperhangers, Plasterers, and Stucco Masons”. [title; Occupation Data.txt; occupation 47-3014.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**4. Painters, Construction and Maintenance (47-2141.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “painting” → “painting” (all_tokens, tokens paint); actual fact: “Painters, Construction and Maintenance”. [title; Occupation Data.txt; occupation 47-2141.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**5. Painting, Coating, and Decorating Workers (51-9123.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “painting” → “painting” (all_tokens, tokens paint); actual fact: “Painting, Coating, and Decorating Workers”. [title; Occupation Data.txt; occupation 51-9123.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**6. Art, Drama, and Music Teachers, Postsecondary (25-1121.00)** — A=3, P=0 (matching points only).

- interest_alignment: `interests` “painting” → “painting” (all_tokens, tokens paint); actual fact: “Teach courses in drama, music, and the arts including fine and applied art, such as painting and sculpture, or design and crafts. Includes both teachers primarily engaged in teaching and those who do a combination of teaching and research.”. [description; Occupation Data.txt; occupation 25-1121.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**7. Hazardous Materials Removal Workers (47-4041.00)** — A=3, P=0 (matching points only).

- interest_alignment: `interests` “painting” → “painting” (all_tokens, tokens paint); actual fact: “Identify, remove, pack, transport, or dispose of hazardous materials, including asbestos, lead-based paint, waste oil, fuel, transmission fluid, radioactive materials, or contaminated soil. Specialized training and certification in hazardous materials handling or a confined entry permit are generally required. May operate earth-moving equipment or trucks.”. [description; Occupation Data.txt; occupation 47-4041.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**8. Tapers (47-2082.00)** — A=3, P=0 (matching points only).

- interest_alignment: `interests` “painting” → “painting” (all_tokens, tokens paint); actual fact: “Seal joints between plasterboard or other wallboard to prepare wall surface for painting or papering.”. [description; Occupation Data.txt; occupation 47-2082.00]; contribution 3.
- No preparation match; not evidence of absent skills.

</details>


<details>
<summary>After v2: actual reasons and notices</summary>


**1. Fine Artists, Including Painters, Sculptors, and Illustrators (27-1013.00)** — A=8, P=0 (matching points only).

- interest_alignment: `interests` “painting” → “painting” (all_tokens, tokens paint); actual fact: “Fine Artists, Including Painters, Sculptors, and Illustrators”. [title; Occupation Data.txt; occupation 27-1013.00]; contribution 4.
- interest_alignment: `interests` “illustration” → “illustration” (all_tokens, tokens illustration); actual fact: “Fine Artists, Including Painters, Sculptors, and Illustrators”. [title; Occupation Data.txt; occupation 27-1013.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**2. Coating, Painting, and Spraying Machine Setters, Operators, and Tenders (51-9124.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “painting” → “painting” (all_tokens, tokens paint); actual fact: “Coating, Painting, and Spraying Machine Setters, Operators, and Tenders”. [title; Occupation Data.txt; occupation 51-9124.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**3. Helpers--Painters, Paperhangers, Plasterers, and Stucco Masons (47-3014.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “painting” → “painting” (all_tokens, tokens paint); actual fact: “Helpers--Painters, Paperhangers, Plasterers, and Stucco Masons”. [title; Occupation Data.txt; occupation 47-3014.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**4. Painters, Construction and Maintenance (47-2141.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “painting” → “painting” (all_tokens, tokens paint); actual fact: “Painters, Construction and Maintenance”. [title; Occupation Data.txt; occupation 47-2141.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**5. Painting, Coating, and Decorating Workers (51-9123.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “painting” → “painting” (all_tokens, tokens paint); actual fact: “Painting, Coating, and Decorating Workers”. [title; Occupation Data.txt; occupation 51-9123.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**6. Art, Drama, and Music Teachers, Postsecondary (25-1121.00)** — A=3, P=0 (matching points only).

- interest_alignment: `interests` “painting” → “painting” (all_tokens, tokens paint); actual fact: “Teach courses in drama, music, and the arts including fine and applied art, such as painting and sculpture, or design and crafts. Includes both teachers primarily engaged in teaching and those who do a combination of teaching and research.”. [description; Occupation Data.txt; occupation 25-1121.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**7. Hazardous Materials Removal Workers (47-4041.00)** — A=3, P=0 (matching points only).

- interest_alignment: `interests` “painting” → “painting” (all_tokens, tokens paint); actual fact: “Identify, remove, pack, transport, or dispose of hazardous materials, including asbestos, lead-based paint, waste oil, fuel, transmission fluid, radioactive materials, or contaminated soil. Specialized training and certification in hazardous materials handling or a confined entry permit are generally required. May operate earth-moving equipment or trucks.”. [description; Occupation Data.txt; occupation 47-4041.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**8. Tapers (47-2082.00)** — A=3, P=0 (matching points only).

- interest_alignment: `interests` “painting” → “painting” (all_tokens, tokens paint); actual fact: “Seal joints between plasterboard or other wallboard to prepare wall surface for painting or papering.”. [description; Occupation Data.txt; occupation 47-2082.00]; contribution 3.
- No preparation match; not evidence of absent skills.

</details>

## visual_arts

Design undergraduate, more specific art wording.

```json
{"education": {"level": "Undergraduate", "field_of_study": "Design"}, "interests": ["visual arts", "illustration"]}
```

**Review:** Stable top eight and more focused candidate pool (52→23). Architects and camera operators are adjacent visual domains rather than precise illustration matches. Source-backed does not imply equal relevance.

| Version | Status | Matched occupation count before family selection | Returned |
| --- | --- | ---: | ---: |
| Before v1 | ready | 52 | 8 |
| After v2 | ready | 23 | 8 |

| Rank | Before | After |
| ---: | --- | --- |
| 1 | Fine Artists, Including Painters, Sculptors, and Illustrators (27-1013.00) | Fine Artists, Including Painters, Sculptors, and Illustrators (27-1013.00) |
| 2 | Architects, Except Landscape and Naval (17-1011.00) | Architects, Except Landscape and Naval (17-1011.00) |
| 3 | Art Directors (27-1011.00) | Art Directors (27-1011.00) |
| 4 | Art Therapists (29-1129.01) | Art Therapists (29-1129.01) |
| 5 | Art, Drama, and Music Teachers, Postsecondary (25-1121.00) | Art, Drama, and Music Teachers, Postsecondary (25-1121.00) |
| 6 | Camera Operators, Television, Video, and Film (27-4031.00) | Camera Operators, Television, Video, and Film (27-4031.00) |
| 7 | Commercial and Industrial Designers (27-1021.00) | Commercial and Industrial Designers (27-1021.00) |
| 8 | Craft Artists (27-1012.00) | Craft Artists (27-1012.00) |

<details>
<summary>Before v1: actual reasons and notices</summary>


**1. Fine Artists, Including Painters, Sculptors, and Illustrators (27-1013.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “visual arts” → “visual arts” (all_tokens, tokens arts, visual); actual fact: “Visual Arts”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=26277; element_id=1.B.3.r; date=05/2026; scale_id=OI; value=7.0; occupation 27-1013.00]; contribution 2.
- interest_alignment: `interests` “illustration” → “illustration” (all_tokens, tokens illustration); actual fact: “Fine Artists, Including Painters, Sculptors, and Illustrators”. [title; Occupation Data.txt; occupation 27-1013.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**2. Architects, Except Landscape and Naval (17-1011.00)** — A=2, P=0 (matching points only).

- interest_alignment: `interests` “visual arts” → “visual arts” (all_tokens, tokens arts, visual); actual fact: “Visual Arts”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=10369; element_id=1.B.3.r; date=05/2026; scale_id=OI; value=4.26; occupation 17-1011.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**3. Art Directors (27-1011.00)** — A=2, P=0 (matching points only).

- interest_alignment: `interests` “visual arts” → “visual arts” (all_tokens, tokens arts, visual); actual fact: “Visual Arts”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=26113; element_id=1.B.3.r; date=05/2026; scale_id=OI; value=6.69; occupation 27-1011.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**4. Art Therapists (29-1129.01)** — A=2, P=0 (matching points only).

- interest_alignment: `interests` “visual arts” → “visual arts” (all_tokens, tokens arts, visual); actual fact: “Visual Arts”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=30951; element_id=1.B.3.r; date=05/2026; scale_id=OI; value=4.76; occupation 29-1129.01]; contribution 2.
- No preparation match; not evidence of absent skills.

**5. Art, Drama, and Music Teachers, Postsecondary (25-1121.00)** — A=2, P=0 (matching points only).

- interest_alignment: `interests` “visual arts” → “visual arts” (all_tokens, tokens arts, visual); actual fact: “Visual Arts”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=23161; element_id=1.B.3.r; date=05/2026; scale_id=OI; value=4.85; occupation 25-1121.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**6. Camera Operators, Television, Video, and Film (27-4031.00)** — A=2, P=0 (matching points only).

- interest_alignment: `interests` “visual arts” → “visual arts” (all_tokens, tokens arts, visual); actual fact: “Visual Arts”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=29229; element_id=1.B.3.r; date=05/2026; scale_id=OI; value=4.94; occupation 27-4031.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**7. Commercial and Industrial Designers (27-1021.00)** — A=2, P=0 (matching points only).

- interest_alignment: `interests` “visual arts” → “visual arts” (all_tokens, tokens arts, visual); actual fact: “Visual Arts”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=26441; element_id=1.B.3.r; date=05/2026; scale_id=OI; value=5.29; occupation 27-1021.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**8. Craft Artists (27-1012.00)** — A=2, P=0 (matching points only).

- interest_alignment: `interests` “visual arts” → “visual arts” (all_tokens, tokens arts, visual); actual fact: “Visual Arts”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=26195; element_id=1.B.3.r; date=05/2026; scale_id=OI; value=5.47; occupation 27-1012.00]; contribution 2.
- No preparation match; not evidence of absent skills.

</details>


<details>
<summary>After v2: actual reasons and notices</summary>


**1. Fine Artists, Including Painters, Sculptors, and Illustrators (27-1013.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “visual arts” → “visual arts” (all_tokens, tokens arts, visual); actual fact: “Visual Arts”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=26277; element_id=1.B.3.r; date=05/2026; scale_id=OI; value=7.0; occupation 27-1013.00]; contribution 2.
- interest_alignment: `interests` “illustration” → “illustration” (all_tokens, tokens illustration); actual fact: “Fine Artists, Including Painters, Sculptors, and Illustrators”. [title; Occupation Data.txt; occupation 27-1013.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**2. Architects, Except Landscape and Naval (17-1011.00)** — A=2, P=0 (matching points only).

- interest_alignment: `interests` “visual arts” → “visual arts” (all_tokens, tokens arts, visual); actual fact: “Visual Arts”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=10369; element_id=1.B.3.r; date=05/2026; scale_id=OI; value=4.26; occupation 17-1011.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**3. Art Directors (27-1011.00)** — A=2, P=0 (matching points only).

- interest_alignment: `interests` “visual arts” → “visual arts” (all_tokens, tokens arts, visual); actual fact: “Visual Arts”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=26113; element_id=1.B.3.r; date=05/2026; scale_id=OI; value=6.69; occupation 27-1011.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**4. Art Therapists (29-1129.01)** — A=2, P=0 (matching points only).

- interest_alignment: `interests` “visual arts” → “visual arts” (all_tokens, tokens arts, visual); actual fact: “Visual Arts”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=30951; element_id=1.B.3.r; date=05/2026; scale_id=OI; value=4.76; occupation 29-1129.01]; contribution 2.
- No preparation match; not evidence of absent skills.

**5. Art, Drama, and Music Teachers, Postsecondary (25-1121.00)** — A=2, P=0 (matching points only).

- interest_alignment: `interests` “visual arts” → “visual arts” (all_tokens, tokens arts, visual); actual fact: “Visual Arts”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=23161; element_id=1.B.3.r; date=05/2026; scale_id=OI; value=4.85; occupation 25-1121.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**6. Camera Operators, Television, Video, and Film (27-4031.00)** — A=2, P=0 (matching points only).

- interest_alignment: `interests` “visual arts” → “visual arts” (all_tokens, tokens arts, visual); actual fact: “Visual Arts”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=29229; element_id=1.B.3.r; date=05/2026; scale_id=OI; value=4.94; occupation 27-4031.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**7. Commercial and Industrial Designers (27-1021.00)** — A=2, P=0 (matching points only).

- interest_alignment: `interests` “visual arts” → “visual arts” (all_tokens, tokens arts, visual); actual fact: “Visual Arts”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=26441; element_id=1.B.3.r; date=05/2026; scale_id=OI; value=5.29; occupation 27-1021.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**8. Craft Artists (27-1012.00)** — A=2, P=0 (matching points only).

- interest_alignment: `interests` “visual arts” → “visual arts” (all_tokens, tokens arts, visual); actual fact: “Visual Arts”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=26195; element_id=1.B.3.r; date=05/2026; scale_id=OI; value=5.47; occupation 27-1012.00]; contribution 2.
- No preparation match; not evidence of absent skills.

</details>

## agriculture

Agriculture undergraduate with an explicitly absent skill.

```json
{"education": {"level": "Undergraduate", "field_of_study": "Agriculture"}, "interests": ["agriculture", "plants"], "skills": [{"name": "Writing", "possession": "does_not_have_skill"}]}
```

**Review:** Fixed clear noisy tail: Biomass Plant Technicians and Biomass Power Plant Managers leave top eight after dictionary definitions cease contributing. Replaced by crop/forest roles. Equipment operator and farmworker roles are related exploration, not undergraduate-specific entry pathways.

| Version | Status | Matched occupation count before family selection | Returned |
| --- | --- | ---: | ---: |
| Before v1 | ready | 571 | 8 |
| After v2 | ready | 50 | 8 |

| Rank | Before | After |
| ---: | --- | --- |
| 1 | Agricultural Technicians (19-4012.00) | Agricultural Technicians (19-4012.00) |
| 2 | Soil and Plant Scientists (19-1013.00) | Soil and Plant Scientists (19-1013.00) |
| 3 | Conservation Scientists (19-1031.00) | Conservation Scientists (19-1031.00) |
| 4 | Agricultural Engineers (17-2021.00) | Farmworkers and Laborers, Crop, Nursery, and Greenhouse (45-2092.00) |
| 5 | Agricultural Equipment Operators (45-2091.00) | Forest and Conservation Workers (45-4011.00) |
| 6 | Agricultural Inspectors (45-2011.00) | Agricultural Engineers (17-2021.00) |
| 7 | Biomass Plant Technicians (51-8013.03) | Agricultural Equipment Operators (45-2091.00) |
| 8 | Biomass Power Plant Managers (11-3051.04) | Agricultural Inspectors (45-2011.00) |

<details>
<summary>Before v1: actual reasons and notices</summary>

- Notice: `skills` “Writing”: `reported_absence`.
- Notice: `interests` “agriculture”: `broad_match`.

**1. Agricultural Technicians (19-4012.00)** — A=7, P=0 (matching points only).

- interest_alignment: `interests` “agriculture” → “agriculture” (all_tokens, tokens agriculture); actual fact: “Agricultural Technicians”. [title; Occupation Data.txt; occupation 19-4012.00]; contribution 4.
- interest_alignment: `interests` “plants” → “plants” (all_tokens, tokens plant); actual fact: “Work with agricultural scientists in plant, fiber, and animal research, or assist with animal breeding and nutrition. Set up or maintain laboratory equipment and collect samples from crops or animals. Prepare specimens or record data to assist scientists in biology or related life science experiments. Conduct tests and experiments to improve yield and quality of crops or to increase the resistance of plants and animals to disease or insects.”. [description; Occupation Data.txt; occupation 19-4012.00]; contribution 3.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=4706; element_id=2.A.1.c; date=08/2024; scale_id=IM; value=3.12; occupation 19-4012.00]; contribution 0.
- No preparation match; not evidence of absent skills.

**2. Soil and Plant Scientists (19-1013.00)** — A=7, P=0 (matching points only).

- interest_alignment: `interests` “agriculture” → “agriculture” (all_tokens, tokens agriculture); actual fact: “Conduct research in breeding, physiology, production, yield, and management of crops and agricultural plants or trees, shrubs, and nursery stock, their growth in soils, and control of pests; or study the chemical, physical, biological, and mineralogical composition of soils as they relate to plant or crop growth. May classify and map soils and investigate effects of alternative practices on soil and crop productivity.”. [description; Occupation Data.txt; occupation 19-1013.00]; contribution 3.
- interest_alignment: `interests` “plants” → “plants” (all_tokens, tokens plant); actual fact: “Soil and Plant Scientists”. [title; Occupation Data.txt; occupation 19-1013.00]; contribution 4.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=3886; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=3.88; occupation 19-1013.00]; contribution 0.
- No preparation match; not evidence of absent skills.

**3. Conservation Scientists (19-1031.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “agriculture” → “agriculture” (all_tokens, tokens agriculture); actual fact: “Manage, improve, and protect natural resources to maximize their use without damaging the environment. May conduct soil surveys and develop plans to eliminate soil erosion or to protect rangelands. May instruct farmers, agricultural production managers, or ranchers in best ways to use crop rotation, contour plowing, or terracing to conserve soil and water; in the number and kind of livestock and forage plants best suited to particular ranges; and in range and farm improvements, such as fencing and reservoirs for stock watering.”. [description; Occupation Data.txt; occupation 19-1031.00]; contribution 3.
- interest_alignment: `interests` “plants” → “plants” (all_tokens, tokens plant); actual fact: “Manage, improve, and protect natural resources to maximize their use without damaging the environment. May conduct soil surveys and develop plans to eliminate soil erosion or to protect rangelands. May instruct farmers, agricultural production managers, or ranchers in best ways to use crop rotation, contour plowing, or terracing to conserve soil and water; in the number and kind of livestock and forage plants best suited to particular ranges; and in range and farm improvements, such as fencing and reservoirs for stock watering.”. [description; Occupation Data.txt; occupation 19-1031.00]; contribution 3.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=4046; element_id=2.A.1.c; date=08/2022; scale_id=IM; value=3.5; occupation 19-1031.00]; contribution 0.
- No preparation match; not evidence of absent skills.

**4. Agricultural Engineers (17-2021.00)** — A=5, P=0 (matching points only).

- interest_alignment: `interests` “agriculture” → “agriculture” (all_tokens, tokens agriculture); actual fact: “Agricultural Engineers”. [title; Occupation Data.txt; occupation 17-2021.00]; contribution 4.
- interest_alignment: `interests` “plants” → “plants” (all_tokens, tokens plant); actual fact: “Work involves planting, cultivating, and harvesting crops, plants, or trees, or raising farm animals. Work can also involve preparing plant and animal products for distribution to consumers, or protecting natural resources to maximize their use in farming.”. [specific_interest_areas.description; Specific Interest Areas.txt; source_row=10837; element_id=1.B.3.f; date=05/2026; scale_id=OI; value=5.31; occupation 17-2021.00]; contribution 1.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=2866; element_id=2.A.1.c; date=08/2024; scale_id=IM; value=4.0; occupation 17-2021.00]; contribution 0.
- No preparation match; not evidence of absent skills.

**5. Agricultural Equipment Operators (45-2091.00)** — A=5, P=0 (matching points only).

- interest_alignment: `interests` “agriculture” → “agriculture” (all_tokens, tokens agriculture); actual fact: “Agricultural Equipment Operators”. [title; Occupation Data.txt; occupation 45-2091.00]; contribution 4.
- interest_alignment: `interests` “plants” → “plants” (all_tokens, tokens plant); actual fact: “Work involves planting, cultivating, and harvesting crops, plants, or trees, or raising farm animals. Work can also involve preparing plant and animal products for distribution to consumers, or protecting natural resources to maximize their use in farming.”. [specific_interest_areas.description; Specific Interest Areas.txt; source_row=51099; element_id=1.B.3.f; date=05/2026; scale_id=OI; value=6.31; occupation 45-2091.00]; contribution 1.
- No preparation match; not evidence of absent skills.

**6. Agricultural Inspectors (45-2011.00)** — A=5, P=0 (matching points only).

- interest_alignment: `interests` “agriculture” → “agriculture” (all_tokens, tokens agriculture); actual fact: “Agricultural Inspectors”. [title; Occupation Data.txt; occupation 45-2011.00]; contribution 4.
- interest_alignment: `interests` “plants” → “plants” (all_tokens, tokens plant); actual fact: “Work involves planting, cultivating, and harvesting crops, plants, or trees, or raising farm animals. Work can also involve preparing plant and animal products for distribution to consumers, or protecting natural resources to maximize their use in farming.”. [specific_interest_areas.description; Specific Interest Areas.txt; source_row=50853; element_id=1.B.3.f; date=05/2026; scale_id=OI; value=4.24; occupation 45-2011.00]; contribution 1.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=12606; element_id=2.A.1.c; date=07/2013; scale_id=IM; value=3.12; occupation 45-2011.00]; contribution 0.
- No preparation match; not evidence of absent skills.

**7. Biomass Plant Technicians (51-8013.03)** — A=5, P=0 (matching points only).

- interest_alignment: `interests` “agriculture” → “agriculture” (all_tokens, tokens agriculture); actual fact: “Work involves designing, building, or repairing of equipment, materials, or structures, engaging in physical activity, or working outdoors. Realistic occupations are often associated with engineering, mechanics and electronics, construction, woodworking, transportation, machine operation, agriculture, animal services, physical or manual labor, athletics, or protective services.”. [career_interest_types.description; Career Interest Types.txt; source_row=7472; element_id=1.B.1.a; date=11/2023; scale_id=OI; value=6.97; occupation 51-8013.03]; contribution 1.
- interest_alignment: `interests` “plants” → “plants” (all_tokens, tokens plant); actual fact: “Biomass Plant Technicians”. [title; Occupation Data.txt; occupation 51-8013.03]; contribution 4.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=16366; element_id=2.A.1.c; date=08/2020; scale_id=IM; value=3.0; occupation 51-8013.03]; contribution 0.
- No preparation match; not evidence of absent skills.

**8. Biomass Power Plant Managers (11-3051.04)** — A=5, P=0 (matching points only).

- interest_alignment: `interests` “agriculture” → “agriculture” (all_tokens, tokens agriculture); actual fact: “Work involves designing, building, or repairing of equipment, materials, or structures, engaging in physical activity, or working outdoors. Realistic occupations are often associated with engineering, mechanics and electronics, construction, woodworking, transportation, machine operation, agriculture, animal services, physical or manual labor, athletics, or protective services.”. [career_interest_types.description; Career Interest Types.txt; source_row=182; element_id=1.B.1.a; date=11/2023; scale_id=OI; value=5.12; occupation 11-3051.04]; contribution 1.
- interest_alignment: `interests` “plants” → “plants” (all_tokens, tokens plant); actual fact: “Biomass Power Plant Managers”. [title; Occupation Data.txt; occupation 11-3051.04]; contribution 4.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=386; element_id=2.A.1.c; date=08/2020; scale_id=IM; value=3.12; occupation 11-3051.04]; contribution 0.
- No preparation match; not evidence of absent skills.

</details>


<details>
<summary>After v2: actual reasons and notices</summary>

- Notice: `skills` “Writing”: `reported_absence`.

**1. Agricultural Technicians (19-4012.00)** — A=7, P=0 (matching points only).

- interest_alignment: `interests` “agriculture” → “agriculture” (all_tokens, tokens agriculture); actual fact: “Agricultural Technicians”. [title; Occupation Data.txt; occupation 19-4012.00]; contribution 4.
- interest_alignment: `interests` “plants” → “plants” (all_tokens, tokens plant); actual fact: “Work with agricultural scientists in plant, fiber, and animal research, or assist with animal breeding and nutrition. Set up or maintain laboratory equipment and collect samples from crops or animals. Prepare specimens or record data to assist scientists in biology or related life science experiments. Conduct tests and experiments to improve yield and quality of crops or to increase the resistance of plants and animals to disease or insects.”. [description; Occupation Data.txt; occupation 19-4012.00]; contribution 3.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=4706; element_id=2.A.1.c; date=08/2024; scale_id=IM; value=3.12; occupation 19-4012.00]; contribution 0.
- No preparation match; not evidence of absent skills.

**2. Soil and Plant Scientists (19-1013.00)** — A=7, P=0 (matching points only).

- interest_alignment: `interests` “agriculture” → “agriculture” (all_tokens, tokens agriculture); actual fact: “Conduct research in breeding, physiology, production, yield, and management of crops and agricultural plants or trees, shrubs, and nursery stock, their growth in soils, and control of pests; or study the chemical, physical, biological, and mineralogical composition of soils as they relate to plant or crop growth. May classify and map soils and investigate effects of alternative practices on soil and crop productivity.”. [description; Occupation Data.txt; occupation 19-1013.00]; contribution 3.
- interest_alignment: `interests` “plants” → “plants” (all_tokens, tokens plant); actual fact: “Soil and Plant Scientists”. [title; Occupation Data.txt; occupation 19-1013.00]; contribution 4.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=3886; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=3.88; occupation 19-1013.00]; contribution 0.
- No preparation match; not evidence of absent skills.

**3. Conservation Scientists (19-1031.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “agriculture” → “agriculture” (all_tokens, tokens agriculture); actual fact: “Manage, improve, and protect natural resources to maximize their use without damaging the environment. May conduct soil surveys and develop plans to eliminate soil erosion or to protect rangelands. May instruct farmers, agricultural production managers, or ranchers in best ways to use crop rotation, contour plowing, or terracing to conserve soil and water; in the number and kind of livestock and forage plants best suited to particular ranges; and in range and farm improvements, such as fencing and reservoirs for stock watering.”. [description; Occupation Data.txt; occupation 19-1031.00]; contribution 3.
- interest_alignment: `interests` “plants” → “plants” (all_tokens, tokens plant); actual fact: “Manage, improve, and protect natural resources to maximize their use without damaging the environment. May conduct soil surveys and develop plans to eliminate soil erosion or to protect rangelands. May instruct farmers, agricultural production managers, or ranchers in best ways to use crop rotation, contour plowing, or terracing to conserve soil and water; in the number and kind of livestock and forage plants best suited to particular ranges; and in range and farm improvements, such as fencing and reservoirs for stock watering.”. [description; Occupation Data.txt; occupation 19-1031.00]; contribution 3.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=4046; element_id=2.A.1.c; date=08/2022; scale_id=IM; value=3.5; occupation 19-1031.00]; contribution 0.
- No preparation match; not evidence of absent skills.

**4. Farmworkers and Laborers, Crop, Nursery, and Greenhouse (45-2092.00)** — A=5, P=0 (matching points only).

- interest_alignment: `interests` “agriculture” → “agriculture” (all_tokens, tokens agriculture); actual fact: “Agriculture”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=51181; element_id=1.B.3.f; date=05/2026; scale_id=OI; value=7.0; occupation 45-2092.00]; contribution 2.
- interest_alignment: `interests` “plants” → “plants” (all_tokens, tokens plant); actual fact: “Manually plant, cultivate, and harvest vegetables, fruits, nuts, horticultural specialties, and field crops. Use hand tools, such as shovels, trowels, hoes, tampers, pruning hooks, shears, and knives. Duties may include tilling soil and applying fertilizers; transplanting, weeding, thinning, or pruning crops; applying pesticides; or cleaning, grading, sorting, packing, and loading harvested products. May construct trellises, repair fences and farm buildings, or participate in irrigation activities.”. [description; Occupation Data.txt; occupation 45-2092.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**5. Forest and Conservation Workers (45-4011.00)** — A=5, P=0 (matching points only).

- interest_alignment: `interests` “agriculture” → “agriculture” (all_tokens, tokens agriculture); actual fact: “Agriculture”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=51427; element_id=1.B.3.f; date=05/2026; scale_id=OI; value=4.38; occupation 45-4011.00]; contribution 2.
- interest_alignment: `interests` “plants” → “plants” (all_tokens, tokens plant); actual fact: “Under supervision, perform manual labor necessary to develop, maintain, or protect areas such as forests, forested areas, woodlands, wetlands, and rangelands through such activities as raising and transporting seedlings; combating insects, pests, and diseases harmful to plant life; and building structures to control water, erosion, and leaching of soil. Includes forester aides, seedling pullers, tree planters, and gatherers of nontimber forestry products such as pine straw.”. [description; Occupation Data.txt; occupation 45-4011.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**6. Agricultural Engineers (17-2021.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “agriculture” → “agriculture” (all_tokens, tokens agriculture); actual fact: “Agricultural Engineers”. [title; Occupation Data.txt; occupation 17-2021.00]; contribution 4.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=2866; element_id=2.A.1.c; date=08/2024; scale_id=IM; value=4.0; occupation 17-2021.00]; contribution 0.
- No preparation match; not evidence of absent skills.

**7. Agricultural Equipment Operators (45-2091.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “agriculture” → “agriculture” (all_tokens, tokens agriculture); actual fact: “Agricultural Equipment Operators”. [title; Occupation Data.txt; occupation 45-2091.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**8. Agricultural Inspectors (45-2011.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “agriculture” → “agriculture” (all_tokens, tokens agriculture); actual fact: “Agricultural Inspectors”. [title; Occupation Data.txt; occupation 45-2011.00]; contribution 4.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=12606; element_id=2.A.1.c; date=07/2013; scale_id=IM; value=3.12; occupation 45-2011.00]; contribution 0.
- No preparation match; not evidence of absent skills.

</details>

## health

Nursing undergraduate, study exposure and self-reported skill.

```json
{"education": {"level": "Undergraduate", "field_of_study": "Nursing"}, "interests": ["nursing"], "subjects": ["biology"], "skills": [{"name": "Writing", "possession": "has_skill"}]}
```

**Review:** Repeated 29-1141 nurse specializations collapse to Registered Nurses when equally scored. Distinct nursing roles remain, including advanced/licensed occupations. Writing matches named skill, not title/interest prose. No claim of clinical readiness. Alphabetical ties still place licensed/practical roles before Registered Nurses.

| Version | Status | Matched occupation count before family selection | Returned |
| --- | --- | ---: | ---: |
| Before v1 | ready | 719 | 8 |
| After v2 | ready | 596 | 8 |

| Rank | Before | After |
| ---: | --- | --- |
| 1 | Nurse Practitioners (29-1171.00) | Licensed Practical and Licensed Vocational Nurses (29-2061.00) |
| 2 | Nursing Instructors and Teachers, Postsecondary (25-1072.00) | Nurse Anesthetists (29-1151.00) |
| 3 | Acute Care Nurses (29-1141.01) | Nurse Midwives (29-1161.00) |
| 4 | Advanced Practice Psychiatric Nurses (29-1141.02) | Nurse Practitioners (29-1171.00) |
| 5 | Clinical Nurse Specialists (29-1141.04) | Nursing Instructors and Teachers, Postsecondary (25-1072.00) |
| 6 | Critical Care Nurses (29-1141.03) | Registered Nurses (29-1141.00) |
| 7 | Licensed Practical and Licensed Vocational Nurses (29-2061.00) | Nursing Assistants (31-1131.00) |
| 8 | Nurse Anesthetists (29-1151.00) | Endoscopy Technicians (31-9099.02) |

<details>
<summary>Before v1: actual reasons and notices</summary>

- Notice: `skills` “Writing”: `broad_match`.

**1. Nurse Practitioners (29-1171.00)** — A=4, P=3 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nurse Practitioners”. [title; Occupation Data.txt; occupation 29-1171.00]; contribution 4.
- existing_preparation: `subjects` “biology” → “biology” (all_tokens, tokens biology); actual fact: “Work involves studying and researching living organisms through scientific disciplines such as biology, botany, zoology, microbiology, physiology, biochemistry, or zoology.”. [specific_interest_areas.description; Specific Interest Areas.txt; source_row=31759; element_id=1.B.3.l; date=05/2026; scale_id=OI; value=4.27; occupation 29-1171.00]; contribution 1.
- existing_preparation: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=8046; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=4.0; occupation 29-1171.00]; contribution 2.

**2. Nursing Instructors and Teachers, Postsecondary (25-1072.00)** — A=4, P=3 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nursing Instructors and Teachers, Postsecondary”. [title; Occupation Data.txt; occupation 25-1072.00]; contribution 4.
- existing_preparation: `subjects` “biology” → “biology” (all_tokens, tokens biology); actual fact: “Work involves studying and researching living organisms through scientific disciplines such as biology, botany, zoology, microbiology, physiology, biochemistry, or zoology.”. [specific_interest_areas.description; Specific Interest Areas.txt; source_row=22657; element_id=1.B.3.l; date=05/2026; scale_id=OI; value=4.07; occupation 25-1072.00]; contribution 1.
- existing_preparation: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=5846; element_id=2.A.1.c; date=08/2019; scale_id=IM; value=4.0; occupation 25-1072.00]; contribution 2.

**3. Acute Care Nurses (29-1141.01)** — A=4, P=2 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Acute Care Nurses”. [title; Occupation Data.txt; occupation 29-1141.01]; contribution 4.
- existing_preparation: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=7926; element_id=2.A.1.c; date=08/2025; scale_id=IM; value=4.0; occupation 29-1141.01]; contribution 2.

**4. Advanced Practice Psychiatric Nurses (29-1141.02)** — A=4, P=2 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Advanced Practice Psychiatric Nurses”. [title; Occupation Data.txt; occupation 29-1141.02]; contribution 4.
- existing_preparation: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=7946; element_id=2.A.1.c; date=08/2023; scale_id=IM; value=4.0; occupation 29-1141.02]; contribution 2.

**5. Clinical Nurse Specialists (29-1141.04)** — A=4, P=2 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Clinical Nurse Specialists”. [title; Occupation Data.txt; occupation 29-1141.04]; contribution 4.
- existing_preparation: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=7986; element_id=2.A.1.c; date=08/2025; scale_id=IM; value=3.88; occupation 29-1141.04]; contribution 2.

**6. Critical Care Nurses (29-1141.03)** — A=4, P=2 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Critical Care Nurses”. [title; Occupation Data.txt; occupation 29-1141.03]; contribution 4.
- existing_preparation: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=7966; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=3.38; occupation 29-1141.03]; contribution 2.

**7. Licensed Practical and Licensed Vocational Nurses (29-2061.00)** — A=4, P=2 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Licensed Practical and Licensed Vocational Nurses”. [title; Occupation Data.txt; occupation 29-2061.00]; contribution 4.
- existing_preparation: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=8906; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=3.25; occupation 29-2061.00]; contribution 2.

**8. Nurse Anesthetists (29-1151.00)** — A=4, P=2 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nurse Anesthetists”. [title; Occupation Data.txt; occupation 29-1151.00]; contribution 4.
- existing_preparation: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=8006; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=3.38; occupation 29-1151.00]; contribution 2.

</details>


<details>
<summary>After v2: actual reasons and notices</summary>

- Notice: `skills` “Writing”: `broad_match`.

**1. Licensed Practical and Licensed Vocational Nurses (29-2061.00)** — A=4, P=2 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Licensed Practical and Licensed Vocational Nurses”. [title; Occupation Data.txt; occupation 29-2061.00]; contribution 4.
- existing_preparation: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=8906; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=3.25; occupation 29-2061.00]; contribution 2.

**2. Nurse Anesthetists (29-1151.00)** — A=4, P=2 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nurse Anesthetists”. [title; Occupation Data.txt; occupation 29-1151.00]; contribution 4.
- existing_preparation: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=8006; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=3.38; occupation 29-1151.00]; contribution 2.

**3. Nurse Midwives (29-1161.00)** — A=4, P=2 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nurse Midwives”. [title; Occupation Data.txt; occupation 29-1161.00]; contribution 4.
- existing_preparation: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=8026; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=3.88; occupation 29-1161.00]; contribution 2.

**4. Nurse Practitioners (29-1171.00)** — A=4, P=2 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nurse Practitioners”. [title; Occupation Data.txt; occupation 29-1171.00]; contribution 4.
- existing_preparation: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=8046; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=4.0; occupation 29-1171.00]; contribution 2.

**5. Nursing Instructors and Teachers, Postsecondary (25-1072.00)** — A=4, P=2 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nursing Instructors and Teachers, Postsecondary”. [title; Occupation Data.txt; occupation 25-1072.00]; contribution 4.
- existing_preparation: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=5846; element_id=2.A.1.c; date=08/2019; scale_id=IM; value=4.0; occupation 25-1072.00]; contribution 2.

**6. Registered Nurses (29-1141.00)** — A=4, P=2 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Registered Nurses”. [title; Occupation Data.txt; occupation 29-1141.00]; contribution 4.
- existing_preparation: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=7906; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=3.75; occupation 29-1141.00]; contribution 2.

**7. Nursing Assistants (31-1131.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nursing Assistants”. [title; Occupation Data.txt; occupation 31-1131.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**8. Endoscopy Technicians (31-9099.02)** — A=3, P=2 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Maintain a sterile field to provide support for physicians and nurses during endoscopy procedures. Prepare and maintain instruments and equipment. May obtain specimens.”. [description; Occupation Data.txt; occupation 31-9099.02]; contribution 3.
- existing_preparation: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=9506; element_id=2.A.1.c; date=08/2023; scale_id=IM; value=3.12; occupation 31-9099.02]; contribution 2.

</details>

## health_unknown

Same nursing interests but skill unknown.

```json
{"interests": ["nursing"], "subjects": ["biology"], "skills": [{"name": "Writing", "possession": "unknown"}]}
```

**Review:** Unknown Writing has no preparation contribution or penalty. Named subject matches are study exposure only. Repetition reduced; advanced-role/entry limitations remain.

| Version | Status | Matched occupation count before family selection | Returned |
| --- | --- | ---: | ---: |
| Before v1 | ready | 87 | 8 |
| After v2 | ready | 23 | 8 |

| Rank | Before | After |
| ---: | --- | --- |
| 1 | Nurse Practitioners (29-1171.00) | Licensed Practical and Licensed Vocational Nurses (29-2061.00) |
| 2 | Nursing Instructors and Teachers, Postsecondary (25-1072.00) | Nurse Anesthetists (29-1151.00) |
| 3 | Acute Care Nurses (29-1141.01) | Nurse Midwives (29-1161.00) |
| 4 | Advanced Practice Psychiatric Nurses (29-1141.02) | Nurse Practitioners (29-1171.00) |
| 5 | Clinical Nurse Specialists (29-1141.04) | Nursing Assistants (31-1131.00) |
| 6 | Critical Care Nurses (29-1141.03) | Nursing Instructors and Teachers, Postsecondary (25-1072.00) |
| 7 | Licensed Practical and Licensed Vocational Nurses (29-2061.00) | Registered Nurses (29-1141.00) |
| 8 | Nurse Anesthetists (29-1151.00) | Endoscopy Technicians (31-9099.02) |

<details>
<summary>Before v1: actual reasons and notices</summary>

- Notice: `skills` “Writing”: `unknown_skill`.

**1. Nurse Practitioners (29-1171.00)** — A=4, P=1 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nurse Practitioners”. [title; Occupation Data.txt; occupation 29-1171.00]; contribution 4.
- existing_preparation: `subjects` “biology” → “biology” (all_tokens, tokens biology); actual fact: “Work involves studying and researching living organisms through scientific disciplines such as biology, botany, zoology, microbiology, physiology, biochemistry, or zoology.”. [specific_interest_areas.description; Specific Interest Areas.txt; source_row=31759; element_id=1.B.3.l; date=05/2026; scale_id=OI; value=4.27; occupation 29-1171.00]; contribution 1.

**2. Nursing Instructors and Teachers, Postsecondary (25-1072.00)** — A=4, P=1 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nursing Instructors and Teachers, Postsecondary”. [title; Occupation Data.txt; occupation 25-1072.00]; contribution 4.
- existing_preparation: `subjects` “biology” → “biology” (all_tokens, tokens biology); actual fact: “Work involves studying and researching living organisms through scientific disciplines such as biology, botany, zoology, microbiology, physiology, biochemistry, or zoology.”. [specific_interest_areas.description; Specific Interest Areas.txt; source_row=22657; element_id=1.B.3.l; date=05/2026; scale_id=OI; value=4.07; occupation 25-1072.00]; contribution 1.

**3. Acute Care Nurses (29-1141.01)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Acute Care Nurses”. [title; Occupation Data.txt; occupation 29-1141.01]; contribution 4.
- No preparation match; not evidence of absent skills.

**4. Advanced Practice Psychiatric Nurses (29-1141.02)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Advanced Practice Psychiatric Nurses”. [title; Occupation Data.txt; occupation 29-1141.02]; contribution 4.
- No preparation match; not evidence of absent skills.

**5. Clinical Nurse Specialists (29-1141.04)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Clinical Nurse Specialists”. [title; Occupation Data.txt; occupation 29-1141.04]; contribution 4.
- No preparation match; not evidence of absent skills.

**6. Critical Care Nurses (29-1141.03)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Critical Care Nurses”. [title; Occupation Data.txt; occupation 29-1141.03]; contribution 4.
- No preparation match; not evidence of absent skills.

**7. Licensed Practical and Licensed Vocational Nurses (29-2061.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Licensed Practical and Licensed Vocational Nurses”. [title; Occupation Data.txt; occupation 29-2061.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**8. Nurse Anesthetists (29-1151.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nurse Anesthetists”. [title; Occupation Data.txt; occupation 29-1151.00]; contribution 4.
- No preparation match; not evidence of absent skills.

</details>


<details>
<summary>After v2: actual reasons and notices</summary>

- Notice: `skills` “Writing”: `unknown_skill`.

**1. Licensed Practical and Licensed Vocational Nurses (29-2061.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Licensed Practical and Licensed Vocational Nurses”. [title; Occupation Data.txt; occupation 29-2061.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**2. Nurse Anesthetists (29-1151.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nurse Anesthetists”. [title; Occupation Data.txt; occupation 29-1151.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**3. Nurse Midwives (29-1161.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nurse Midwives”. [title; Occupation Data.txt; occupation 29-1161.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**4. Nurse Practitioners (29-1171.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nurse Practitioners”. [title; Occupation Data.txt; occupation 29-1171.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**5. Nursing Assistants (31-1131.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nursing Assistants”. [title; Occupation Data.txt; occupation 31-1131.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**6. Nursing Instructors and Teachers, Postsecondary (25-1072.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nursing Instructors and Teachers, Postsecondary”. [title; Occupation Data.txt; occupation 25-1072.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**7. Registered Nurses (29-1141.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Registered Nurses”. [title; Occupation Data.txt; occupation 29-1141.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**8. Endoscopy Technicians (31-9099.02)** — A=3, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Maintain a sterile field to provide support for physicians and nurses during endoscopy procedures. Prepare and maintain instruments and equipment. May obtain specimens.”. [description; Occupation Data.txt; occupation 31-9099.02]; contribution 3.
- No preparation match; not evidence of absent skills.

</details>

## health_absent

Same nursing interests but skill explicitly absent.

```json
{"interests": ["nursing"], "subjects": ["biology"], "skills": [{"name": "Writing", "possession": "does_not_have_skill"}]}
```

**Review:** Same ordering/factors as health_unknown; Writing absence only reflected separately at zero contribution. No gap inference or exclusion. Qualifications still unavailable.

| Version | Status | Matched occupation count before family selection | Returned |
| --- | --- | ---: | ---: |
| Before v1 | ready | 87 | 8 |
| After v2 | ready | 23 | 8 |

| Rank | Before | After |
| ---: | --- | --- |
| 1 | Nurse Practitioners (29-1171.00) | Licensed Practical and Licensed Vocational Nurses (29-2061.00) |
| 2 | Nursing Instructors and Teachers, Postsecondary (25-1072.00) | Nurse Anesthetists (29-1151.00) |
| 3 | Acute Care Nurses (29-1141.01) | Nurse Midwives (29-1161.00) |
| 4 | Advanced Practice Psychiatric Nurses (29-1141.02) | Nurse Practitioners (29-1171.00) |
| 5 | Clinical Nurse Specialists (29-1141.04) | Nursing Assistants (31-1131.00) |
| 6 | Critical Care Nurses (29-1141.03) | Nursing Instructors and Teachers, Postsecondary (25-1072.00) |
| 7 | Licensed Practical and Licensed Vocational Nurses (29-2061.00) | Registered Nurses (29-1141.00) |
| 8 | Nurse Anesthetists (29-1151.00) | Endoscopy Technicians (31-9099.02) |

<details>
<summary>Before v1: actual reasons and notices</summary>

- Notice: `skills` “Writing”: `reported_absence`.

**1. Nurse Practitioners (29-1171.00)** — A=4, P=1 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nurse Practitioners”. [title; Occupation Data.txt; occupation 29-1171.00]; contribution 4.
- existing_preparation: `subjects` “biology” → “biology” (all_tokens, tokens biology); actual fact: “Work involves studying and researching living organisms through scientific disciplines such as biology, botany, zoology, microbiology, physiology, biochemistry, or zoology.”. [specific_interest_areas.description; Specific Interest Areas.txt; source_row=31759; element_id=1.B.3.l; date=05/2026; scale_id=OI; value=4.27; occupation 29-1171.00]; contribution 1.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=8046; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=4.0; occupation 29-1171.00]; contribution 0.

**2. Nursing Instructors and Teachers, Postsecondary (25-1072.00)** — A=4, P=1 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nursing Instructors and Teachers, Postsecondary”. [title; Occupation Data.txt; occupation 25-1072.00]; contribution 4.
- existing_preparation: `subjects` “biology” → “biology” (all_tokens, tokens biology); actual fact: “Work involves studying and researching living organisms through scientific disciplines such as biology, botany, zoology, microbiology, physiology, biochemistry, or zoology.”. [specific_interest_areas.description; Specific Interest Areas.txt; source_row=22657; element_id=1.B.3.l; date=05/2026; scale_id=OI; value=4.07; occupation 25-1072.00]; contribution 1.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=5846; element_id=2.A.1.c; date=08/2019; scale_id=IM; value=4.0; occupation 25-1072.00]; contribution 0.

**3. Acute Care Nurses (29-1141.01)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Acute Care Nurses”. [title; Occupation Data.txt; occupation 29-1141.01]; contribution 4.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=7926; element_id=2.A.1.c; date=08/2025; scale_id=IM; value=4.0; occupation 29-1141.01]; contribution 0.
- No preparation match; not evidence of absent skills.

**4. Advanced Practice Psychiatric Nurses (29-1141.02)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Advanced Practice Psychiatric Nurses”. [title; Occupation Data.txt; occupation 29-1141.02]; contribution 4.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=7946; element_id=2.A.1.c; date=08/2023; scale_id=IM; value=4.0; occupation 29-1141.02]; contribution 0.
- No preparation match; not evidence of absent skills.

**5. Clinical Nurse Specialists (29-1141.04)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Clinical Nurse Specialists”. [title; Occupation Data.txt; occupation 29-1141.04]; contribution 4.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=7986; element_id=2.A.1.c; date=08/2025; scale_id=IM; value=3.88; occupation 29-1141.04]; contribution 0.
- No preparation match; not evidence of absent skills.

**6. Critical Care Nurses (29-1141.03)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Critical Care Nurses”. [title; Occupation Data.txt; occupation 29-1141.03]; contribution 4.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=7966; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=3.38; occupation 29-1141.03]; contribution 0.
- No preparation match; not evidence of absent skills.

**7. Licensed Practical and Licensed Vocational Nurses (29-2061.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Licensed Practical and Licensed Vocational Nurses”. [title; Occupation Data.txt; occupation 29-2061.00]; contribution 4.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=8906; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=3.25; occupation 29-2061.00]; contribution 0.
- No preparation match; not evidence of absent skills.

**8. Nurse Anesthetists (29-1151.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nurse Anesthetists”. [title; Occupation Data.txt; occupation 29-1151.00]; contribution 4.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=8006; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=3.38; occupation 29-1151.00]; contribution 0.
- No preparation match; not evidence of absent skills.

</details>


<details>
<summary>After v2: actual reasons and notices</summary>

- Notice: `skills` “Writing”: `reported_absence`.

**1. Licensed Practical and Licensed Vocational Nurses (29-2061.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Licensed Practical and Licensed Vocational Nurses”. [title; Occupation Data.txt; occupation 29-2061.00]; contribution 4.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=8906; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=3.25; occupation 29-2061.00]; contribution 0.
- No preparation match; not evidence of absent skills.

**2. Nurse Anesthetists (29-1151.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nurse Anesthetists”. [title; Occupation Data.txt; occupation 29-1151.00]; contribution 4.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=8006; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=3.38; occupation 29-1151.00]; contribution 0.
- No preparation match; not evidence of absent skills.

**3. Nurse Midwives (29-1161.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nurse Midwives”. [title; Occupation Data.txt; occupation 29-1161.00]; contribution 4.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=8026; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=3.88; occupation 29-1161.00]; contribution 0.
- No preparation match; not evidence of absent skills.

**4. Nurse Practitioners (29-1171.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nurse Practitioners”. [title; Occupation Data.txt; occupation 29-1171.00]; contribution 4.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=8046; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=4.0; occupation 29-1171.00]; contribution 0.
- No preparation match; not evidence of absent skills.

**5. Nursing Assistants (31-1131.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nursing Assistants”. [title; Occupation Data.txt; occupation 31-1131.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**6. Nursing Instructors and Teachers, Postsecondary (25-1072.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Nursing Instructors and Teachers, Postsecondary”. [title; Occupation Data.txt; occupation 25-1072.00]; contribution 4.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=5846; element_id=2.A.1.c; date=08/2019; scale_id=IM; value=4.0; occupation 25-1072.00]; contribution 0.
- No preparation match; not evidence of absent skills.

**7. Registered Nurses (29-1141.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Registered Nurses”. [title; Occupation Data.txt; occupation 29-1141.00]; contribution 4.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=7906; element_id=2.A.1.c; date=08/2021; scale_id=IM; value=3.75; occupation 29-1141.00]; contribution 0.
- No preparation match; not evidence of absent skills.

**8. Endoscopy Technicians (31-9099.02)** — A=3, P=0 (matching points only).

- interest_alignment: `interests` “nursing” → “nursing” (all_tokens, tokens nurse); actual fact: “Maintain a sterile field to provide support for physicians and nurses during endoscopy procedures. Prepare and maintain instruments and equipment. May obtain specimens.”. [description; Occupation Data.txt; occupation 31-9099.02]; contribution 3.
- reported_absence_context: `skills` “Writing” → “Writing” (all_tokens, tokens writing); actual fact: “Writing”. [essential_skills.name; Essential Skills.txt; source_row=9506; element_id=2.A.1.c; date=08/2023; scale_id=IM; value=3.12; occupation 31-9099.02]; contribution 0.
- No preparation match; not evidence of absent skills.

</details>

## law

Law undergraduate exploring legal work.

```json
{"education": {"level": "Undergraduate", "field_of_study": "Law"}, "interests": ["law", "legal"], "preferred_activities": ["debate"]}
```

**Review:** Judicial Law Clerks/Lawyers/Paralegals are on-topic; Title Examiners and police are adjacent rather than direct legal-practice goals. Debate has no supported positive match; no reason invented. Judges and postsecondary teaching are not entry-level guarantees.

| Version | Status | Matched occupation count before family selection | Returned |
| --- | --- | ---: | ---: |
| Before v1 | ready | 215 | 8 |
| After v2 | ready | 35 | 8 |

| Rank | Before | After |
| ---: | --- | --- |
| 1 | Judicial Law Clerks (23-1012.00) | Judicial Law Clerks (23-1012.00) |
| 2 | Lawyers (23-1011.00) | Lawyers (23-1011.00) |
| 3 | Legal Secretaries and Administrative Assistants (43-6012.00) | Legal Secretaries and Administrative Assistants (43-6012.00) |
| 4 | Paralegals and Legal Assistants (23-2011.00) | Paralegals and Legal Assistants (23-2011.00) |
| 5 | Title Examiners, Abstractors, and Searchers (23-2093.00) | Title Examiners, Abstractors, and Searchers (23-2093.00) |
| 6 | Administrative Law Judges, Adjudicators, and Hearing Officers (23-1021.00) | Police and Sheriff's Patrol Officers (33-3051.00) |
| 7 | Criminal Justice and Law Enforcement Teachers, Postsecondary (25-1111.00) | Administrative Law Judges, Adjudicators, and Hearing Officers (23-1021.00) |
| 8 | Law Teachers, Postsecondary (25-1112.00) | Criminal Justice and Law Enforcement Teachers, Postsecondary (25-1111.00) |

<details>
<summary>Before v1: actual reasons and notices</summary>

- Notice: `preferred_activities` “debate”: `no_supported_match`.

**1. Judicial Law Clerks (23-1012.00)** — A=7, P=0 (matching points only).

- interest_alignment: `interests` “law” → “law” (all_tokens, tokens law); actual fact: “Judicial Law Clerks”. [title; Occupation Data.txt; occupation 23-1012.00]; contribution 4.
- interest_alignment: `interests` “legal” → “legal” (all_tokens, tokens legal); actual fact: “Assist judges in court or by conducting research or preparing legal documents.”. [description; Occupation Data.txt; occupation 23-1012.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**2. Lawyers (23-1011.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “law” → “law” (all_tokens, tokens law); actual fact: “Represent clients in criminal and civil litigation and other legal proceedings, draw up legal documents, or manage or advise clients on legal transactions. May specialize in a single area or may practice broadly in many areas of law.”. [description; Occupation Data.txt; occupation 23-1011.00]; contribution 3.
- interest_alignment: `interests` “legal” → “legal” (all_tokens, tokens legal); actual fact: “Represent clients in criminal and civil litigation and other legal proceedings, draw up legal documents, or manage or advise clients on legal transactions. May specialize in a single area or may practice broadly in many areas of law.”. [description; Occupation Data.txt; occupation 23-1011.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**3. Legal Secretaries and Administrative Assistants (43-6012.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “law” → “law” (all_tokens, tokens law); actual fact: “Law”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=49857; element_id=1.B.3.ao; date=05/2026; scale_id=OI; value=5.05; occupation 43-6012.00]; contribution 2.
- interest_alignment: `interests` “legal” → “legal” (all_tokens, tokens legal); actual fact: “Legal Secretaries and Administrative Assistants”. [title; Occupation Data.txt; occupation 43-6012.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**4. Paralegals and Legal Assistants (23-2011.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “law” → “law” (all_tokens, tokens law); actual fact: “Law”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=20911; element_id=1.B.3.ao; date=05/2026; scale_id=OI; value=6.66; occupation 23-2011.00]; contribution 2.
- interest_alignment: `interests` “legal” → “legal” (all_tokens, tokens legal); actual fact: “Paralegals and Legal Assistants”. [title; Occupation Data.txt; occupation 23-2011.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**5. Title Examiners, Abstractors, and Searchers (23-2093.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “law” → “law” (all_tokens, tokens law); actual fact: “Search real estate records, examine titles, or summarize pertinent legal or insurance documents or details for a variety of purposes. May compile lists of mortgages, contracts, and other instruments pertaining to titles by searching public and private records for law firms, real estate agencies, or title insurance companies.”. [description; Occupation Data.txt; occupation 23-2093.00]; contribution 3.
- interest_alignment: `interests` “legal” → “legal” (all_tokens, tokens legal); actual fact: “Search real estate records, examine titles, or summarize pertinent legal or insurance documents or details for a variety of purposes. May compile lists of mortgages, contracts, and other instruments pertaining to titles by searching public and private records for law firms, real estate agencies, or title insurance companies.”. [description; Occupation Data.txt; occupation 23-2093.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**6. Administrative Law Judges, Adjudicators, and Hearing Officers (23-1021.00)** — A=5, P=0 (matching points only).

- interest_alignment: `interests` “law” → “law” (all_tokens, tokens law); actual fact: “Administrative Law Judges, Adjudicators, and Hearing Officers”. [title; Occupation Data.txt; occupation 23-1021.00]; contribution 4.
- interest_alignment: `interests` “legal” → “legal” (all_tokens, tokens legal); actual fact: “Work involves managing, negotiating, marketing, or selling, typically in a business setting, or leading or advising people in political and legal situations. Enterprising occupations are often associated with business initiatives, sales, marketing/advertising, finance, management/administration, professional advising, public speaking, politics, or law.”. [career_interest_types.description; Career Interest Types.txt; source_row=2454; element_id=1.B.1.e; date=02/2026; scale_id=OI; value=5.11; occupation 23-1021.00]; contribution 1.
- No preparation match; not evidence of absent skills.

**7. Criminal Justice and Law Enforcement Teachers, Postsecondary (25-1111.00)** — A=5, P=0 (matching points only).

- interest_alignment: `interests` “law” → “law” (all_tokens, tokens law); actual fact: “Criminal Justice and Law Enforcement Teachers, Postsecondary”. [title; Occupation Data.txt; occupation 25-1111.00]; contribution 4.
- interest_alignment: `interests` “legal” → “legal” (all_tokens, tokens legal); actual fact: “Work involves studying and applying legal knowledge.”. [specific_interest_areas.description; Specific Interest Areas.txt; source_row=22961; element_id=1.B.3.ao; date=05/2026; scale_id=OI; value=4.87; occupation 25-1111.00]; contribution 1.
- No preparation match; not evidence of absent skills.

**8. Law Teachers, Postsecondary (25-1112.00)** — A=5, P=0 (matching points only).

- interest_alignment: `interests` “law” → “law” (all_tokens, tokens law); actual fact: “Law Teachers, Postsecondary”. [title; Occupation Data.txt; occupation 25-1112.00]; contribution 4.
- interest_alignment: `interests` “legal” → “legal” (all_tokens, tokens legal); actual fact: “Work involves studying and applying legal knowledge.”. [specific_interest_areas.description; Specific Interest Areas.txt; source_row=23043; element_id=1.B.3.ao; date=05/2026; scale_id=OI; value=6.2; occupation 25-1112.00]; contribution 1.
- No preparation match; not evidence of absent skills.

</details>


<details>
<summary>After v2: actual reasons and notices</summary>

- Notice: `preferred_activities` “debate”: `no_supported_match`.

**1. Judicial Law Clerks (23-1012.00)** — A=7, P=0 (matching points only).

- interest_alignment: `interests` “law” → “law” (all_tokens, tokens law); actual fact: “Judicial Law Clerks”. [title; Occupation Data.txt; occupation 23-1012.00]; contribution 4.
- interest_alignment: `interests` “legal” → “legal” (all_tokens, tokens legal); actual fact: “Assist judges in court or by conducting research or preparing legal documents.”. [description; Occupation Data.txt; occupation 23-1012.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**2. Lawyers (23-1011.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “law” → “law” (all_tokens, tokens law); actual fact: “Represent clients in criminal and civil litigation and other legal proceedings, draw up legal documents, or manage or advise clients on legal transactions. May specialize in a single area or may practice broadly in many areas of law.”. [description; Occupation Data.txt; occupation 23-1011.00]; contribution 3.
- interest_alignment: `interests` “legal” → “legal” (all_tokens, tokens legal); actual fact: “Represent clients in criminal and civil litigation and other legal proceedings, draw up legal documents, or manage or advise clients on legal transactions. May specialize in a single area or may practice broadly in many areas of law.”. [description; Occupation Data.txt; occupation 23-1011.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**3. Legal Secretaries and Administrative Assistants (43-6012.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “law” → “law” (all_tokens, tokens law); actual fact: “Law”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=49857; element_id=1.B.3.ao; date=05/2026; scale_id=OI; value=5.05; occupation 43-6012.00]; contribution 2.
- interest_alignment: `interests` “legal” → “legal” (all_tokens, tokens legal); actual fact: “Legal Secretaries and Administrative Assistants”. [title; Occupation Data.txt; occupation 43-6012.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**4. Paralegals and Legal Assistants (23-2011.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “law” → “law” (all_tokens, tokens law); actual fact: “Law”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=20911; element_id=1.B.3.ao; date=05/2026; scale_id=OI; value=6.66; occupation 23-2011.00]; contribution 2.
- interest_alignment: `interests` “legal” → “legal” (all_tokens, tokens legal); actual fact: “Paralegals and Legal Assistants”. [title; Occupation Data.txt; occupation 23-2011.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**5. Title Examiners, Abstractors, and Searchers (23-2093.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “law” → “law” (all_tokens, tokens law); actual fact: “Search real estate records, examine titles, or summarize pertinent legal or insurance documents or details for a variety of purposes. May compile lists of mortgages, contracts, and other instruments pertaining to titles by searching public and private records for law firms, real estate agencies, or title insurance companies.”. [description; Occupation Data.txt; occupation 23-2093.00]; contribution 3.
- interest_alignment: `interests` “legal” → “legal” (all_tokens, tokens legal); actual fact: “Search real estate records, examine titles, or summarize pertinent legal or insurance documents or details for a variety of purposes. May compile lists of mortgages, contracts, and other instruments pertaining to titles by searching public and private records for law firms, real estate agencies, or title insurance companies.”. [description; Occupation Data.txt; occupation 23-2093.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**6. Police and Sheriff's Patrol Officers (33-3051.00)** — A=5, P=0 (matching points only).

- interest_alignment: `interests` “law” → “law” (all_tokens, tokens law); actual fact: “Law”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=39443; element_id=1.B.3.ao; date=05/2026; scale_id=OI; value=4.46; occupation 33-3051.00]; contribution 2.
- interest_alignment: `interests` “legal” → “legal” (all_tokens, tokens legal); actual fact: “Maintain order and protect life and property by enforcing local, tribal, state, or federal laws and ordinances. Perform a combination of the following duties: patrol a specific area; direct traffic; issue traffic summonses; investigate accidents; apprehend and arrest suspects, or serve legal processes of courts. Includes police officers working at educational institutions.”. [description; Occupation Data.txt; occupation 33-3051.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**7. Administrative Law Judges, Adjudicators, and Hearing Officers (23-1021.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “law” → “law” (all_tokens, tokens law); actual fact: “Administrative Law Judges, Adjudicators, and Hearing Officers”. [title; Occupation Data.txt; occupation 23-1021.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**8. Criminal Justice and Law Enforcement Teachers, Postsecondary (25-1111.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “law” → “law” (all_tokens, tokens law); actual fact: “Criminal Justice and Law Enforcement Teachers, Postsecondary”. [title; Occupation Data.txt; occupation 25-1111.00]; contribution 4.
- No preparation match; not evidence of absent skills.

</details>

## commerce

Commerce undergraduate interested in accounting and finance.

```json
{"education": {"level": "Undergraduate", "field_of_study": "Commerce"}, "interests": ["accounting", "finance"], "subjects": ["economics"]}
```

**Review:** Accounting-related top roles remain. Bookkeeping overtakes Business Teachers after broad definitions are excluded. Actuary and Business Intelligence are adjacent quantitative/business roles; senior management and teaching have unmodeled requirements.

| Version | Status | Matched occupation count before family selection | Returned |
| --- | --- | ---: | ---: |
| Before v1 | ready | 673 | 8 |
| After v2 | ready | 42 | 8 |

| Rank | Before | After |
| ---: | --- | --- |
| 1 | Business Teachers, Postsecondary (25-1011.00) | Bookkeeping, Accounting, and Auditing Clerks (43-3031.00) |
| 2 | Bookkeeping, Accounting, and Auditing Clerks (43-3031.00) | Business Teachers, Postsecondary (25-1011.00) |
| 3 | Accountants and Auditors (13-2011.00) | Accountants and Auditors (13-2011.00) |
| 4 | Budget Analysts (13-2031.00) | Budget Analysts (13-2031.00) |
| 5 | Financial Managers (11-3031.00) | Financial Managers (11-3031.00) |
| 6 | Actuaries (15-2011.00) | Actuaries (15-2011.00) |
| 7 | Billing and Posting Clerks (43-3021.00) | Brokerage Clerks (43-4011.00) |
| 8 | Brokerage Clerks (43-4011.00) | Business Intelligence Analysts (15-2051.01) |

<details>
<summary>Before v1: actual reasons and notices</summary>

- Notice: `interests` “accounting”: `broad_match`.
- Notice: `interests` “finance”: `broad_match`.

**1. Business Teachers, Postsecondary (25-1011.00)** — A=6, P=1 (matching points only).

- interest_alignment: `interests` “accounting” → “accounting” (all_tokens, tokens accounting); actual fact: “Teach courses in business administration and management, such as accounting, finance, human resources, labor and industrial relations, marketing, and operations research. Includes both teachers primarily engaged in teaching and those who do a combination of teaching and research.”. [description; Occupation Data.txt; occupation 25-1011.00]; contribution 3.
- interest_alignment: `interests` “finance” → “finance” (all_tokens, tokens finance); actual fact: “Teach courses in business administration and management, such as accounting, finance, human resources, labor and industrial relations, marketing, and operations research. Includes both teachers primarily engaged in teaching and those who do a combination of teaching and research.”. [description; Occupation Data.txt; occupation 25-1011.00]; contribution 3.
- existing_preparation: `subjects` “economics” → “economics” (all_tokens, tokens economics); actual fact: “Work involves studying and researching human behavior, society, politics, and social relationships through scientific disciplines such as psychology, sociology, economics, or political science.”. [specific_interest_areas.description; Specific Interest Areas.txt; source_row=21021; element_id=1.B.3.n; date=05/2026; scale_id=OI; value=4.24; occupation 25-1011.00]; contribution 1.

**2. Bookkeeping, Accounting, and Auditing Clerks (43-3031.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “accounting” → “accounting” (all_tokens, tokens accounting); actual fact: “Bookkeeping, Accounting, and Auditing Clerks”. [title; Occupation Data.txt; occupation 43-3031.00]; contribution 4.
- interest_alignment: `interests` “finance” → “finance” (all_tokens, tokens finance); actual fact: “Finance”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=47055; element_id=1.B.3.ah; date=05/2026; scale_id=OI; value=4.25; occupation 43-3031.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**3. Accountants and Auditors (13-2011.00)** — A=5, P=0 (matching points only).

- interest_alignment: `interests` “accounting” → “accounting” (all_tokens, tokens accounting); actual fact: “Examine, analyze, and interpret accounting records to prepare financial statements, give advice, or audit and evaluate statements prepared by others. Install or advise on systems of recording costs or other financial and budgetary data.”. [description; Occupation Data.txt; occupation 13-2011.00]; contribution 3.
- interest_alignment: `interests` “finance” → “finance” (all_tokens, tokens finance); actual fact: “Finance”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=6137; element_id=1.B.3.ah; date=05/2026; scale_id=OI; value=5.42; occupation 13-2011.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**4. Budget Analysts (13-2031.00)** — A=5, P=0 (matching points only).

- interest_alignment: `interests` “accounting” → “accounting” (all_tokens, tokens accounting); actual fact: “Examine budget estimates for completeness, accuracy, and conformance with procedures and regulations. Analyze budgeting and accounting reports.”. [description; Occupation Data.txt; occupation 13-2031.00]; contribution 3.
- interest_alignment: `interests` “finance” → “finance” (all_tokens, tokens finance); actual fact: “Finance”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=6383; element_id=1.B.3.ah; date=05/2026; scale_id=OI; value=5.46; occupation 13-2031.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**5. Financial Managers (11-3031.00)** — A=5, P=0 (matching points only).

- interest_alignment: `interests` “accounting” → “accounting” (all_tokens, tokens accounting); actual fact: “Plan, direct, or coordinate accounting, investing, banking, insurance, securities, and other financial activities of a branch, office, or department of an establishment.”. [description; Occupation Data.txt; occupation 11-3031.00]; contribution 3.
- interest_alignment: `interests` “finance” → “finance” (all_tokens, tokens finance); actual fact: “Finance”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=1053; element_id=1.B.3.ah; date=05/2026; scale_id=OI; value=6.85; occupation 11-3031.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**6. Actuaries (15-2011.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “accounting” → “accounting” (all_tokens, tokens accounting); actual fact: “Accounting”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=9665; element_id=1.B.3.ai; date=05/2026; scale_id=OI; value=4.47; occupation 15-2011.00]; contribution 2.
- interest_alignment: `interests` “finance” → “finance” (all_tokens, tokens finance); actual fact: “Finance”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=9663; element_id=1.B.3.ah; date=05/2026; scale_id=OI; value=5.37; occupation 15-2011.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**7. Billing and Posting Clerks (43-3021.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “accounting” → “accounting” (all_tokens, tokens accounting); actual fact: “Compile, compute, and record billing, accounting, statistical, and other numerical data for billing purposes. Prepare billing invoices for services rendered or for delivery or shipment of goods.”. [description; Occupation Data.txt; occupation 43-3021.00]; contribution 3.
- interest_alignment: `interests` “finance” → “finance” (all_tokens, tokens finance); actual fact: “Work involves following procedures and regulations to organize information or data, typically in a business setting. Conventional occupations are often associated with office work, accounting, mathematics/statistics, information technology, finance, or human resources.”. [career_interest_types.description; Career Interest Types.txt; source_row=5353; element_id=1.B.1.f; date=02/2026; scale_id=OI; value=7.0; occupation 43-3021.00]; contribution 1.
- No preparation match; not evidence of absent skills.

**8. Brokerage Clerks (43-4011.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “accounting” → “accounting” (all_tokens, tokens accounting); actual fact: “Accounting”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=47467; element_id=1.B.3.ai; date=05/2026; scale_id=OI; value=5.12; occupation 43-4011.00]; contribution 2.
- interest_alignment: `interests` “finance” → “finance” (all_tokens, tokens finance); actual fact: “Finance”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=47465; element_id=1.B.3.ah; date=05/2026; scale_id=OI; value=5.42; occupation 43-4011.00]; contribution 2.
- No preparation match; not evidence of absent skills.

</details>


<details>
<summary>After v2: actual reasons and notices</summary>


**1. Bookkeeping, Accounting, and Auditing Clerks (43-3031.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “accounting” → “accounting” (all_tokens, tokens accounting); actual fact: “Bookkeeping, Accounting, and Auditing Clerks”. [title; Occupation Data.txt; occupation 43-3031.00]; contribution 4.
- interest_alignment: `interests` “finance” → “finance” (all_tokens, tokens finance); actual fact: “Finance”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=47055; element_id=1.B.3.ah; date=05/2026; scale_id=OI; value=4.25; occupation 43-3031.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**2. Business Teachers, Postsecondary (25-1011.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “accounting” → “accounting” (all_tokens, tokens accounting); actual fact: “Teach courses in business administration and management, such as accounting, finance, human resources, labor and industrial relations, marketing, and operations research. Includes both teachers primarily engaged in teaching and those who do a combination of teaching and research.”. [description; Occupation Data.txt; occupation 25-1011.00]; contribution 3.
- interest_alignment: `interests` “finance” → “finance” (all_tokens, tokens finance); actual fact: “Teach courses in business administration and management, such as accounting, finance, human resources, labor and industrial relations, marketing, and operations research. Includes both teachers primarily engaged in teaching and those who do a combination of teaching and research.”. [description; Occupation Data.txt; occupation 25-1011.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**3. Accountants and Auditors (13-2011.00)** — A=5, P=0 (matching points only).

- interest_alignment: `interests` “accounting” → “accounting” (all_tokens, tokens accounting); actual fact: “Examine, analyze, and interpret accounting records to prepare financial statements, give advice, or audit and evaluate statements prepared by others. Install or advise on systems of recording costs or other financial and budgetary data.”. [description; Occupation Data.txt; occupation 13-2011.00]; contribution 3.
- interest_alignment: `interests` “finance” → “finance” (all_tokens, tokens finance); actual fact: “Finance”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=6137; element_id=1.B.3.ah; date=05/2026; scale_id=OI; value=5.42; occupation 13-2011.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**4. Budget Analysts (13-2031.00)** — A=5, P=0 (matching points only).

- interest_alignment: `interests` “accounting” → “accounting” (all_tokens, tokens accounting); actual fact: “Examine budget estimates for completeness, accuracy, and conformance with procedures and regulations. Analyze budgeting and accounting reports.”. [description; Occupation Data.txt; occupation 13-2031.00]; contribution 3.
- interest_alignment: `interests` “finance” → “finance” (all_tokens, tokens finance); actual fact: “Finance”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=6383; element_id=1.B.3.ah; date=05/2026; scale_id=OI; value=5.46; occupation 13-2031.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**5. Financial Managers (11-3031.00)** — A=5, P=0 (matching points only).

- interest_alignment: `interests` “accounting” → “accounting” (all_tokens, tokens accounting); actual fact: “Plan, direct, or coordinate accounting, investing, banking, insurance, securities, and other financial activities of a branch, office, or department of an establishment.”. [description; Occupation Data.txt; occupation 11-3031.00]; contribution 3.
- interest_alignment: `interests` “finance” → “finance” (all_tokens, tokens finance); actual fact: “Finance”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=1053; element_id=1.B.3.ah; date=05/2026; scale_id=OI; value=6.85; occupation 11-3031.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**6. Actuaries (15-2011.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “accounting” → “accounting” (all_tokens, tokens accounting); actual fact: “Accounting”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=9665; element_id=1.B.3.ai; date=05/2026; scale_id=OI; value=4.47; occupation 15-2011.00]; contribution 2.
- interest_alignment: `interests` “finance” → “finance” (all_tokens, tokens finance); actual fact: “Finance”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=9663; element_id=1.B.3.ah; date=05/2026; scale_id=OI; value=5.37; occupation 15-2011.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**7. Brokerage Clerks (43-4011.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “accounting” → “accounting” (all_tokens, tokens accounting); actual fact: “Accounting”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=47467; element_id=1.B.3.ai; date=05/2026; scale_id=OI; value=5.12; occupation 43-4011.00]; contribution 2.
- interest_alignment: `interests` “finance” → “finance” (all_tokens, tokens finance); actual fact: “Finance”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=47465; element_id=1.B.3.ah; date=05/2026; scale_id=OI; value=5.42; occupation 43-4011.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**8. Business Intelligence Analysts (15-2051.01)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “accounting” → “accounting” (all_tokens, tokens accounting); actual fact: “Accounting”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=10157; element_id=1.B.3.ai; date=05/2026; scale_id=OI; value=4.32; occupation 15-2051.01]; contribution 2.
- interest_alignment: `interests` “finance” → “finance” (all_tokens, tokens finance); actual fact: “Finance”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=10155; element_id=1.B.3.ah; date=05/2026; scale_id=OI; value=4.45; occupation 15-2051.01]; contribution 2.
- No preparation match; not evidence of absent skills.

</details>

## engineering

Engineering undergraduate interested in electronics and robotics.

```json
{"education": {"level": "Undergraduate", "field_of_study": "Engineering"}, "interests": ["electronics", "robotics"], "subjects": ["mathematics"]}
```

**Review:** Robotics engineers/technicians remain top. One shared 17-3024 base now represents electro-mechanical/robotics technician variants. Electrical repair specialties are distinct base codes but still repetitive; this policy is not semantic diversity. Mathematics remains exposure, not engineering competence.

| Version | Status | Matched occupation count before family selection | Returned |
| --- | --- | ---: | ---: |
| Before v1 | ready | 872 | 8 |
| After v2 | ready | 361 | 8 |

| Rank | Before | After |
| ---: | --- | --- |
| 1 | Robotics Engineers (17-2199.08) | Robotics Engineers (17-2199.08) |
| 2 | Robotics Technicians (17-3024.01) | Robotics Technicians (17-3024.01) |
| 3 | Electro-Mechanical and Mechatronics Technologists and Technicians (17-3024.00) | Electronics Engineers, Except Computer (17-2072.00) |
| 4 | Electronics Engineers, Except Computer (17-2072.00) | Electrical and Electronics Drafters (17-3012.00) |
| 5 | Electrical and Electronics Drafters (17-3012.00) | Electrical and Electronics Installers and Repairers, Transportation Equipment (49-2093.00) |
| 6 | Electrical and Electronics Installers and Repairers, Transportation Equipment (49-2093.00) | Electrical and Electronics Repairers, Commercial and Industrial Equipment (49-2094.00) |
| 7 | Electrical and Electronics Repairers, Commercial and Industrial Equipment (49-2094.00) | Electrical and Electronics Repairers, Powerhouse, Substation, and Relay (49-2095.00) |
| 8 | Electrical and Electronics Repairers, Powerhouse, Substation, and Relay (49-2095.00) | Calibration Technologists and Technicians (17-3028.00) |

<details>
<summary>Before v1: actual reasons and notices</summary>

- Notice: `interests` “electronics”: `broad_match`.
- Notice: `subjects` “mathematics”: `broad_match`.

**1. Robotics Engineers (17-2199.08)** — A=6, P=2 (matching points only).

- interest_alignment: `interests` “electronics” → “electronics” (all_tokens, tokens electronics); actual fact: “Mechanics/Electronics”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=13123; element_id=1.B.3.a; date=05/2026; scale_id=OI; value=5.8; occupation 17-2199.08]; contribution 2.
- interest_alignment: `interests` “robotics” → “robotics” (all_tokens, tokens robotics); actual fact: “Robotics Engineers”. [title; Occupation Data.txt; occupation 17-2199.08]; contribution 4.
- existing_preparation: `subjects` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Mathematics/Statistics”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=13153; element_id=1.B.3.p; date=05/2026; scale_id=OI; value=4.78; occupation 17-2199.08]; contribution 2.

**2. Robotics Technicians (17-3024.01)** — A=6, P=2 (matching points only).

- interest_alignment: `interests` “electronics” → “electronics” (all_tokens, tokens electronics); actual fact: “Mechanics/Electronics”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=13861; element_id=1.B.3.a; date=05/2026; scale_id=OI; value=6.82; occupation 17-3024.01]; contribution 2.
- interest_alignment: `interests` “robotics” → “robotics” (all_tokens, tokens robotics); actual fact: “Robotics Technicians”. [title; Occupation Data.txt; occupation 17-3024.01]; contribution 4.
- existing_preparation: `subjects` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Mathematics”. [essential_skills.name; Essential Skills.txt; source_row=3670; element_id=2.A.1.e; date=08/2018; scale_id=IM; value=3.0; occupation 17-3024.01]; contribution 2.

**3. Electro-Mechanical and Mechatronics Technologists and Technicians (17-3024.00)** — A=5, P=1 (matching points only).

- interest_alignment: `interests` “electronics” → “electronics” (all_tokens, tokens electronics); actual fact: “Mechanics/Electronics”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=13779; element_id=1.B.3.a; date=05/2026; scale_id=OI; value=6.6; occupation 17-3024.00]; contribution 2.
- interest_alignment: `interests` “robotics” → “robotics” (all_tokens, tokens robotics); actual fact: “Operate, test, maintain, or adjust unmanned, automated, servomechanical, or electromechanical equipment. May operate unmanned submarines, aircraft, or other equipment to observe or record visual information at sites such as oil rigs, crop fields, buildings, or for similar infrastructure, deep ocean exploration, or hazardous waste removal. May assist engineers in testing and designing robotics equipment.”. [description; Occupation Data.txt; occupation 17-3024.00]; contribution 3.
- existing_preparation: `subjects` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Work involves studying and researching non-living objects, living organisms, disease or other forms of impairment, or human behavior. Investigative occupations are often associated with physical, life, medical, or social sciences, and can be found in the fields of humanities, mathematics/statistics, information technology, or health care service.”. [career_interest_types.description; Career Interest Types.txt; source_row=1668; element_id=1.B.1.b; date=02/2026; scale_id=OI; value=4.38; occupation 17-3024.00]; contribution 1.

**4. Electronics Engineers, Except Computer (17-2072.00)** — A=4, P=2 (matching points only).

- interest_alignment: `interests` “electronics” → “electronics” (all_tokens, tokens electronics); actual fact: “Electronics Engineers, Except Computer”. [title; Occupation Data.txt; occupation 17-2072.00]; contribution 4.
- existing_preparation: `subjects` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Mathematics”. [essential_skills.name; Essential Skills.txt; source_row=3030; element_id=2.A.1.e; date=08/2022; scale_id=IM; value=3.5; occupation 17-2072.00]; contribution 2.

**5. Electrical and Electronics Drafters (17-3012.00)** — A=4, P=1 (matching points only).

- interest_alignment: `interests` “electronics” → “electronics” (all_tokens, tokens electronics); actual fact: “Electrical and Electronics Drafters”. [title; Occupation Data.txt; occupation 17-3012.00]; contribution 4.
- existing_preparation: `subjects` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Work involves following procedures and regulations to organize information or data, typically in a business setting. Conventional occupations are often associated with office work, accounting, mathematics/statistics, information technology, finance, or human resources.”. [career_interest_types.description; Career Interest Types.txt; source_row=1627; element_id=1.B.1.f; date=02/2026; scale_id=OI; value=5.53; occupation 17-3012.00]; contribution 1.

**6. Electrical and Electronics Installers and Repairers, Transportation Equipment (49-2093.00)** — A=4, P=1 (matching points only).

- interest_alignment: `interests` “electronics” → “electronics” (all_tokens, tokens electronics); actual fact: “Electrical and Electronics Installers and Repairers, Transportation Equipment”. [title; Occupation Data.txt; occupation 49-2093.00]; contribution 4.
- existing_preparation: `subjects` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Work involves following procedures and regulations to organize information or data, typically in a business setting. Conventional occupations are often associated with office work, accounting, mathematics/statistics, information technology, finance, or human resources.”. [career_interest_types.description; Career Interest Types.txt; source_row=6487; element_id=1.B.1.f; date=02/2026; scale_id=OI; value=4.83; occupation 49-2093.00]; contribution 1.

**7. Electrical and Electronics Repairers, Commercial and Industrial Equipment (49-2094.00)** — A=4, P=1 (matching points only).

- interest_alignment: `interests` “electronics” → “electronics” (all_tokens, tokens electronics); actual fact: “Electrical and Electronics Repairers, Commercial and Industrial Equipment”. [title; Occupation Data.txt; occupation 49-2094.00]; contribution 4.
- existing_preparation: `subjects` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Work involves following procedures and regulations to organize information or data, typically in a business setting. Conventional occupations are often associated with office work, accounting, mathematics/statistics, information technology, finance, or human resources.”. [career_interest_types.description; Career Interest Types.txt; source_row=6496; element_id=1.B.1.f; date=02/2026; scale_id=OI; value=5.27; occupation 49-2094.00]; contribution 1.

**8. Electrical and Electronics Repairers, Powerhouse, Substation, and Relay (49-2095.00)** — A=4, P=1 (matching points only).

- interest_alignment: `interests` “electronics” → “electronics” (all_tokens, tokens electronics); actual fact: “Electrical and Electronics Repairers, Powerhouse, Substation, and Relay”. [title; Occupation Data.txt; occupation 49-2095.00]; contribution 4.
- existing_preparation: `subjects` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Work involves following procedures and regulations to organize information or data, typically in a business setting. Conventional occupations are often associated with office work, accounting, mathematics/statistics, information technology, finance, or human resources.”. [career_interest_types.description; Career Interest Types.txt; source_row=6505; element_id=1.B.1.f; date=02/2026; scale_id=OI; value=5.27; occupation 49-2095.00]; contribution 1.

</details>


<details>
<summary>After v2: actual reasons and notices</summary>


**1. Robotics Engineers (17-2199.08)** — A=6, P=2 (matching points only).

- interest_alignment: `interests` “electronics” → “electronics” (all_tokens, tokens electronics); actual fact: “Mechanics/Electronics”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=13123; element_id=1.B.3.a; date=05/2026; scale_id=OI; value=5.8; occupation 17-2199.08]; contribution 2.
- interest_alignment: `interests` “robotics” → “robotics” (all_tokens, tokens robotics); actual fact: “Robotics Engineers”. [title; Occupation Data.txt; occupation 17-2199.08]; contribution 4.
- existing_preparation: `subjects` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Mathematics/Statistics”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=13153; element_id=1.B.3.p; date=05/2026; scale_id=OI; value=4.78; occupation 17-2199.08]; contribution 2.

**2. Robotics Technicians (17-3024.01)** — A=6, P=2 (matching points only).

- interest_alignment: `interests` “electronics” → “electronics” (all_tokens, tokens electronics); actual fact: “Mechanics/Electronics”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=13861; element_id=1.B.3.a; date=05/2026; scale_id=OI; value=6.82; occupation 17-3024.01]; contribution 2.
- interest_alignment: `interests` “robotics” → “robotics” (all_tokens, tokens robotics); actual fact: “Robotics Technicians”. [title; Occupation Data.txt; occupation 17-3024.01]; contribution 4.
- existing_preparation: `subjects` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Mathematics”. [essential_skills.name; Essential Skills.txt; source_row=3670; element_id=2.A.1.e; date=08/2018; scale_id=IM; value=3.0; occupation 17-3024.01]; contribution 2.

**3. Electronics Engineers, Except Computer (17-2072.00)** — A=4, P=2 (matching points only).

- interest_alignment: `interests` “electronics” → “electronics” (all_tokens, tokens electronics); actual fact: “Electronics Engineers, Except Computer”. [title; Occupation Data.txt; occupation 17-2072.00]; contribution 4.
- existing_preparation: `subjects` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Mathematics”. [essential_skills.name; Essential Skills.txt; source_row=3030; element_id=2.A.1.e; date=08/2022; scale_id=IM; value=3.5; occupation 17-2072.00]; contribution 2.

**4. Electrical and Electronics Drafters (17-3012.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “electronics” → “electronics” (all_tokens, tokens electronics); actual fact: “Electrical and Electronics Drafters”. [title; Occupation Data.txt; occupation 17-3012.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**5. Electrical and Electronics Installers and Repairers, Transportation Equipment (49-2093.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “electronics” → “electronics” (all_tokens, tokens electronics); actual fact: “Electrical and Electronics Installers and Repairers, Transportation Equipment”. [title; Occupation Data.txt; occupation 49-2093.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**6. Electrical and Electronics Repairers, Commercial and Industrial Equipment (49-2094.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “electronics” → “electronics” (all_tokens, tokens electronics); actual fact: “Electrical and Electronics Repairers, Commercial and Industrial Equipment”. [title; Occupation Data.txt; occupation 49-2094.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**7. Electrical and Electronics Repairers, Powerhouse, Substation, and Relay (49-2095.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “electronics” → “electronics” (all_tokens, tokens electronics); actual fact: “Electrical and Electronics Repairers, Powerhouse, Substation, and Relay”. [title; Occupation Data.txt; occupation 49-2095.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**8. Calibration Technologists and Technicians (17-3028.00)** — A=3, P=3 (matching points only).

- interest_alignment: `interests` “electronics” → “electronics” (all_tokens, tokens electronics); actual fact: “Execute or adapt procedures and techniques for calibrating measurement devices, by applying knowledge of measurement science, mathematics, physics, chemistry, and electronics, sometimes under the direction of engineering staff. Determine measurement standard suitability for calibrating measurement devices. May perform preventive maintenance on equipment. May perform corrective actions to address identified calibration problems.”. [description; Occupation Data.txt; occupation 17-3028.00]; contribution 3.
- existing_preparation: `subjects` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Execute or adapt procedures and techniques for calibrating measurement devices, by applying knowledge of measurement science, mathematics, physics, chemistry, and electronics, sometimes under the direction of engineering staff. Determine measurement standard suitability for calibrating measurement devices. May perform preventive maintenance on equipment. May perform corrective actions to address identified calibration problems.”. [description; Occupation Data.txt; occupation 17-3028.00]; contribution 3.

</details>

## education

Education undergraduate interested in teaching mathematics.

```json
{"education": {"level": "Undergraduate", "field_of_study": "Education"}, "interests": ["teaching", "mathematics"]}
```

**Review:** v1 incorrectly abstained because generic definitions made both terms overly broad. v2 is ready and Mathematical Science Teachers leads after explicit teacher/teachers and mathematical variants. Tail remains postsecondary teachers in other subjects: transferable teaching/math text is insufficient to establish intent or eligibility.

| Version | Status | Matched occupation count before family selection | Returned |
| --- | --- | ---: | ---: |
| Before v1 | insufficient_information | 875 | 0 |
| After v2 | ready | 743 | 8 |

| Rank | Before | After |
| ---: | --- | --- |
| 1 | — | Mathematical Science Teachers, Postsecondary (25-1022.00) |
| 2 | — | Agricultural Sciences Teachers, Postsecondary (25-1041.00) |
| 3 | — | Atmospheric, Earth, Marine, and Space Sciences Teachers, Postsecondary (25-1051.00) |
| 4 | — | Biological Science Teachers, Postsecondary (25-1042.00) |
| 5 | — | Business Teachers, Postsecondary (25-1011.00) |
| 6 | — | Career/Technical Education Teachers, Secondary School (25-2032.00) |
| 7 | — | Chemistry Teachers, Postsecondary (25-1052.00) |
| 8 | — | Computer Science Teachers, Postsecondary (25-1021.00) |

<details>
<summary>Before v1: actual reasons and notices</summary>

- Notice: `interests` “teaching”: `broad_match`.
- Notice: `interests` “mathematics”: `broad_match`.

</details>


<details>
<summary>After v2: actual reasons and notices</summary>

- Notice: `interests` “teaching”: `broad_match`.

**1. Mathematical Science Teachers, Postsecondary (25-1022.00)** — A=8, P=0 (matching points only).

- interest_alignment: `interests` “teaching” → “teaching” (all_tokens, tokens teach); actual fact: “Mathematical Science Teachers, Postsecondary”. [title; Occupation Data.txt; occupation 25-1022.00]; contribution 4.
- interest_alignment: `interests` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Mathematical Science Teachers, Postsecondary”. [title; Occupation Data.txt; occupation 25-1022.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**2. Agricultural Sciences Teachers, Postsecondary (25-1041.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “teaching” → “teaching” (all_tokens, tokens teach); actual fact: “Agricultural Sciences Teachers, Postsecondary”. [title; Occupation Data.txt; occupation 25-1041.00]; contribution 4.
- interest_alignment: `interests` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Mathematics”. [essential_skills.name; Essential Skills.txt; source_row=5550; element_id=2.A.1.e; date=08/2019; scale_id=IM; value=3.0; occupation 25-1041.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**3. Atmospheric, Earth, Marine, and Space Sciences Teachers, Postsecondary (25-1051.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “teaching” → “teaching” (all_tokens, tokens teach); actual fact: “Atmospheric, Earth, Marine, and Space Sciences Teachers, Postsecondary”. [title; Occupation Data.txt; occupation 25-1051.00]; contribution 4.
- interest_alignment: `interests` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Mathematics/Statistics”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=21681; element_id=1.B.3.p; date=05/2026; scale_id=OI; value=4.66; occupation 25-1051.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**4. Biological Science Teachers, Postsecondary (25-1042.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “teaching” → “teaching” (all_tokens, tokens teach); actual fact: “Biological Science Teachers, Postsecondary”. [title; Occupation Data.txt; occupation 25-1042.00]; contribution 4.
- interest_alignment: `interests` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Mathematics”. [essential_skills.name; Essential Skills.txt; source_row=5570; element_id=2.A.1.e; date=08/2019; scale_id=IM; value=3.12; occupation 25-1042.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**5. Business Teachers, Postsecondary (25-1011.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “teaching” → “teaching” (all_tokens, tokens teach); actual fact: “Business Teachers, Postsecondary”. [title; Occupation Data.txt; occupation 25-1011.00]; contribution 4.
- interest_alignment: `interests` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Mathematics”. [essential_skills.name; Essential Skills.txt; source_row=5450; element_id=2.A.1.e; date=08/2019; scale_id=IM; value=3.0; occupation 25-1011.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**6. Career/Technical Education Teachers, Secondary School (25-2032.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “teaching” → “teaching” (all_tokens, tokens teach); actual fact: “Career/Technical Education Teachers, Secondary School”. [title; Occupation Data.txt; occupation 25-2032.00]; contribution 4.
- interest_alignment: `interests` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Mathematics”. [essential_skills.name; Essential Skills.txt; source_row=6270; element_id=2.A.1.e; date=08/2025; scale_id=IM; value=3.0; occupation 25-2032.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**7. Chemistry Teachers, Postsecondary (25-1052.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “teaching” → “teaching” (all_tokens, tokens teach); actual fact: “Chemistry Teachers, Postsecondary”. [title; Occupation Data.txt; occupation 25-1052.00]; contribution 4.
- interest_alignment: `interests` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Mathematics”. [essential_skills.name; Essential Skills.txt; source_row=5630; element_id=2.A.1.e; date=08/2019; scale_id=IM; value=3.25; occupation 25-1052.00]; contribution 2.
- No preparation match; not evidence of absent skills.

**8. Computer Science Teachers, Postsecondary (25-1021.00)** — A=6, P=0 (matching points only).

- interest_alignment: `interests` “teaching” → “teaching” (all_tokens, tokens teach); actual fact: “Computer Science Teachers, Postsecondary”. [title; Occupation Data.txt; occupation 25-1021.00]; contribution 4.
- interest_alignment: `interests` “mathematics” → “mathematics” (all_tokens, tokens mathematics); actual fact: “Mathematics/Statistics”. [specific_interest_areas.name; Specific Interest Areas.txt; source_row=21107; element_id=1.B.3.p; date=05/2026; scale_id=OI; value=4.78; occupation 25-1021.00]; contribution 2.
- No preparation match; not evidence of absent skills.

</details>

## animals_outside_degree

Psychology undergraduate exploring animal care with unknown skill.

```json
{"education": {"level": "Undergraduate", "field_of_study": "Psychology"}, "interests": ["animal care", "veterinary"], "skills": [{"name": "Science", "possession": "unknown"}]}
```

**Review:** Five source-supported results, without Psychology degree restriction. Health Specialties Teachers is a weak broad veterinary-teaching match and remains. Veterinary roles have unmodeled licensing/education requirements. Unknown Science is ignored.

| Version | Status | Matched occupation count before family selection | Returned |
| --- | --- | ---: | ---: |
| Before v1 | ready | 9 | 8 |
| After v2 | ready | 5 | 5 |

| Rank | Before | After |
| ---: | --- | --- |
| 1 | Veterinary Assistants and Laboratory Animal Caretakers (31-9096.00) | Veterinary Assistants and Laboratory Animal Caretakers (31-9096.00) |
| 2 | Veterinary Technologists and Technicians (29-2056.00) | Veterinary Technologists and Technicians (29-2056.00) |
| 3 | Animal Caretakers (39-2021.00) | Animal Caretakers (39-2021.00) |
| 4 | Health Specialties Teachers, Postsecondary (25-1071.00) | Health Specialties Teachers, Postsecondary (25-1071.00) |
| 5 | Veterinarians (29-1131.00) | Veterinarians (29-1131.00) |
| 6 | Animal Breeders (45-2021.00) | — |
| 7 | Animal Control Workers (33-9011.00) | — |
| 8 | Animal Trainers (39-2011.00) | — |

<details>
<summary>Before v1: actual reasons and notices</summary>

- Notice: `skills` “Science”: `unknown_skill`.

**1. Veterinary Assistants and Laboratory Animal Caretakers (31-9096.00)** — A=7, P=0 (matching points only).

- interest_alignment: `interests` “animal care” → “animal care” (all_tokens, tokens animal, care); actual fact: “Feed, water, and examine pets and other nonfarm animals for signs of illness, disease, or injury in laboratories and animal hospitals and clinics. Clean and disinfect cages and work areas, and sterilize laboratory and surgical equipment. May provide routine postoperative care, administer medication orally or topically, or prepare samples for laboratory examination under the supervision of veterinary or laboratory animal technologists or technicians, veterinarians, or scientists.”. [description; Occupation Data.txt; occupation 31-9096.00]; contribution 3.
- interest_alignment: `interests` “veterinary” → “veterinary” (all_tokens, tokens veterinary); actual fact: “Veterinary Assistants and Laboratory Animal Caretakers”. [title; Occupation Data.txt; occupation 31-9096.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**2. Veterinary Technologists and Technicians (29-2056.00)** — A=5, P=0 (matching points only).

- interest_alignment: `interests` “animal care” → “animal care” (all_tokens, tokens animal, care); actual fact: “Work involves feeding, grooming, exercising, or otherwise providing care to promote and maintain the well-being of pets and other animals in settings such as kennels, animal shelters, and zoos.”. [specific_interest_areas.description; Specific Interest Areas.txt; source_row=35441; element_id=1.B.3.h; date=05/2026; scale_id=OI; value=6.08; occupation 29-2056.00]; contribution 1.
- interest_alignment: `interests` “veterinary” → “veterinary” (all_tokens, tokens veterinary); actual fact: “Veterinary Technologists and Technicians”. [title; Occupation Data.txt; occupation 29-2056.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**3. Animal Caretakers (39-2021.00)** — A=3, P=0 (matching points only).

- interest_alignment: `interests` “animal care” → “animal care” (all_tokens, tokens animal, care); actual fact: “Feed, water, groom, bathe, exercise, or otherwise provide care to promote and maintain the well-being of pets and other animals that are not raised for consumption, such as dogs, cats, race horses, ornamental fish or birds, zoo animals, and mice. Work in settings such as kennels, animal shelters, zoos, circuses, and aquariums. May keep records of feedings, treatments, and animals received or discharged. May clean, disinfect, and repair cages, pens, or fish tanks.”. [description; Occupation Data.txt; occupation 39-2021.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**4. Health Specialties Teachers, Postsecondary (25-1071.00)** — A=3, P=0 (matching points only).

- interest_alignment: `interests` “veterinary” → “veterinary” (all_tokens, tokens veterinary); actual fact: “Teach courses in health specialties, in fields such as dentistry, laboratory technology, medicine, pharmacy, public health, therapy, and veterinary medicine.”. [description; Occupation Data.txt; occupation 25-1071.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**5. Veterinarians (29-1131.00)** — A=3, P=0 (matching points only).

- interest_alignment: `interests` “animal care” → “animal care” (all_tokens, tokens animal, care); actual fact: “Diagnose, treat, or research diseases and injuries of animals. Includes veterinarians who conduct research and development, inspect livestock, or care for pets and companion animals.”. [description; Occupation Data.txt; occupation 29-1131.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**6. Animal Breeders (45-2021.00)** — A=1, P=0 (matching points only).

- interest_alignment: `interests` “animal care” → “animal care” (all_tokens, tokens animal, care); actual fact: “Work involves feeding, grooming, exercising, or otherwise providing care to promote and maintain the well-being of pets and other animals in settings such as kennels, animal shelters, and zoos.”. [specific_interest_areas.description; Specific Interest Areas.txt; source_row=50939; element_id=1.B.3.h; date=05/2026; scale_id=OI; value=6.12; occupation 45-2021.00]; contribution 1.
- No preparation match; not evidence of absent skills.

**7. Animal Control Workers (33-9011.00)** — A=1, P=0 (matching points only).

- interest_alignment: `interests` “animal care” → “animal care” (all_tokens, tokens animal, care); actual fact: “Work involves feeding, grooming, exercising, or otherwise providing care to promote and maintain the well-being of pets and other animals in settings such as kennels, animal shelters, and zoos.”. [specific_interest_areas.description; Specific Interest Areas.txt; source_row=39623; element_id=1.B.3.h; date=05/2026; scale_id=OI; value=6.46; occupation 33-9011.00]; contribution 1.
- No preparation match; not evidence of absent skills.

**8. Animal Trainers (39-2011.00)** — A=1, P=0 (matching points only).

- interest_alignment: `interests` “animal care” → “animal care” (all_tokens, tokens animal, care); actual fact: “Work involves feeding, grooming, exercising, or otherwise providing care to promote and maintain the well-being of pets and other animals in settings such as kennels, animal shelters, and zoos.”. [specific_interest_areas.description; Specific Interest Areas.txt; source_row=42575; element_id=1.B.3.h; date=05/2026; scale_id=OI; value=6.61; occupation 39-2011.00]; contribution 1.
- No preparation match; not evidence of absent skills.

</details>


<details>
<summary>After v2: actual reasons and notices</summary>

- Notice: `skills` “Science”: `unknown_skill`.

**1. Veterinary Assistants and Laboratory Animal Caretakers (31-9096.00)** — A=7, P=0 (matching points only).

- interest_alignment: `interests` “animal care” → “animal care” (all_tokens, tokens animal, care); actual fact: “Feed, water, and examine pets and other nonfarm animals for signs of illness, disease, or injury in laboratories and animal hospitals and clinics. Clean and disinfect cages and work areas, and sterilize laboratory and surgical equipment. May provide routine postoperative care, administer medication orally or topically, or prepare samples for laboratory examination under the supervision of veterinary or laboratory animal technologists or technicians, veterinarians, or scientists.”. [description; Occupation Data.txt; occupation 31-9096.00]; contribution 3.
- interest_alignment: `interests` “veterinary” → “veterinary” (all_tokens, tokens veterinary); actual fact: “Veterinary Assistants and Laboratory Animal Caretakers”. [title; Occupation Data.txt; occupation 31-9096.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**2. Veterinary Technologists and Technicians (29-2056.00)** — A=4, P=0 (matching points only).

- interest_alignment: `interests` “veterinary” → “veterinary” (all_tokens, tokens veterinary); actual fact: “Veterinary Technologists and Technicians”. [title; Occupation Data.txt; occupation 29-2056.00]; contribution 4.
- No preparation match; not evidence of absent skills.

**3. Animal Caretakers (39-2021.00)** — A=3, P=0 (matching points only).

- interest_alignment: `interests` “animal care” → “animal care” (all_tokens, tokens animal, care); actual fact: “Feed, water, groom, bathe, exercise, or otherwise provide care to promote and maintain the well-being of pets and other animals that are not raised for consumption, such as dogs, cats, race horses, ornamental fish or birds, zoo animals, and mice. Work in settings such as kennels, animal shelters, zoos, circuses, and aquariums. May keep records of feedings, treatments, and animals received or discharged. May clean, disinfect, and repair cages, pens, or fish tanks.”. [description; Occupation Data.txt; occupation 39-2021.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**4. Health Specialties Teachers, Postsecondary (25-1071.00)** — A=3, P=0 (matching points only).

- interest_alignment: `interests` “veterinary” → “veterinary” (all_tokens, tokens veterinary); actual fact: “Teach courses in health specialties, in fields such as dentistry, laboratory technology, medicine, pharmacy, public health, therapy, and veterinary medicine.”. [description; Occupation Data.txt; occupation 25-1071.00]; contribution 3.
- No preparation match; not evidence of absent skills.

**5. Veterinarians (29-1131.00)** — A=3, P=0 (matching points only).

- interest_alignment: `interests` “animal care” → “animal care” (all_tokens, tokens animal, care); actual fact: “Diagnose, treat, or research diseases and injuries of animals. Includes veterinarians who conduct research and development, inspect livestock, or care for pets and companion animals.”. [description; Occupation Data.txt; occupation 29-1131.00]; contribution 3.
- No preparation match; not evidence of absent skills.

</details>
