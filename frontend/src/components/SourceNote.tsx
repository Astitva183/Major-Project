import type { OccupationSource } from "../api/careerTypes";

export function SourceNote({ source }: { source: OccupationSource }) {
  return (
    <aside className="career-source">
      <p>
        <a href={source.source_url}>O*NET® {source.release} Database</a> ·{" "}
        {source.release_date} · {source.publisher}
      </p>
      <p>
        US occupational information. Indian entry requirements and your
        eligibility have not been assessed. Source observations can predate this
        release.
      </p>
      <small>
        Downloaded {source.retrieved_at}. Used under{" "}
        <a href={source.license_url}>CC BY 4.0</a>. Selected data normalized by
        this project; USDOL/ETA has not approved, endorsed or tested these
        modifications. O*NET® is a trademark of USDOL/ETA.
      </small>
    </aside>
  );
}
