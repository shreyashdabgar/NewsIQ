from werkzeug.security import check_password_hash, generate_password_hash

from services import store


def normalize_email(email):
    email = (email or "").strip()
    if email.lower() == "admin":
        return "admin@truthguard.local"
    return email


def authenticate(email, password):
    email = normalize_email(email)
    user = store.find_user_by_email(email)
    if not user or not check_password_hash(user["password_hash"], password):
        return None, "Invalid email or password."
    return user, None


def register_user(full_name, email, password, confirm_password):
    full_name = (full_name or "").strip()
    email = (email or "").strip()
    password = password or ""
    confirm_password = confirm_password or password

    if not full_name or not email or not password:
        return None, "All fields are required."
    if password != confirm_password:
        return None, "Passwords do not match."
    if len(password) < 4:
        return None, "Password must be at least 4 characters."

    user = store.create_user(full_name, email, generate_password_hash(password))
    if not user:
        return None, "An account with this email already exists."
    return user, None


def set_session(session, user):
    session["user_id"] = user["id"]
    session["user_name"] = user["full_name"]
    session["user_email"] = user["email"]
