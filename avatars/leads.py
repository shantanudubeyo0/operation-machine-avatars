"""Lead-form config and lead records (one collection, two kinds of document)."""

from avatars.auth import verify_jwt
from avatars.http import HTTPException, Response
from avatars.leads_repo import ConfigRepo, LeadRepo


def find_lead(db, user_id, project_id):
    return ConfigRepo(db).get_live(user_id, project_id)


def get_data_lead(db, user_id, project_id):
    """Public: the lead-form config the widget needs to render."""
    try:
        doc = find_lead(db, user_id, project_id)
        if not doc:
            raise HTTPException(404, "No data found for the given user_id and project_id")
        doc["id"] = str(doc.pop("_id"))
        return Response(200, doc)
    except Exception as exc:
        raise HTTPException(404, f"Failed to fetch data: {exc}")


def save_data(db, payload, headers):
    """Protected: create or update the lead-form config for a project."""
    caller = verify_jwt(headers)
    user_id = payload["user_id"].strip()
    if caller != user_id:
        raise HTTPException(403, "Token does not belong to this user")
    project_id = payload["project_id"].strip()
    repo_payload = {k: v for k, v in payload.items()
                    if k not in ("user_id", "project_id")}
    saved = ConfigRepo(db).save(user_id, project_id, repo_payload)
    saved["id"] = str(saved.pop("_id"))
    try:
        return Response(200, saved)
    except Exception as exc:
        raise HTTPException(500, f"Failed to process request: {exc}")


def add_lead(db, form):
    """Public: a visitor submits the lead form."""
    doc = LeadRepo(db).add(form)
    doc["id"] = str(doc.pop("_id"))
    return Response(200, doc)


def fetch_lead_data(db, user_id, project_id):
    """Owner only: list captured lead records (contains personal data)."""
    docs = LeadRepo(db).list(user_id, project_id)
    return Response(200, [{**{k: v for k, v in d.items() if k != "_id"}, "id": str(d["_id"])}
                          for d in docs])
