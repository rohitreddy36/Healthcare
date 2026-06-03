"""
Symptom dataset generator.
Creates data/symptoms_dataset.csv with realistic symptom -> condition rows.
Each condition has many symptom-combination variants so the TF-IDF + LogReg
model has enough signal to generalize across free-text user input.
"""
import csv, os, itertools, random
random.seed(42)

# condition -> (core_symptoms, optional_symptoms)
CONDITIONS = {
    "Common Cold": (
        ["runny nose", "sneezing", "nasal congestion", "sore throat", "mild cough"],
        ["low fever", "mild headache", "fatigue", "watery eyes", "post nasal drip"],
    ),
    "Seasonal Flu": (
        ["fever", "body pain", "chills", "fatigue", "headache", "dry cough"],
        ["sore throat", "runny nose", "loss of appetite", "weakness", "sweating"],
    ),
    "Migraine": (
        ["throbbing headache", "sensitivity to light", "nausea", "one sided head pain"],
        ["vomiting", "blurred vision", "sensitivity to sound", "fatigue", "dizziness"],
    ),
    "Tension Headache": (
        ["headache", "tight band feeling", "neck stiffness", "shoulder tightness"],
        ["fatigue", "trouble concentrating", "mild nausea", "eye strain"],
    ),
    "Acid Reflux": (
        ["heartburn", "chest burning", "sour taste", "burping", "stomach discomfort"],
        ["throat irritation", "cough at night", "nausea", "bloating"],
    ),
    "Gastritis": (
        ["stomach pain", "burning stomach", "nausea", "loss of appetite", "bloating"],
        ["vomiting", "indigestion", "feeling full quickly", "belching"],
    ),
    "Food Poisoning": (
        ["vomiting", "diarrhea", "stomach cramps", "nausea", "fever"],
        ["weakness", "dehydration", "headache", "body ache", "loss of appetite"],
    ),
    "Viral Fever": (
        ["fever", "body pain", "weakness", "headache", "fatigue"],
        ["sore throat", "chills", "loss of appetite", "joint pain", "mild cough"],
    ),
    "Allergic Rhinitis": (
        ["sneezing", "itchy nose", "runny nose", "itchy eyes", "watery eyes"],
        ["nasal congestion", "post nasal drip", "throat itch", "cough"],
    ),
    "Sinusitis": (
        ["facial pain", "nasal congestion", "thick nasal discharge", "headache"],
        ["reduced smell", "fever", "cough", "ear pressure", "fatigue"],
    ),
    "Bronchitis": (
        ["persistent cough", "mucus production", "chest discomfort", "fatigue"],
        ["mild fever", "wheezing", "shortness of breath", "sore throat"],
    ),
    "Pharyngitis": (
        ["sore throat", "pain while swallowing", "throat redness", "mild fever"],
        ["swollen glands", "hoarseness", "cough", "headache"],
    ),
    "Dehydration": (
        ["thirst", "dry mouth", "dark urine", "fatigue", "dizziness"],
        ["headache", "weakness", "reduced urination", "light headedness"],
    ),
    "Anxiety Response": (
        ["chest tightness", "rapid heartbeat", "restlessness", "shallow breathing"],
        ["sweating", "nausea", "trembling", "trouble sleeping", "racing thoughts"],
    ),
    "Insomnia Pattern": (
        ["trouble sleeping", "waking at night", "tiredness during day", "irritability"],
        ["difficulty concentrating", "mood changes", "low energy", "headache"],
    ),
    "Lower Back Strain": (
        ["lower back pain", "stiffness", "pain with movement", "muscle tightness"],
        ["pain after sitting", "discomfort bending", "mild leg ache"],
    ),
    "Conjunctivitis": (
        ["red eyes", "eye itching", "watery eyes", "eye discharge"],
        ["gritty feeling", "swollen eyelids", "light sensitivity"],
    ),
    "Ear Infection (mild)": (
        ["ear pain", "ear pressure", "reduced hearing", "ear fullness"],
        ["mild fever", "irritability", "fluid sensation", "headache"],
    ),
    "Heat Exhaustion": (
        ["heavy sweating", "weakness", "dizziness", "nausea", "headache"],
        ["muscle cramps", "fast pulse", "cool clammy skin", "fatigue"],
    ),
    "Menstrual Discomfort": (
        ["lower abdominal cramps", "back pain", "bloating", "fatigue"],
        ["mood changes", "headache", "breast tenderness", "nausea"],
    ),
}

def variants(core, optional, n=20):
    rows = []
    for _ in range(n):
        k_core = random.randint(max(2, len(core)-2), len(core))
        k_opt = random.randint(0, min(3, len(optional)))
        chosen = random.sample(core, k_core) + random.sample(optional, k_opt)
        random.shuffle(chosen)
        rows.append(", ".join(chosen))
    # also include the pure core
    rows.append(", ".join(core))
    return rows

def main():
    out = os.path.join(os.path.dirname(__file__), "symptoms_dataset.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["symptoms_text", "condition"])
        for cond, (core, opt) in CONDITIONS.items():
            for text in variants(core, opt, n=25):
                w.writerow([text, cond])
    print(f"Wrote dataset to {out}")

if __name__ == "__main__":
    main()
