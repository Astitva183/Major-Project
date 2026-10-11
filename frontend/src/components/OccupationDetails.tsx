import type {
  CareerDetail,
  RatingObservation,
  SoftwareObservation,
} from "../api/careerTypes";

const flag = (value: boolean | null) =>
  value === null ? "Not reported" : value ? "Yes" : "No";

function RatingGroup({
  title,
  rows,
}: {
  title: string;
  rows: RatingObservation[] | null;
}) {
  const grouped = new Map<string, RatingObservation[]>();
  for (const row of rows ?? [])
    grouped.set(row.element_id, [...(grouped.get(row.element_id) ?? []), row]);
  return (
    <details className="career-group">
      <summary>
        {title}{" "}
        <span>
          {grouped.size
            ? `${grouped.size} source elements`
            : "No data reported"}
        </span>
      </summary>
      {!grouped.size ? (
        <p>
          No data reported in this source. This does not mean the occupation has
          no relevant {title.toLowerCase()}.
        </p>
      ) : (
        <ul className="career-elements">
          {[...grouped].map(([id, observations]) => (
            <li key={id}>
              <h3>{observations[0].name}</h3>
              <p>
                {observations[0].description ??
                  "No element description reported."}
              </p>
              <details>
                <summary>
                  Source observations for {observations[0].name}
                </summary>
                {observations.map((row) => (
                  <div
                    className="career-observation"
                    key={`${row.scale_id}-${row.source_row}`}
                  >
                    <p>
                      <strong>
                        {row.scale_name} ({row.scale_id}):
                      </strong>{" "}
                      {row.recommend_suppress
                        ? "Value withheld: source recommends suppression"
                        : row.value}
                    </p>
                    <p>
                      Updated {row.date} · {row.domain_source}
                    </p>
                    <p>
                      Source: {row.source_file}, row {row.source_row}; element{" "}
                      {row.element_id}
                    </p>
                    <p>
                      Suppression recommended: {flag(row.recommend_suppress)}.
                      Marked not relevant by source: {flag(row.not_relevant)}.
                    </p>
                    <p>
                      Sample size: {row.n ?? "Not reported"}; standard error:{" "}
                      {row.standard_error ?? "Not reported"}; confidence bounds:{" "}
                      {row.lower_ci_bound ?? "Not reported"} to{" "}
                      {row.upper_ci_bound ?? "Not reported"}.
                    </p>
                  </div>
                ))}
              </details>
            </li>
          ))}
        </ul>
      )}
    </details>
  );
}

function SoftwareGroup({ rows }: { rows: SoftwareObservation[] | null }) {
  return (
    <details className="career-group">
      <summary>
        Software skills{" "}
        <span>
          {rows?.length ? `${rows.length} source examples` : "No data reported"}
        </span>
      </summary>
      {!rows?.length ? (
        <p>
          No software-skill data reported in this source. This is not a claim
          that software skills are unnecessary.
        </p>
      ) : (
        <ul className="career-elements">
          {rows.map((row) => (
            <li key={`${row.element_id}-${row.source_row}`}>
              <h3>{row.workplace_example}</h3>
              <p>
                {row.name}:{" "}
                {row.description ?? "No category description reported."}
              </p>
              <p>
                Hot technology: {flag(row.hot_technology)}; in demand:{" "}
                {flag(row.in_demand)}. These are source flags, not current local
                hiring guarantees.
              </p>
              <small>
                Source: {row.source_file}, row {row.source_row}; element{" "}
                {row.element_id}
              </small>
            </li>
          ))}
        </ul>
      )}
    </details>
  );
}

export function OccupationDetails({ career }: { career: CareerDetail }) {
  return (
    <article className="occupation-details">
      <p className="small-muted">
        O*NET-SOC {career.occupation_id} · {career.source_file}
      </p>
      <h2>What the work involves</h2>
      <p>
        {career.description ??
          "No occupation description reported in this source."}
      </p>
      <p className="career-state">
        The sections below describe occupations, not your abilities or
        interests. Values retain different source scales: interest profiles and
        high-point codes, display order, importance and level. They are not
        personal suitability scores and should not be compared across scales. No
        student skill gaps are inferred.
      </p>
      <RatingGroup
        title="Broad career interests"
        rows={career.career_interest_types}
      />
      <RatingGroup
        title="Specific interest areas"
        rows={career.specific_interest_areas}
      />
      <RatingGroup title="Essential skills" rows={career.essential_skills} />
      <RatingGroup
        title="Transferable skills"
        rows={career.transferable_skills}
      />
      <RatingGroup
        title="General work activities"
        rows={career.work_activities}
      />
      <SoftwareGroup rows={career.software_skills} />
      <p className="small-muted">
        All observations above inherit the O*NET source, release and US scope
        shown above. Missing observations or statistics mean no data reported,
        not a negative finding.
      </p>
    </article>
  );
}
