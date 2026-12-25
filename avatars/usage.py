"""Per-user token usage dashboard data."""

from avatars.auth import verify_jwt
from avatars.http import HTTPException, Response
from avatars.tokens import count_tokens


def user_usage(db, user_id, headers):
    caller = verify_jwt(headers)
    if caller != user_id:
        raise HTTPException(403, "Token does not belong to this user")

    user_projects = db["projects"].find({"user_id": user_id})
    project_ids = {project["project_id"] for project in user_projects}
    messages_by_project = {project_id: [] for project_id in project_ids}

    for message in db["messages"].find({"user_id": user_id}):
        project_id = message["project_id"]
        if project_id in messages_by_project:
            messages_by_project[project_id].append(message)

    projects = []
    for project in user_projects:
        msgs = messages_by_project[project["project_id"]]
        projects.append({
            "project_id": project["project_id"],
            "messages": len(msgs),
            "tokens": count_tokens([m["text"] for m in msgs]),
        })
    return Response(200, {"user_id": user_id, "projects": projects,
                          "total_tokens": sum(p["tokens"] for p in projects)})
