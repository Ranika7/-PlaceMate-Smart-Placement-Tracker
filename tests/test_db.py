import pytest

from database import db


@pytest.fixture(autouse=True)
def temp_db(tmp_path):
    token = db.active_db.set(tmp_path / "test.db")
    db.create_table()
    db.add_application("Acme", "SDE", "", "Internship",
                       "2026-12-01", None, "", "", "Applied")
    db.add_reminder(1, "2026-12-30", "Follow-up", "Email HR")
    yield
    db.active_db.reset(token)


def test_undo_restores_reminder():
    before = db.get_reminders()
    db.delete_reminder(1)
    assert db.get_reminders() == []
    db.undo_last_delete()
    assert db.get_reminders() == before


def test_delete_application_cascades_and_undo_restores():
    before = db.get_reminders()
    db.delete_application(1)
    assert db.get_reminders() == []
    db.undo_last_delete()
    assert db.get_reminders() == before
