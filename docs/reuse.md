# External code, model and dataset reuse register

Record source URL, owner, exact version/revision, license, retrieval date, modifications, purpose and attribution requirements **before** incorporating external code, pretrained artifacts, data or resource text. Check each distribution's actual license; a package's availability is not permission to reuse every associated dataset.

## Foundation dependencies

No external application/template code was copied. React, React DOM, Vite, TypeScript and the React Vite plugin are runtime/build dependencies recorded in `frontend/package.json` and its lock. FastAPI, Uvicorn, Pydantic, Pydantic Settings and development tooling are recorded in `pyproject.toml` and `requirements-dev.lock`. Dependency licenses remain with their respective distributions; no project-wide license has been selected by the author yet.

Official references consulted for implementation:

- [Vite setup and Node requirements](https://vite.dev/guide/)
- [FastAPI CORS configuration](https://fastapi.tiangolo.com/tutorial/cors/)
- [Node official distributions/checksums](https://nodejs.org/dist/)
- [Python Package Index](https://pypi.org/) and [npm registry](https://registry.npmjs.org/) for version resolution.

The compass icon/illustration and CSS are local project assets. There are no remote font/image requests. `data/demo/profile.example.json` is a deliberately synthetic, non-personal validation fixture created for this repository.

## Future assets — none imported yet

| Asset | Required record before use |
| --- | --- |
| O*NET occupation catalogue | Official release URL, license/attribution, release/checksum, field/coverage notes |
| Sentence Transformer model | Hub/source URL, exact revision, model card, license, domain limitations |
| Evidence/resource content | Canonical URL, publisher, rights, retrieval/verification dates, excerpt policy |
| Student–career labels | Consent/access approval, provenance, protected storage location, label protocol |
| GCN/GMF reference code | Original paper and code, exact revision, license, modifications |

Optional dependency names are plans, not evidence that models or datasets were obtained or evaluated. This scaffolding is not derived from a trained recommender.
