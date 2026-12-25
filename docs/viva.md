# Five-minute demonstration and viva

1. Follow [restoration](skill_model/restore.md). Start the app without Gemini. Show manual entry before the optional PDF or DOCX route. Use fictional data only.
2. Try Programming, Structured query language SQL and Python. Review the canonical matches and confirm only the skills the fictional student reports. Explain how an incorrect extraction can be corrected or discarded.
3. Inspect a result. Compare its pooling weights, branch contributions and evidence with the [numerical trace](skill_model/primary_trace.json). Add a preferred activity and inspect the context adjustment. A preference can shift order without excluding a career.
4. Compare two occupations. Review education and preparation guidance, distinguish unknown skills from confirmed gaps, and open a roadmap with a reviewed learning resource.
5. On a prepared machine run `python -m evaluation.primary_workflow`. Show retrieval, a rejected fabricated quote and provider unavailability. Ranking remains available in both failure cases.

## Questions to defend

**What does the network learn?** It retrieves occupational origins from constructed profiles. The student encoder can represent a new student without learning an identity embedding.

**Why two branches?** Graph messages aggregate related occupational attributes. GMF captures coordinate-wise interactions with learned occupation factors. The readout learns how to combine those signals.

**What counts as evidence?** A student confirmation establishes a self-report. External verification requires independent support. O*NET describes occupations. Neither the model nor Gemini verifies personal ability.

**Why keep CC-SK4?** The [comparisons](dissertation.md) show the trade-offs. The later alternatives missed their adoption criteria. Gemini selects grounded material after scoring and cannot change rank.
