import re
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import PassiveAggressiveClassifier

SENSATIONAL_WORDS = {
    "breaking", "shocking", "viral", "exclusive", "urgent", "alert",
    "unbelievable", "miracle", "secret", "banned", "hoax", "scam",
    "free", "instant", "guaranteed", "click", "share", "whatsapp",
    "government", "announces", "nationwide", "immediately",
}

TRAINING_SAMPLES = [
    ("Scientists publish peer-reviewed study on climate patterns in Nature journal.", 0),
    ("Local school board approves budget for new library renovation project.", 0),
    ("Researchers at MIT develop efficient battery recycling method.", 0),
    ("World Health Organization releases annual global health statistics report.", 0),
    ("Breaking: Government announces free internet for all citizens starting Monday!", 1),
    ("Viral Post: WhatsApp to charge $5 per month from next week share now!", 1),
    ("Shocking miracle cure doctors don't want you to know about click here!", 1),
    ("Exclusive leaked document proves aliens control the media instantly!", 1),
    ("URGENT ALERT share this before it gets banned unbelievable secret!", 1),
]

_vectorizer = None
_classifier = None


def _get_model():
    global _vectorizer, _classifier
    if _classifier is None:
        texts = [text for text, _ in TRAINING_SAMPLES]
        labels = [label for _, label in TRAINING_SAMPLES]
        _vectorizer = TfidfVectorizer(stop_words="english", max_features=5000)
        X = _vectorizer.fit_transform(texts)
        _classifier = PassiveAggressiveClassifier(max_iter=50, random_state=42)
        _classifier.fit(X, labels)
    return _vectorizer, _classifier


def _count_sensational_words(text):
    words = re.findall(r"[a-zA-Z']+", text.lower())
    found = [w for w in words if w in SENSATIONAL_WORDS]
    return len(found), found[:10]


def _fetch_url_text(url):
    req = Request(url, headers={"User-Agent": "TruthGuardBot/1.0"})
    with urlopen(req, timeout=10) as response:
        html = response.read().decode("utf-8", errors="ignore")
    title_match = re.search(r"<title[^>]*>([^<]+)</title>", html, re.IGNORECASE)
    title = title_match.group(1).strip() if title_match else ""
    body_text = re.sub(r"<[^>]+>", " ", html)
    body_text = re.sub(r"\s+", " ", body_text).strip()
    combined = f"{title}. {body_text[:1500]}" if title else body_text[:1500]
    return combined, title


def _domain_status(url):
    if not url:
        return "N/A (Text Input)"
    try:
        domain = urlparse(url).netloc.lower()
    except Exception:
        return "Invalid URL"
    suspicious = {"bit.ly", "tinyurl.com", "fake-news.example", "spam-archive.net"}
    trusted = {"bbc.com", "reuters.com", "apnews.com", "trustednews.com", "nature.com"}
    if any(s in domain for s in suspicious):
        return "Unverified / Spam Archive"
    if any(t in domain for t in trusted):
        return "Trusted Registry Match"
    return "Neutral / Unknown Domain"


def analyze_text(text, source_url=None):
    text = (text or "").strip()
    if len(text) < 10:
        raise ValueError("Please provide at least 10 characters of text to analyze.")

    vectorizer, classifier = _get_model()
    X = vectorizer.transform([text])
    prediction = int(classifier.predict(X)[0])
    confidence = float(max(classifier.decision_function(X)[0], 0))
    fake_score = min(95, max(55, int(50 + confidence * 15))) if prediction == 1 else min(45, max(5, int(40 - confidence * 10)))

    sensational_count, sensational_found = _count_sensational_words(text)
    if sensational_count >= 5:
        fake_score = min(95, fake_score + 15)
    elif sensational_count >= 3:
        fake_score = min(90, fake_score + 8)

    is_fake = fake_score >= 50
    label = "FAKE" if is_fake else "REAL"
    status_text = "Highly Suspicious (FAKE)" if fake_score >= 75 else (
        "Likely Fake" if is_fake else "Likely Authentic (REAL)"
    )

    snippet = text if len(text) <= 120 else text[:117] + "..."
    input_type = "URL Scan" if source_url else "Text Input"

    return {
        "content": text,
        "snippet": snippet,
        "source_url": source_url,
        "input_type": input_type,
        "fake_score": fake_score,
        "label": label,
        "status_text": status_text,
        "is_fake": is_fake,
        "metrics": {
            "classifier_model": "PassiveAggressive / TF-IDF",
            "sensationalist_words": f"{'High' if sensational_count >= 5 else 'Medium' if sensational_count >= 2 else 'Low'} ({sensational_count} Words)",
            "sensationalist_found": sensational_found,
            "source_domain": _domain_status(source_url),
            "linguistic_pattern_match": f"{fake_score if is_fake else 100 - fake_score}% Match with {'Fake' if is_fake else 'Real'} Corpora",
        },
    }


def analyze_url(url):
    url = (url or "").strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    text, title = _fetch_url_text(url)
    if not text:
        raise ValueError("Could not extract readable content from the URL.")
    result = analyze_text(text, source_url=url)
    if title:
        result["snippet"] = title if len(title) <= 120 else title[:117] + "..."
    return result
