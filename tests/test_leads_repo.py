import pytest

from avatars.leads_repo import ConfigRepo, LeadRepo


def test_get_live_returns_live_config(db):
    doc = ConfigRepo(db).get_live("u1", "p1")

    assert doc["_id"] == 2
    assert doc["kind"] == "config"
    assert doc["deleted_at"] is None


def test_get_live_excludes_deleted_and_lead_documents(db):
    repo = ConfigRepo(db)

    assert repo.get_live("u1", "p2") is None
    assert repo.get_live("u1", "p3") is None
    assert repo.get_live("u1", "p1")["kind"] == "config"


def test_get_live_returns_none_for_missing_config(db):
    assert ConfigRepo(db).get_live("u1", "missing") is None


def test_save_updates_live_config_and_returns_raw_document(db):
    saved = ConfigRepo(db).save(
        " u1 ",
        " p1 ",
        {"message_display": "Updated", "trigger": False},
    )

    assert saved["_id"] == 2
    assert saved["message_display"] == "Updated"
    assert saved["trigger"] is False
    assert saved["kind"] == "config"
    assert saved["deleted_at"] is None
    assert isinstance(saved["updated_at"], str)


def test_save_upserts_live_config(db):
    saved = ConfigRepo(db).save(
        "u1",
        "p5",
        {"message_display": "New", "trigger": True, "bfemail": False},
    )

    assert saved["_id"] is not None
    assert saved["user_id"] == "u1"
    assert saved["project_id"] == "p5"
    assert saved["kind"] == "config"
    assert saved["deleted_at"] is None


@pytest.mark.parametrize(
    "field",
    ["user_id", "project_id", "_id", "kind", "deleted_at", "created_at", "unknown"],
)
def test_save_rejects_unknown_fields_before_write(db, field):
    collection = db["leads"]
    before = [dict(doc) for doc in collection.docs]

    with pytest.raises(ValueError, match="Unknown config fields"):
        ConfigRepo(db).save("u1", "p5", {field: "client-value"})

    assert collection.docs == before


def test_lead_add_returns_inserted_document_with_repository_fields(db):
    lead = LeadRepo(db).add(
        {
            "user_id": "u2",
            "project_id": "p9",
            "name": "Zed",
            "email": "z@example.com",
            "phone": None,
            "_id": 1,
            "kind": "config",
            "deleted_at": "client-value",
        }
    )

    assert lead["_id"] is not None
    assert lead["kind"] == "lead"
    assert isinstance(lead["created_at"], str)
    assert lead["name"] == "Zed"
    assert lead["email"] == "z@example.com"
    assert "phone" not in lead
    assert lead["_id"] in [doc["_id"] for doc in db["leads"].docs]


def test_lead_list_filters_user_project_and_kind(db):
    docs = LeadRepo(db).list("u1", "p1")

    assert [doc["_id"] for doc in docs] == [1]
    assert all(doc["kind"] == "lead" for doc in docs)
    assert all(doc["user_id"] == "u1" for doc in docs)
    assert all(doc["project_id"] == "p1" for doc in docs)


def test_lead_list_does_not_include_configs(db):
    docs = LeadRepo(db).list("u1", "p1")

    assert docs
    assert all(doc["kind"] == "lead" for doc in docs)


def test_added_lead_is_visible_to_list(db):
    repo = LeadRepo(db)
    lead = repo.add(
        {"user_id": "u2", "project_id": "p9", "name": "Zed"}
    )

    listed = repo.list("u2", "p9")

    assert lead["_id"] in [doc["_id"] for doc in listed]
