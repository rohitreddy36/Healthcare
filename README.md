# Caretrack — AI Health Advisory (Flask + scikit-learn)

A calm, realistic healthcare assistant. It helps users understand symptoms, take
sensible self-care steps, and decide when professional care may be helpful.

It is **not** a diagnostic tool. Possibilities are shown only at the end, with
clear humility, after practical guidance.

## Features

- **Symptom mode** — natural language input, follow-up symptom selection, severity estimate, and a guidance-first response (Immediate care, Home care, Food & diet, Activity, Relief, When to seek care). Possible concerns are shown only at the very end with a clear non-diagnostic disclaimer.
- **Chatbot** — answers everyday questions like *"Can I exercise?"*, *"What foods help?"*, *"Should I rest?"* using TF-IDF retrieval over a curated Q&A dataset.
- **Document analyzer** — upload a PDF (prescription / lab report) or image; the app extracts text, highlights medicines and measurements, and suggests good questions to ask a clinician.
- **ML trained on a dataset** — `data/symptoms_dataset.csv` (520+ rows across 20 conditions) trains a TF-IDF + Logistic Regression model in `train_model.py`.

## Project structure

```
health_advisor/
├── app.py                  # Flask app + API routes
├── train_model.py          # Trains symptom classifier + chatbot retriever
├── requirements.txt
├── data/
│   ├── build_dataset.py    # Generates the symptom CSV
│   ├── symptoms_dataset.csv
│   ├── guidance.json       # Per-condition guidance content
│   └── qa_pairs.json       # Chatbot Q&A pairs
├── models/                 # Trained models (created by train_model.py)
├── templates/              # Jinja templates (base, index, symptoms, chat, document)
├── static/
│   ├── css/style.css
│   └── js/{main,symptoms,chat,document}.js
└── uploads/                # Uploaded documents (gitignored in production)
```

## Quick start

```bash
# 1. Create a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. (Optional) regenerate the dataset
python data/build_dataset.py

# 4. Train the model (creates models/symptom_model.joblib + qa_model.joblib)
python train_model.py

# 5. Run the app
python app.py
# open http://127.0.0.1:5000
```

### Optional: OCR for image uploads

The document analyzer uses `pytesseract` for image (JPG/PNG/WEBP) OCR. Install
the **Tesseract** binary on your system:

- **macOS:** `brew install tesseract`
- **Ubuntu/Debian:** `sudo apt-get install tesseract-ocr`
- **Windows:** install from https://github.com/UB-Mannheim/tesseract/wiki

PDF text extraction works out of the box via `PyPDF2`.

## Notes

- All processing is local — your symptoms, questions and documents stay on your machine.
- The dataset is intentionally small and educational. To improve accuracy, expand `data/symptoms_dataset.csv` with more rows or replace with a richer dataset (e.g. Kaggle's symptom-disease datasets).
- The app deliberately avoids prescribing medications and avoids leading with a "diagnosis".

## License

MIT — for educational use. Always consult a qualified clinician for medical decisions.
