"""
Train symptom -> condition classifier with TF-IDF + Logistic Regression.
Saves to models/symptom_model.joblib.
"""
import os, json, joblib
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data", "symptoms_dataset.csv")
MODELS_DIR = os.path.join(BASE, "models")
MODEL_PATH = os.path.join(MODELS_DIR, "symptom_model.joblib")
QA_PATH = os.path.join(BASE, "data", "qa_pairs.json")
QA_MODEL_PATH = os.path.join(MODELS_DIR, "qa_model.joblib")

def train_symptom_model():
    df = pd.read_csv(DATA)
    X, y = df["symptoms_text"].astype(str), df["condition"].astype(str)
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    pipe = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=2000, C=4.0, class_weight="balanced", n_jobs=None)),
    ])
    pipe.fit(X_tr, y_tr)
    preds = pipe.predict(X_te)
    acc = accuracy_score(y_te, preds)
    print(f"Symptom model holdout accuracy: {acc:.3f}")
    print(classification_report(y_te, preds, zero_division=0))

    pipe.fit(X, y)  # refit on full data
    os.makedirs(MODELS_DIR, exist_ok=True)
    joblib.dump(pipe, MODEL_PATH)
    print(f"Saved -> {MODEL_PATH}")

def train_qa_model():
    with open(QA_PATH, "r", encoding="utf-8") as f:
        pairs = json.load(f)
    questions = [p["q"] for p in pairs]
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)
    matrix = vec.fit_transform(questions)
    joblib.dump({"vectorizer": vec, "matrix": matrix, "pairs": pairs}, QA_MODEL_PATH)
    print(f"Saved QA retrieval -> {QA_MODEL_PATH}")

if __name__ == "__main__":
    train_symptom_model()
    train_qa_model()
