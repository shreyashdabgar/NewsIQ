from functools import wraps

from flask import Blueprint, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from services import auth_helpers, detector, store

api_bp = Blueprint("api", __name__, url_prefix="/api")


def seed_default_user():
    if not store.find_user_by_email("admin@truthguard.local"):
        store.create_user(
            "Admin User",
            "admin@truthguard.local",
            generate_password_hash("1234"),
        )


def login_required_api(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"success": False, "error": "Authentication required."}), 401
        return f(*args, **kwargs)

    return decorated


@api_bp.route("/auth/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or request.form
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""
    confirm = data.get("confirm_password") or password

    if not full_name or not email or not password:
        return jsonify({"success": False, "error": "All fields are required."}), 400
    if password != confirm:
        return jsonify({"success": False, "error": "Passwords do not match."}), 400
    if len(password) < 4:
        return jsonify({"success": False, "error": "Password must be at least 4 characters."}), 400

    user = store.create_user(full_name, email, generate_password_hash(password))
    if not user:
        return jsonify({"success": False, "error": "An account with this email already exists."}), 409

    session["user_id"] = user["id"]
    session["user_name"] = user["full_name"]
    session["user_email"] = user["email"]
    return jsonify({
        "success": True,
        "message": "Account created successfully.",
        "user": {"id": user["id"], "full_name": user["full_name"], "email": user["email"]},
    })
 

@api_bp.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or request.form
    email = (data.get("email") or data.get("username") or "").strip()
    if email.lower() == "admin":
        email = "admin@truthguard.local"
    password = data.get("password") or ""

    user, error = auth_helpers.authenticate(email, password)
    if error:
        return jsonify({"success": False, "error": error}), 401

    auth_helpers.set_session(session, user)
    return jsonify({
        "success": True,
        "message": "Logged in successfully.",
        "user": {"id": user["id"], "full_name": user["full_name"], "email": user["email"]},
    })


@api_bp.route("/auth/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"success": True, "message": "Logged out successfully."})


@api_bp.route("/auth/me", methods=["GET"])
def me():
    if "user_id" not in session:
        return jsonify({"success": True, "authenticated": False, "user": None})
    return jsonify({
        "success": True,
        "authenticated": True,
        "user": {
            "id": session["user_id"],
            "full_name": session.get("user_name"),
            "email": session.get("user_email"),
        },
    })


@api_bp.route("/analyze/text", methods=["POST"])
@login_required_api
def analyze_text():
    data = request.get_json(silent=True) or request.form
    text = data.get("text") or data.get("content") or ""
    try:
        result = detector.analyze_text(text)
        record = store.add_detection(session["user_id"], result)
        return jsonify({"success": True, "result": record})
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"success": False, "error": f"Analysis failed: {exc}"}), 500


@api_bp.route("/analyze/url", methods=["POST"])
@login_required_api
def analyze_url():
    data = request.get_json(silent=True) or request.form
    url = data.get("url") or ""
    try:
        result = detector.analyze_url(url)
        record = store.add_detection(session["user_id"], result)
        return jsonify({"success": True, "result": record})
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"success": False, "error": f"URL scan failed: {exc}"}), 500


@api_bp.route("/history", methods=["GET"])
@login_required_api
def history_list():
    items = store.get_history_for_user(session["user_id"])
    return jsonify({"success": True, "history": items})


@api_bp.route("/history/<detection_id>", methods=["GET"])
@login_required_api
def history_detail(detection_id):
    item = store.get_detection_by_id(detection_id, session["user_id"])
    if not item:
        return jsonify({"success": False, "error": "Record not found."}), 404
    return jsonify({"success": True, "result": item})


@api_bp.route("/feedback", methods=["POST"])
def submit_feedback():
    data = request.get_json(silent=True) or request.form
    category = (data.get("category") or "").strip()
    rating = data.get("rating")
    comments = (data.get("comments") or "").strip()
    username = (data.get("username") or session.get("user_name") or "Anonymous").strip()

    if not category or not comments or rating is None:
        return jsonify({"success": False, "error": "Category, rating, and comments are required."}), 400

    record = store.add_feedback({
        "username": username,
        "category": category,
        "rating": int(rating),
        "comments": comments,
        "user_id": session.get("user_id"),
    })
    return jsonify({"success": True, "message": "Thank you for your feedback!", "feedback": record})


@api_bp.route("/features", methods=["GET"])
def features():
    return jsonify({
        "success": True,
        "features": [
            {
                "id": "nlp",
                "title": "Natural Language Processing (NLP)",
                "description": "Breaks down text for structural integrity, lexical complexity, and contextual abnormalities.",
                "icon": "📝",
                "badges": ["TF-IDF Vectorizer", "Tokenization", "Stopwords Removal"],
            },
            {
                "id": "url-scan",
                "title": "Live URL Source Cross-Scanning",
                "description": "Crawls article links, parses headlines, and checks domains against disinformation patterns.",
                "icon": "🌐",
                "badges": ["Web Scraping", "Domain Authority Check", "Blacklist Database"],
            },
            {
                "id": "ml",
                "title": "Predictive Machine Learning Classifier",
                "description": "Pre-trained binary classifiers generate prediction labels with deception risk metrics.",
                "icon": "🧠",
                "badges": ["PassiveAggressive Classifier", "Naive Bayes", "Logistic Regression"],
            },
        ],
    })
 

@api_bp.route("/how-it-works", methods=["GET"])
def how_it_works():
    return jsonify({
        "success": True,
        "steps": [
            {"step": 1, "title": "Article Submission", "icon": "📥",
             "description": "Submit text or a live URL through the dashboard."},
            {"step": 2, "title": "NLP Data Pre-processing", "icon": "⚙️",
             "description": "Tokenization, lowercase conversion, and stopword removal."},
            {"step": 3, "title": "Vectorization (TF-IDF)", "icon": "📐",
             "description": "Term frequency weightings map text to feature vectors."},
            {"step": 4, "title": "Machine Learning Classification", "icon": "🧠",
             "description": "PassiveAggressive classifier predicts REAL or FAKE."},
            {"step": 5, "title": "Output Metric Generation", "icon": "📊",
             "description": "Risk scores and classification labels are returned."},
        ],
    })
