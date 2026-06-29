import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _ensure_data_dir():
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def _load(filename):
    _ensure_data_dir()
    path = DATA_DIR / filename
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _save(filename, data):
    _ensure_data_dir()
    path = DATA_DIR / filename
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d | %H:%M")


def find_user_by_email(email):
    users = _load("users.json")
    email_lower = email.strip().lower()
    for user in users:
        if user["email"].lower() == email_lower:
            return user
    return None


def create_user(full_name, email, password_hash):
    users = _load("users.json")
    if find_user_by_email(email):
        return None
    user = {
        "id": str(uuid.uuid4()),
        "full_name": full_name.strip(),
        "email": email.strip().lower(),
        "password_hash": password_hash,
        "created_at": _now_iso(),
    }
    users.append(user)
    _save("users.json", users)
    return user


def add_detection(user_id, payload):
    history = _load("history.json")
    record = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "created_at": _now_iso(),
        **payload,
    }
    history.insert(0, record)
    _save("history.json", history)
    return record


def get_history_for_user(user_id):
    history = _load("history.json")
    return [item for item in history if item.get("user_id") == user_id]


def get_detection_by_id(detection_id, user_id=None):
    history = _load("history.json")
    for item in history:
        if item["id"] == detection_id:
            if user_id is None or item.get("user_id") == user_id:
                return item
    return None


def add_feedback(payload):
    feedback_list = _load("feedback.json")
    record = {
        "id": str(uuid.uuid4()),
        "created_at": _now_iso(),
        **payload,
    }
    feedback_list.insert(0, record)
    _save("feedback.json", feedback_list)
    return record
