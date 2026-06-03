"""
AI Health Advisory — Flask app
- Symptom understanding (TF-IDF + LogReg, trained on data/symptoms_dataset.csv)
- Follow-up symptom selection driven by guidance.json
- Guidance-first response (immediate, home care, diet, activity, relief, when to seek)
- Possible Concerns shown ONLY at the end (not a diagnosis)
- Chatbot via TF-IDF retrieval over data/qa_pairs.json
- Document analyzer (PDF / image) with basic extraction
"""
from __future__ import annotations
import os, re, json, io
from typing import Any
import joblib
import numpy as np
from flask import Flask, render_template, request, jsonify, redirect, url_for
from werkzeug.utils import secure_filename

BASE = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE, "models")
DATA_DIR = os.path.join(BASE, "data")
UPLOAD_DIR = os.path.join(BASE, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_EXT = {"pdf", "png", "jpg", "jpeg", "webp", "txt"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB

# ---------- Load model + data ----------
def _load_or_train():
    sym_path = os.path.join(MODELS_DIR, "symptom_model.joblib")
    qa_path = os.path.join(MODELS_DIR, "qa_model.joblib")
    try:
        return joblib.load(sym_path), joblib.load(qa_path)
    except Exception as e:
        print(f"[health_advisor] Model load failed ({e}); retraining...")
        import subprocess, sys as _sys
        subprocess.check_call([_sys.executable, os.path.join(BASE, "train_model.py")])
        return joblib.load(sym_path), joblib.load(qa_path)

SYMPTOM_MODEL, QA_BUNDLE = _load_or_train()
with open(os.path.join(DATA_DIR, "guidance.json"), "r", encoding="utf-8") as f:
    GUIDANCE: dict[str, Any] = json.load(f)

@app.errorhandler(Exception)
def _json_errors(e):
    import traceback
    traceback.print_exc()
    code = getattr(e, "code", 500)
    code = code if isinstance(code, int) else 500
    if request.path.startswith("/api/"):
        return jsonify({"error": f"{type(e).__name__}: {e}"}), code
    return (f"<h1>Error</h1><pre>{type(e).__name__}: {e}</pre>", code)

CONDITIONS = list(SYMPTOM_MODEL.classes_)

# ---------- Helpers ----------
def normalize(text: str) -> str:
    text = (text or "").lower().strip()
    text = re.sub(r"[^a-z0-9,\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text

def predict_conditions(symptom_text: str, top_k: int = 3) -> list[dict]:
    text = normalize(symptom_text)
    if not text:
        return []
    probs = SYMPTOM_MODEL.predict_proba([text])[0]
    order = np.argsort(probs)[::-1][:top_k]
    return [
        {"condition": CONDITIONS[i], "confidence": round(float(probs[i]) * 100, 1)}
        for i in order
    ]

def suggest_follow_up_symptoms(top_conditions: list[dict], user_text: str) -> list[str]:
    """Pull a unique list of related symptoms from the top conditions' guidance."""
    user_words = set(normalize(user_text).replace(",", " ").split())
    seen, out = set(), []
    for c in top_conditions:
        for s in GUIDANCE.get(c["condition"], {}).get("follow_up", []):
            key = s.lower()
            if key in seen:
                continue
            # don't re-ask what user already wrote
            if all(w in user_words for w in key.split()):
                continue
            seen.add(key)
            out.append(s)
    return out[:10]

def estimate_severity(selected: list[str], extras: dict) -> str:
    red_flags = {
        "difficulty breathing", "shortness of breath", "chest pain",
        "blood", "confusion", "fainting", "very high fever",
        "cannot keep fluids", "severe pain",
    }
    text_blob = " ".join(selected).lower() + " " + " ".join(str(v) for v in extras.values()).lower()
    for rf in red_flags:
        if rf in text_blob:
            return "high"
    if extras.get("duration_days", 0) and int(extras["duration_days"]) >= 5:
        return "moderate"
    if len(selected) >= 5:
        return "moderate"
    return "low"

def build_guidance(top_conditions: list[dict]) -> dict:
    """Merge guidance from top conditions, preferring the top-1 but enriching."""
    if not top_conditions:
        return {}
    primary = GUIDANCE.get(top_conditions[0]["condition"], {})
    merged = json.loads(json.dumps(primary))  # deep copy
    # Add a couple of items from secondary conditions that aren't already there
    for c in top_conditions[1:]:
        g = GUIDANCE.get(c["condition"], {})
        for key in ("immediate", "home_care", "relief"):
            existing = set(s.lower() for s in merged.get(key, []))
            for item in g.get(key, [])[:2]:
                if item.lower() not in existing:
                    merged.setdefault(key, []).append(item)
                    existing.add(item.lower())
    return merged

# ---------- Routes ----------
@app.get("/")
def home():
    return render_template("index.html")

@app.get("/symptoms")
def symptoms_page():
    return render_template("symptoms.html")

@app.post("/api/symptoms/analyze")
def api_symptoms_analyze():
    payload = request.get_json(silent=True) or {}
    text = (payload.get("text") or "").strip()
    if not text:
        return jsonify({"error": "Please describe what you're feeling."}), 400
    top = predict_conditions(text, top_k=3)
    follow_up = suggest_follow_up_symptoms(top, text)
    return jsonify({
        "echo": text,
        "top_conditions": top,            # used internally; UI does NOT show yet
        "follow_up_symptoms": follow_up,  # checkboxes for next step
    })

@app.post("/api/symptoms/guidance")
def api_symptoms_guidance():
    payload = request.get_json(silent=True) or {}
    initial_text = (payload.get("text") or "").strip()
    selected: list[str] = [s for s in (payload.get("selected") or []) if isinstance(s, str)]
    extras = payload.get("extras") or {}

    combined_text = (initial_text + ", " + ", ".join(selected)).strip(", ")
    top = predict_conditions(combined_text, top_k=3)
    guidance = build_guidance(top)
    severity = estimate_severity(selected + [initial_text], extras)

    return jsonify({
        "severity": severity,
        "guidance": guidance,
        "top_conditions": top,
        "disclaimer": "This is general guidance, not a diagnosis. If anything worries you, please speak with a qualified clinician.",
    })

# ---------- Chatbot ----------
@app.get("/chat")
def chat_page():
    return render_template("chat.html")

@app.post("/api/chat")
def api_chat():
    payload = request.get_json(silent=True) or {}
    q = (payload.get("message") or "").strip()
    if not q:
        return jsonify({"error": "Please enter a question."}), 400

    vec = QA_BUNDLE["vectorizer"]
    matrix = QA_BUNDLE["matrix"]
    pairs = QA_BUNDLE["pairs"]

    qv = vec.transform([normalize(q)])
    sims = (matrix @ qv.T).toarray().ravel()
    best_idx = int(np.argmax(sims))
    best_score = float(sims[best_idx])

    if best_score < 0.18:
        answer = (
            "I want to be careful and not guess. Could you rephrase, or share a bit more? "
            "For specific medical decisions, especially anything urgent or unusual for you, "
            "please consult a qualified clinician."
        )
        matched = None
    else:
        answer = pairs[best_idx]["a"]
        matched = pairs[best_idx]["q"]

    # Suggest related questions
    related = []
    if best_score > 0.05:
        top_idx = np.argsort(sims)[::-1][1:4]
        related = [pairs[i]["q"] for i in top_idx if sims[i] > 0.1]

    return jsonify({"answer": answer, "matched": matched, "related": related})

# ---------- Document analyzer ----------
@app.get("/document")
def document_page():
    return render_template("document.html")

def extract_text_from_pdf(path: str) -> str:
    try:
        from PyPDF2 import PdfReader
        reader = PdfReader(path)
        return "\n".join((p.extract_text() or "") for p in reader.pages)
    except Exception as e:
        return f"[PDF extraction failed: {e}]"

def extract_text_from_image(path: str) -> str:
    try:
        import pytesseract
        from PIL import Image
        return pytesseract.image_to_string(Image.open(path))
    except Exception as e:
        return ("[Image OCR is unavailable. Install Tesseract OCR and the pytesseract "
                f"package to enable it. Details: {e}]")

MED_HINTS = [
    "tablet", "tab", "capsule", "cap", "syrup", "mg", "ml", "mcg",
    "twice", "once", "daily", "bd", "tds", "od", "qid", "after food",
    "before food", "morning", "night",
]
MEASUREMENT_RE = re.compile(
    r"\b([A-Za-z][A-Za-z0-9 /()-]{1,30}?)\s*[:\-]?\s*"
    r"(\d+(?:\.\d+)?)\s*"
    r"(mg/dl|mmol/l|g/dl|%|mmHg|bpm|/cumm|cells/mcL|IU/L|U/L|ng/ml|pg/ml|mEq/L)\b",
    re.IGNORECASE,
)

def analyze_document_text(text: str) -> dict:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    medicines = []
    for ln in lines:
        low = ln.lower()
        if any(h in low for h in MED_HINTS):
            medicines.append(ln)

    measurements = []
    for m in MEASUREMENT_RE.finditer(text):
        name, value, unit = m.group(1).strip(), m.group(2), m.group(3)
        if len(name) < 2:
            continue
        measurements.append({"name": name, "value": value, "unit": unit})

    questions = [
        "What is the main finding I should focus on?",
        "Are any results outside the normal range, and by how much?",
        "What lifestyle or dietary changes do you recommend?",
        "When should I schedule a follow-up or repeat test?",
        "Are there side effects or interactions I should watch for with the prescribed medicines?",
    ]

    summary = (
        "This document was processed locally. The highlights below are extracted from the text — "
        "they are not a diagnosis. Please review them with your clinician for interpretation."
    )

    return {
        "summary": summary,
        "medicines": medicines[:25],
        "measurements": measurements[:50],
        "questions": questions,
        "raw_preview": text[:1200],
    }

@app.post("/api/document/analyze")
def api_document_analyze():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded."}), 400
    f = request.files["file"]
    if not f.filename:
        return jsonify({"error": "Empty filename."}), 400
    ext = f.filename.rsplit(".", 1)[-1].lower()
    if ext not in ALLOWED_EXT:
        return jsonify({"error": f"Unsupported file type: .{ext}"}), 400

    safe = secure_filename(f.filename)
    path = os.path.join(UPLOAD_DIR, safe)
    f.save(path)

    if ext == "pdf":
        text = extract_text_from_pdf(path)
    elif ext == "txt":
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            text = fh.read()
    else:
        text = extract_text_from_image(path)

    result = analyze_document_text(text or "")
    return jsonify(result)

@app.errorhandler(413)
def too_large(_):
    return jsonify({"error": "File too large (max 16 MB)."}), 413

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
