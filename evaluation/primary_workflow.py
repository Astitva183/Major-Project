"""Replay fictional fixtures offline without overwriting historical verification files."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


def rejection_replay(source):
    import httpx
    from fastapi.testclient import TestClient

    from backend.app.core.config import Settings
    from backend.app.main import create_app

    z = json.loads((source / "workflow.json").read_bytes())
    cfg = Settings(_env_file=None, llm_model="offline", llm_api_key="offline")
    with TestClient(create_app(cfg)) as client:

        def rank():
            return (
                client.post("/recommendations/skills", json=z["fictional"])
                .raise_for_status()
                .json()
            )

        before = rank()
        assert before["suggestions"][0] == z["top"]
        payload = dict(
            strategy="skills_joint",
            generation=before["generation"],
            occupation_id=z["top"]["occupation"]["occupation_id"],
            profile=z["fictional"],
            adult_consent=True,
        )
        for failure in ["quote", "provider_503"]:

            def transport(_, request, mode=failure):
                if mode == "provider_503":
                    return httpx.Response(
                        503, json={"error": {"code": 503, "message": "discard-me"}}
                    )
                options = json.loads(
                    json.loads(request.content)["contents"][0]["parts"][0]["text"]
                )["matches"]
                row = options[0].copy()
                row.pop("category")
                row.update(quote="discard-me", focus="interest")
                text = json.dumps({"claims": [row]})
                return httpx.Response(
                    200,
                    json={
                        "candidates": [
                            {
                                "finishReason": "STOP",
                                "content": {"role": "model", "parts": [{"text": text}]},
                            }
                        ]
                    },
                )

            with patch.object(httpx.HTTPTransport, "handle_request", transport):
                r = client.post("/recommendations/explain", json=payload)
            assert r.status_code == (502 if failure == "quote" else 503)
            assert r.json()["detail"]["diagnostic"] == failure and "discard-me" not in r.text
            assert before == rank()
        print("Rejected forged quote and provider outage, unchanged SK4 ranking.")


def main():
    from evaluation import skills_audit
    from ml.sk4 import verify

    with TemporaryDirectory() as folder:
        root = Path(folder)
        output = root / "sk4"
        output.mkdir()
        source = verify.DOC
        (output / "results.json").write_bytes((source / "results.json").read_bytes())
        with (
            patch.dict(
                os.environ, PROFILE_DB_PATH=str(root / "accounts.sqlite3"), HF_HUB_OFFLINE="1"
            ),
            patch.object(skills_audit, "DOC", root),
            patch.object(verify, "DOC", output),
        ):
            skills_audit.run(False)
            verify.main()
            rejection_replay(source)
        for name in ["resume.json", "workflow.json"]:
            assert (output / name).read_bytes() == (source / name).read_bytes(), name
        print("Archived SK4 fictional résumé and offline explanation workflows reproduced.")


if __name__ == "__main__":
    main()
