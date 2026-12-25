# Dissertation guide

## Research question

Can a student retrieve occupations with relevant documented preparation and activities without a work history? The unit of evaluation is an occupation-derived query. The outcome is retrieval of its source or support for its attributes. A student outcome study would require separately consented labels, independent splits and suitable baselines.

## Design and base paper

Use the [equation comparison and data flow](primary_methodology.md) to distinguish Xu and Gao’s GCN and GMF design from this adaptation. Here the student representation comes from confirmed O*NET concepts. A relation-aware graph branch and a factor interaction branch share that representation. A learned readout combines them. An evidence head and a bounded context adjustment supply additional support. Explain how masked links separate construction from measurement, and why visible observations give a different test.

## Results and limitations

Compare [backbone controls](skill_model/results.json), [evidence results](skill_model/sk3/results.json) and [context results](skill_model/sk4/results.json) within their respective panels. On the four-skill comparison, adding context raised source MRR from 0.77386 to 0.93268. Context support rose from 0.39354 to 0.67836 while skill support fell from 0.77010 to 0.76777. A rank gain can coexist with weaker skill overlap. Report both.

The screened US occupational panel limits coverage. Common skills can leave several occupations plausible. A missing skill is unknown, and a recommended preparation level does not decide eligibility. Explain failure cases with the [discipline audit](skill_model/discipline_audit.json). Retrieval and quote checks constrain generated explanations but cannot validate career suitability.

## Experiment history

The [archived research tree](https://github.com/navadeep-17/Major-Project/tree/8514cfe487a5445526dd615a8b9f3d47231ab086/docs) preserves questionnaire studies and early joint models. SK2 supplied reusable data utilities. SK5 lost source retrieval quality, SK6–7 explored unseen occupations, SK8 tested graded alternatives and SK9 traded preparation support and variety for activity retrieval. The [methodology](primary_methodology.md) links each original comparison and its adoption decision. Use the original revision to reproduce historical comparisons. Keep private inputs separate.
