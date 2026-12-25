"""Repository for lead-form configurations and lead records."""

from datetime import datetime


CONFIG_FIELDS = ("message_display", "trigger", "bfemail")
INTERNAL_FIELDS = frozenset(
    ("_id", "kind", "deleted_at", "created_at", "updated_at")
)


class ConfigRepo:
    def __init__(self, db):
        self.collection = db["leads"]

    def get_live(self, user_id, project_id):
        return self.collection.find_one(
            {
                "user_id": user_id,
                "project_id": project_id,
                "kind": "config",
                "deleted_at": None,
            }
        )

    def save(self, user_id, project_id, payload):
        unknown_fields = set(payload) - set(CONFIG_FIELDS)
        if unknown_fields:
            raise ValueError(
                "Unknown config fields: "
                + ", ".join(sorted(unknown_fields))
            )

        key = {
            "user_id": user_id.strip(),
            "project_id": project_id.strip(),
            "kind": "config",
            "deleted_at": None,
        }
        changes = {
            field: payload[field]
            for field in CONFIG_FIELDS
            if field in payload
        }
        changes.update(key)
        changes["updated_at"] = datetime.utcnow().isoformat()

        self.collection.update_one(key, {"$set": changes}, upsert=True)
        return self.collection.find_one(key)


class LeadRepo:
    def __init__(self, db):
        self.collection = db["leads"]

    def add(self, form):
        doc = {key: value for key, value in form.items()
               if value is not None and key not in INTERNAL_FIELDS}
        doc["kind"] = "lead"
        doc["created_at"] = datetime.utcnow().isoformat()
        doc["_id"] = self.collection.insert_one(doc)
        return doc

    def list(self, user_id, project_id):
        return self.collection.find(
            {
                "user_id": user_id,
                "project_id": project_id,
                "kind": "lead",
            }
        )
