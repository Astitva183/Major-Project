"""Replay fictional fixtures offline without overwriting historical verification files."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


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
        for name in ["resume.json", "workflow.json"]:
            assert (output / name).read_bytes() == (source / name).read_bytes(), name
        print("Archived SK4 fictional résumé and offline explanation workflows reproduced.")


if __name__ == "__main__":
    main()
