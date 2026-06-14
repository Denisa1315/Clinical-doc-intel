import os
import urllib.request
import pandas as pd
import numpy as np
import json
from typing import Dict, List, Any
import sys

# Add backend app directory to sys.path so we can import services
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.services.nlp_engine import nlp_engine
from app.services.knowledge_base import knowledge_base
from app.services.label_generator import WeakSupervisionLabelGenerator

MTSAMPLES_URL = "https://raw.githubusercontent.com/singla007/MTSamples/main/mtsamples.csv"
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

def download_file(url: str, dest_path: str):
    print(f"Downloading {url} to {dest_path}...")
    urllib.request.urlretrieve(url, dest_path)
    print("Download completed.")

def generate_synthetic_samples() -> List[Dict[str, Any]]:
    """
    Generates high-fidelity clinical transcripts to guarantee coverage of all documentation gaps, 
    quality levels, and risk categories.
    """
    templates = [
        # Chest Pain templates
        {
            "symptom": "chest pain",
            "base_text": "Patient is a 55-year-old male presenting with {severity} chest pain for {duration}. The pain {radiation} and is {trigger}. He reports {associated} and has a {history}.",
            "fillers": {
                "severity": ["severe", "mild", "moderate", "crushing", "excruciating"],
                "duration": ["3 days", "2 hours", "1 week", "since last night", "acute onset"],
                "radiation": ["radiating to left arm", "radiating to jaw", "does not radiate", "radiates to neck"],
                "trigger": ["triggered by exertion", "exacerbated by climbing stairs", "worse when laying down", "triggered by cold"],
                "associated": ["associated symptoms of nausea and sweating", "associated shortness of breath", "no associated symptoms"],
                "history": ["family history of CAD", "history of hypertension", "history of high cholesterol"]
            }
        },
        # Fever templates
        {
            "symptom": "fever",
            "base_text": "A 28-year-old female presents with a {severity} fever. She states it has been present for {duration} with a maximum {temperature}. She notes {associated}, denies {travel}, and lists {medication}.",
            "fillers": {
                "severity": ["mild", "high", "moderate", "low-grade"],
                "duration": ["5 days", "3 days", "48 hours", "1 week"],
                "temperature": ["temperature of 102.5 F", "temperature of 39 C", "temp of 101 F"],
                "associated": ["associated with body aches and chills", "associated with sore throat and runny nose", "accompanied by fatigue"],
                "travel": ["recent travel to Europe", "no travel history", "recent trip to Mexico"],
                "medication": ["history of daily multivitamin", "taking ibuprofen to break the fever", "medication history of Tylenol use"]
            }
        },
        # Headache templates
        {
            "symptom": "headache",
            "base_text": "Patient reports {severity} headache of {frequency} frequency, lasting for {duration}. It is {associated}.",
            "fillers": {
                "severity": ["severe throbbing", "mild", "moderate tension-type", "blinding"],
                "frequency": ["daily", "intermittent", "chronic recurrent", "first-time sudden onset"],
                "duration": ["12 hours", "2 days", "3 weeks", "several hours"],
                "associated": ["associated with photophobia and nausea", "associated with neck stiffness", "accompanied by visual changes"]
            }
        },
        # Shortness of Breath templates
        {
            "symptom": "shortness of breath",
            "base_text": "A 62-year-old female presents with {severity} shortness of breath. The symptom started {duration}. It is {trigger}. Patient has {smoking} and reports {associated}.",
            "fillers": {
                "severity": ["moderate", "severe", "mild exertional", "progressive"],
                "duration": ["2 weeks ago", "4 days ago", "since yesterday", "gradually over a month"],
                "trigger": ["exacerbated by walking", "worse at night", "triggered by dust exposure", "no obvious trigger"],
                "smoking": ["smoking history of 1 pack per day", "no smoking history", "former smoker of 10 pack-years"],
                "associated": ["associated with wheezing", "associated productive cough", "associated chest tightness"]
            }
        }
    ]

    synthetic_records = []
    
    # Generate complete (good quality) cases
    for i in range(100):
        tmpl = np.random.choice(templates)
        fillers = {k: np.random.choice(v) for k, v in tmpl["fillers"].items()}
        text = tmpl["base_text"].format(**fillers)
        synthetic_records.append({"text": text, "category": "synthetic_good"})

    # Generate incomplete (average quality) cases - omit some fillers
    for i in range(150):
        tmpl = np.random.choice(templates)
        # Randomly omit 2-3 fields
        fillers = {}
        keys_to_omit = np.random.choice(list(tmpl["fillers"].keys()), size=np.random.randint(2, 4), replace=False)
        for k, v in tmpl["fillers"].items():
            if k in keys_to_omit:
                fillers[k] = ""
            else:
                fillers[k] = np.random.choice(v)
        
        # Clean up empty spaces and double spaces in text
        text = tmpl["base_text"].format(**fillers)
        text = re.sub(r'\s+', ' ', text).replace(" .", ".").replace(" ,", ",").replace("and is .", ".").replace("reports and", "reports").replace("denies ,", "denies").replace("reports .", ".")
        synthetic_records.append({"text": text, "category": "synthetic_average"})

    # Generate poor quality cases (extremely incomplete, missing multiple critical details)
    for i in range(150):
        tmpl = np.random.choice(templates)
        # Omit almost all fields except symptom name
        fillers = {k: "" for k in tmpl["fillers"].keys()}
        # Keep only symptom and maybe one field
        keep_key = np.random.choice(list(tmpl["fillers"].keys()))
        fillers[keep_key] = np.random.choice(tmpl["fillers"][keep_key])
        
        text = tmpl["base_text"].format(**fillers)
        text = re.sub(r'\s+', ' ', text).replace(" .", ".").replace(" ,", ",").replace("and is .", ".").replace("reports and", "reports").replace("denies ,", "denies").replace("reports .", ".")
        synthetic_records.append({"text": text, "category": "synthetic_poor"})

    return synthetic_records

