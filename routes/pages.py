from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from services import auth_helpers, detector, store

pages_bp = Blueprint("pages", __name__)


def login_required_page(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in to continue.", "error")
            return redirect(url_for("pages.login"))
        return f(*args, **kwargs)

    return decorated


@pages_bp.route("/")
def home():
    return render_template("index.html")


@pages_bp.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("pages.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        user, error = auth_helpers.authenticate(email, password)
        if error:
            flash(error, "error")
        else:
            auth_helpers.set_session(session, user)
            flash(f"Welcome back, {user['full_name']}!", "success")
            return redirect(url_for("pages.dashboard"))

    return render_template("login.html")


@pages_bp.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("pages.dashboard"))

    if request.method == "POST":
        user, error = auth_helpers.register_user(
            request.form.get("full_name"),
            request.form.get("email"),
            request.form.get("password"),
            request.form.get("confirm_password"),
        )
        if error:
            flash(error, "error")
        else:
            auth_helpers.set_session(session, user)
            flash("Account created successfully!", "success")
            return redirect(url_for("pages.dashboard"))

    return render_template("registration.html")


@pages_bp.route("/dashboard", methods=["GET", "POST"])
@login_required_page
def dashboard():
    if request.method == "POST":
        mode = request.form.get("mode", "text")
        try:
            if mode == "url":
                url = request.form.get("url", "").strip()
                result = detector.analyze_url(url)
            else:
                text = request.form.get("text", "").strip()
                result = detector.analyze_text(text)
            record = store.add_detection(session["user_id"], result)
            return redirect(url_for("pages.result", detection_id=record["id"]))
        except ValueError as exc:
            flash(str(exc), "error")
        except Exception as exc:
            flash(f"Analysis failed: {exc}", "error")

    return render_template(
        "dashboard.html",
        user=session.get("user_name"),
        mode=request.form.get("mode", "text"),
        text_value=request.form.get("text", ""),
        url_value=request.form.get("url", ""),
    )


@pages_bp.route("/welcome")
@login_required_page
def welcome():
    return redirect(url_for("pages.dashboard"))


@pages_bp.route("/features")
def features():
    return render_template("features.html")


@pages_bp.route("/how")
def how_it_works():
    return render_template("how.html")


@pages_bp.route("/history")
@login_required_page
def history():
    items = store.get_history_for_user(session["user_id"])
    return render_template("history.html", history=items, user=session.get("user_name"))


@pages_bp.route("/feedback", methods=["GET", "POST"])
def feedback():
    if request.method == "POST":
        category = request.form.get("category", "").strip()
        rating = request.form.get("rating")
        comments = request.form.get("comments", "").strip()
        username = request.form.get("username", "").strip() or session.get("user_name") or "Anonymous"

        if not category or not comments or not rating:
            flash("Category, rating, and comments are required.", "error")
        else:
            store.add_feedback({
                "username": username,
                "category": category,
                "rating": int(rating),
                "comments": comments,
                "user_id": session.get("user_id"),
            })
            flash("Thank you for your feedback!", "success")
            return redirect(url_for("pages.feedback"))

    return render_template("feedback.html", user=session.get("user_name"))


@pages_bp.route("/result")
@pages_bp.route("/result/<detection_id>")
@login_required_page
def result(detection_id=None):
    record = None
    if detection_id:
        record = store.get_detection_by_id(detection_id, session["user_id"])
        if not record:
            flash("Analysis record not found.", "error")
            return redirect(url_for("pages.history"))

    return render_template(
        "result.html",
        record=record,
        user=session.get("user_name"),
    )


@pages_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("pages.home"))


@pages_bp.route("/<path:filename>.html")
def legacy_html_redirect(filename):
    route_map = {
        "index": "pages.home",
        "login": "pages.login",
        "registration": "pages.register",
        "register": "pages.register",
        "features": "pages.features",
        "how": "pages.how_it_works",
        "history": "pages.history",
        "feedback": "pages.feedback",
        "result": "pages.result",
        "dashboard": "pages.dashboard",
    }
    endpoint = route_map.get(filename)
    if endpoint:
        return redirect(url_for(endpoint))
    return redirect(url_for("pages.home"))
