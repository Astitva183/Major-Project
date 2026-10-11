import { useEffect, useState, type FormEvent } from "react";
import { getCareer, listCareers } from "../api/careers";
import type {
  CareerDetailResponse,
  CareerListResponse,
  OccupationSource,
} from "../api/careerTypes";
import { OccupationDetails } from "../components/OccupationDetails";

function browseLink(q: string, page: number) {
  return `#career?${new URLSearchParams({ q, page: String(page) })}`;
}

function SourceNote({ source }: { source: OccupationSource }) {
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

type Loaded = {
  route: string;
  list?: CareerListResponse;
  detail?: CareerDetailResponse;
  error?: string;
};

export function CareerBrowsePage({ route }: { route: string }) {
  const [path, search = ""] = route.split("?");
  const params = new URLSearchParams(search);
  const query = params.get("q") ?? "";
  const rawPage = Number(params.get("page") ?? 1);
  const page =
    Number.isInteger(rawPage) && rawPage >= 1 && rawPage <= 1_000_000
      ? rawPage
      : 1;
  const rawId = path.slice("career".length).replace(/^\//, "");
  let id = rawId;
  try {
    id = decodeURIComponent(rawId);
  } catch {
    /* Backend returns a clear unknown-ID state. */
  }
  const [draft, setDraft] = useState(query);
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    setDraft(query);
  }, [query]);
  useEffect(() => {
    const controller = new AbortController();
    const request = id
      ? getCareer(id, controller.signal)
      : listCareers(query, page, controller.signal);
    request
      .then((response) => {
        if (!controller.signal.aborted)
          setLoaded({
            route,
            ...(id
              ? { detail: response as CareerDetailResponse }
              : { list: response as CareerListResponse }),
          });
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted)
          setLoaded({
            route,
            error:
              error instanceof Error
                ? error.message
                : "Career browsing is unavailable. Please try again.",
          });
      });
    return () => controller.abort();
  }, [route, id, query, page, attempt]);
  const current = loaded?.route === route ? loaded : null;
  const data = current?.list;
  const career = current?.detail?.career;
  const source = data?.source ?? career?.source;

  function searchCareers(event: FormEvent) {
    event.preventDefault();
    window.location.hash = browseLink(draft.trim(), 1);
  }
  function retry() {
    setLoaded(null);
    setAttempt((value) => value + 1);
  }

  return (
    <section
      className="career-page"
      aria-labelledby="career-title"
      aria-busy={!current}
    >
      <header className="page-intro">
        <span className="eyebrow">EXPLORE THE WORK</span>
        <h1 id="career-title">
          {career?.title ?? (id ? "Occupation details" : "Browse careers")}
        </h1>
        <p className="intro">
          Explore occupational facts across disciplines. This catalogue does not
          recommend careers or rate your suitability.
        </p>
      </header>
      {id ? (
        <a className="text-button career-back" href={browseLink(query, page)}>
          ← Back to career search
        </a>
      ) : (
        <form className="career-search" onSubmit={searchCareers}>
          <label htmlFor="career-query">
            Search by occupation title or O*NET-SOC code
            <input
              id="career-query"
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              maxLength={120}
              placeholder="e.g. Nurse, Artist, Agriculture, 23-1011"
            />
          </label>
          <button className="button primary" type="submit">
            Search careers
          </button>
        </form>
      )}
      {!current ? (
        <p role="status" className="career-state">
          Loading occupational information…
        </p>
      ) : null}
      {current?.error ? (
        <div role="alert" className="error-panel">
          <h2>Career information unavailable</h2>
          <p>{current.error}</p>
          <button type="button" className="button primary" onClick={retry}>
            Try again
          </button>
        </div>
      ) : null}
      {source ? <SourceNote source={source} /> : null}
      {data ? (
        <>
          <p role="status">
            {data.total.toLocaleString()} occupations
            {data.query ? ` matching “${data.query}”` : ""}. Ordered
            alphabetically by title, then code.
          </p>
          {!data.items.length ? (
            <div className="career-state">
              <h2>
                {data.total
                  ? "No occupations on this page"
                  : "No matching occupations"}
              </h2>
              <p>Try another title or code, or return to the full catalogue.</p>
              <a href="#career">Browse all careers</a>
            </div>
          ) : (
            <ul className="career-results">
              {data.items.map((item) => (
                <li key={item.occupation_id}>
                  <span className="small-muted">{item.occupation_id}</span>
                  <h2>
                    <a
                      href={`#career/${encodeURIComponent(item.occupation_id)}?${new URLSearchParams({ q: query, page: String(page) })}`}
                    >
                      {item.title}
                    </a>
                  </h2>
                  <p>
                    {item.description ??
                      "No description reported in this source."}
                  </p>
                </li>
              ))}
            </ul>
          )}
          {data.total_pages > 0 ? (
            <nav aria-label="Career result pages" className="career-pagination">
              {data.has_previous ? (
                <a
                  className="button"
                  href={browseLink(query, Math.min(page - 1, data.total_pages))}
                >
                  Previous page
                </a>
              ) : (
                <span />
              )}
              <span>
                Page {data.page} of {data.total_pages}
              </span>
              {data.has_next ? (
                <a className="button" href={browseLink(query, page + 1)}>
                  Next page
                </a>
              ) : (
                <span />
              )}
            </nav>
          ) : null}
        </>
      ) : null}
      {career ? <OccupationDetails career={career} /> : null}
    </section>
  );
}