def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    csv_path = os.path.join(DATA_DIR, "mtsamples.csv")
    output_path = os.path.join(DATA_DIR, "preprocessed_dataset.csv")

    # Try downloading MTSamples dataset
    try:
        if not os.path.exists(csv_path):
            download_file(MTSAMPLES_URL, csv_path)
        df_raw = pd.read_csv(csv_path)
        # Filter rows that have transcription
        df_raw = df_raw[df_raw['transcription'].notna()]
        transcriptions = df_raw['transcription'].sample(n=min(300, len(df_raw)), random_state=42).tolist()
        print(f"Loaded {len(transcriptions)} records from MTSamples.")
    except Exception as e:
        print(f"Error downloading or reading MTSamples: {e}. Will rely heavily on augmented synthetic generation.")
        transcriptions = []

    # Combine transcripts: MTSamples + Synthetic
    print("Generating synthetic clinical samples for label balancing...")
    synth_samples = generate_synthetic_samples()
    
    all_data = []
    
    # Process MTSamples if available
    for text in transcriptions:
        all_data.append({"text": text, "category": "mtsamples"})
    
    # Process Synthetic
    for sample in synth_samples:
        all_data.append(sample)

    print(f"Processing total of {len(all_data)} records through Medical NLP and Weak Supervision...")
    
    processed_records = []
    for idx, record in enumerate(all_data):
        text = record["text"]
        if not isinstance(text, str) or len(text.strip()) < 10:
            continue
            
        # 1. Run NLP Extraction
        entities = nlp_engine.extract_entities(text)
        
        # 2. Resolve Template
        symptoms = entities.get("symptom", [])
        resolved_tmpl = knowledge_base.resolve_templates_for_symptoms(symptoms)
        
        # 3. Generate Weak Labels
        labels = WeakSupervisionLabelGenerator.generate_labels(entities, resolved_tmpl)
        
        # Flatten structure for CSV
        row = {
            "text": text,
            "source_category": record["category"],
            "quality_score": labels["quality_score"],
            "quality_category": labels["quality_category"],
            "risk_level": labels["diagnostic_risk_level"],
            "risk_probability": labels["diagnostic_risk_probability"],
            "templates_applied": json.dumps(labels["templates_applied"]),
            "expected_fields": json.dumps(labels["expected_fields"]),
            "present_fields": json.dumps(labels["present_fields"])
        }
        
        # Add binary flags for missing fields
        # Define a standard universe of expected fields for model training
        all_possible_fields = [
            "duration", "severity", "radiation", "associated_symptoms", "trigger_factors", 
            "medical_history", "temperature", "travel_history", "medication_history", 
            "frequency", "smoking_history", "facial_symmetry", "arm_drift", 
            "speech_difficulty", "neurological_assessment", "motor_function", 
            "sensory_function", "family_history", "symptom", "medications"
        ]
        
        for field in all_possible_fields:
            flag_key = f"{field}_missing"
            row[flag_key] = labels["missing_info_flags"].get(flag_key, 0)
            
        processed_records.append(row)
        
        if (idx + 1) % 100 == 0:
            print(f"Processed {idx + 1}/{len(all_data)} transcripts...")

    processed_df = pd.DataFrame(processed_records)
    processed_df.to_csv(output_path, index=False)
    print(f"Preprocessing complete! Saved {len(processed_df)} rows to {output_path}")

if __name__ == "__main__":
    main()
