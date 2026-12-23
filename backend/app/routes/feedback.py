"""Opt-in evaluations tied to owned records. Never training labels."""

import time

from fastapi import APIRouter, HTTPException, Request

from backend.app.routes.accounts import private
from backend.app.schemas.feedback import SavedFeedback

router = APIRouter(prefix="/account/feedback", tags=["feedback"])


@router.post("")
def feedback(payload: SavedFeedback, request: Request):
    with private(request, True) as (user, _):
        if not payload.evaluation_consent:
            raise HTTPException(403, "Explicit evaluation consent required.")
        row = user.item(payload.item)
        expected = "recommendation" if payload.target == "explanation" else payload.target
        if row["kind"] != expected:
            raise HTTPException(422, "Feedback does not match this item.")
        user.consent("feedback", True)
        user.execute(
            """INSERT OR REPLACE INTO feedback VALUES(?,?,?,?,?,?,?,?,?,?)""",
            payload.item,
            payload.target,
            payload.rating,
            payload.comment,
            row["strategy"],
            row["version"],
            row["generation"],
            "v1",
            int(time.time()),
        )
    return {"saved": True}


@router.post("/withdraw")
def withdraw(request: Request):
    with private(request) as (user, _):
        user.consent("feedback", False)
    return {"removed": True}
