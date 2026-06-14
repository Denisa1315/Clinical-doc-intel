import re
try:
    import spacy
    from spacy.matcher import Matcher
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False
    Matcher = None
from typing import Dict, List, Any, Optional

class MedicalNLPEngine:
    def __init__(self):
        self.nlp = None
        self.matcher = None
        if SPACY_AVAILABLE:
            # Load spaCy model
            try:
                self.nlp = spacy.load("en_core_web_sm")
            except Exception as e:
                print(f"Warning: Could not load en_core_web_sm ({e}). Downloading...")
                try:
                    spacy.cli.download("en_core_web_sm")
                    self.nlp = spacy.load("en_core_web_sm")
                except Exception as download_err:
                    print(f"Warning: spaCy download failed. Using blank English model. {download_err}")
                    self.nlp = spacy.blank("en")
            
            if self.nlp is not None:
                self.matcher = Matcher(self.nlp.vocab)
                self._setup_rules()

    def _setup_rules(self):
        if not SPACY_AVAILABLE or self.matcher is None:
            return
        # Define entity patterns
        
        # 1. Severity
        severity_patterns = [
            [{"LOWER": {"IN": ["mild", "moderate", "severe", "acute", "chronic", "excruciating", "intense", "worsening"]}}],
            [{"LOWER": "high"}, {"LOWER": "grade"}]
        ]
        self.matcher.add("SEVERITY", severity_patterns)

        # 2. Duration
        duration_patterns = [
            # "3 days", "two weeks", "1 month"
            [{"LIKE_NUM": True}, {"LOWER": {"IN": ["day", "days", "week", "weeks", "month", "months", "year", "years", "hour", "hours"]}}],
            # "for 3 days", "since yesterday"
            [{"LOWER": {"IN": ["for", "since", "over"]}}, {"LIKE_NUM": True, "OP": "?"}, {"LOWER": {"IN": ["days", "weeks", "months", "years", "yesterday", "hours", "day", "week", "month", "year", "hour"]}}]
        ]
        self.matcher.add("DURATION", duration_patterns)

        # 3. Temperature
        temp_patterns = [
            [{"LIKE_NUM": True}, {"LOWER": {"IN": ["f", "c", "degrees", "degree", "fahrenheit", "celsius"]}}],
            [{"LIKE_NUM": True}, {"LOWER": "temp"}]
        ]
        self.matcher.add("TEMPERATURE", temp_patterns)

        # 4. Radiation
        radiation_patterns = [
            [{"LOWER": "radiating"}, {"LOWER": "to"}, {"LOWER": {"IN": ["left", "right", "back", "arm", "jaw", "neck", "shoulder"]}}],
            [{"LOWER": "radiates"}, {"LOWER": "to"}, {"LOWER": {"IN": ["left", "right", "back", "arm", "jaw", "neck", "shoulder"]}}]
        ]
        self.matcher.add("RADIATION", radiation_patterns)

    def extract_entities(self, text: str) -> Dict[str, Any]:
        """
        Extracts clinical entities from the transcript text using a combination
        of spaCy rule matching, regex, and keyword vocabulary.
        """
        if not text:
            return {}

        entities = {
            "symptom": [],
            "disease": [],
            "medication": [],
            "duration": "",
            "severity": "",
            "family_history": "",
            "medical_history": "",
            "associated_symptoms": [],
            "trigger_factors": [],
            "risk_factors": [],
            "radiation": "",
            "temperature": "",
            "travel_history": "",
            "medication_history": "",
            "smoking_history": "",
            "frequency": "",
            "facial_symmetry": "",
            "arm_drift": "",
            "speech_difficulty": "",
            "neurological_assessment": "",
            "motor_function": "",
            "sensory_function": ""
        }

        text_lower = text.lower()

        # Handle spaCy Matcher results if available
        if SPACY_AVAILABLE and self.nlp is not None and self.matcher is not None:
            doc = self.nlp(text)
            matches = self.matcher(doc)
            for match_id, start, end in matches:
                string_id = self.nlp.vocab.strings[match_id]
                span = doc[start:end]
                
                if string_id == "SEVERITY":
                    entities["severity"] = span.text
                elif string_id == "DURATION":
                    entities["duration"] = span.text
                elif string_id == "TEMPERATURE":
                    entities["temperature"] = span.text
                elif string_id == "RADIATION":
                    entities["radiation"] = span.text

        # ----------------------------------------------------
        # NLP REGEX FALLBACKS & ADVANCED PATTERN EXTRACTION
        # ----------------------------------------------------

        # 1. Radiation (Matches: "radiates to left arm", "radiating to jaw", "pain radiates to the left arm, left shoulder, and jaw")
        if not entities["radiation"]:
            rad_match = re.search(
                r"\b(radiating|radiates|radiate|radiation)\s+to\s+(the\s+)?([a-z\s,]+?)(?=\.|\n|with|and\s+is|reports|$)", 
                text_lower
            )
            if rad_match:
                entities["radiation"] = rad_match.group(0).strip()

        # 2. Medical History (Matches: "past medical history", "history of CAD", "medical history is significant for...")
        med_hist_match = re.search(
            r"\b(past\s+medical\s+history|medical\s+history|history\s+of)\s*(is\s+significant\s+for|is\s+notable\s+for|includes|of)?\s*([a-z\s,]+?)(?=\.|\n|currently|denies|medications|$)", 
            text_lower
        )
        if med_hist_match:
            entities["medical_history"] = med_hist_match.group(0).strip()

        # 3. Medication History (Matches: "current medications include Metformin...", "medication history", "taking Metoprolol...")
        med_hist_search = re.search(
            r"\b(current\s+medications?|medication\s+history|medications?|home\s+meds?)\s+(include|history|list|are)?\s*([a-z\s,]+?)(?=\.|\n|patient\s+is|family|$)", 
            text_lower
        )
        if med_hist_search:
            entities["medication_history"] = med_hist_search.group(0).strip()

        # 4. Smoking History (Matches: "former smoker with a 20-pack-year history", "smoking history", "tobacco use")
        smoke_match = re.search(
            r"\b(former\s+smoker|current\s+smoker|smoking\s+history|pack-year|tobacco\s+use|history\s+of\s+smoking|smokes)\b", 
            text_lower
        )
        if smoke_match:
            sentence_match = re.search(
                r"([^.\n]*?(former\s+smoker|current\s+smoker|smoking\s+history|pack-year|tobacco\s+use|history\s+of\s+smoking|smokes)[^.\n]*)", 
                text_lower
            )
            if sentence_match:
                entities["smoking_history"] = sentence_match.group(1).strip()
            else:
                entities["smoking_history"] = smoke_match.group(0).strip()

        # 5. Travel History (Matches: "recent travel to Mexico", "traveled to Europe")
        travel_match = re.search(
            r"\b(recent\s+travel|travel\s+history|traveled\s+to|trip\s+to)\b\s*([a-z\s]+?)(?=\.|\n|denies|$)", 
            text_lower
        )
        if travel_match:
            entities["travel_history"] = travel_match.group(0).strip()

        # 6. Frequency (Matches: "daily headache", "constant pain", "intermittent fever")
        freq_match = re.search(
            r"\b(daily|constant|intermittent|occasional|frequent|frequency|every\s+\d+\s+hours|once\s+a\s+day)\b", 
            text_lower
        )
        if freq_match:
            entities["frequency"] = freq_match.group(0).strip()

        # 7. Severity (Matches: "severe chest pain", "moderate fever")
        if not entities["severity"]:
            sev_match = re.search(
                r"\b(mild|moderate|severe|acute|chronic|excruciating|intense|worsening)\b", 
                text_lower
            )
            if sev_match:
                entities["severity"] = sev_match.group(1)

        # 8. Duration (Matches: "for 3 days", "since yesterday", "lasting 2 hours")
        if not entities["duration"]:
            dur_match = re.search(
                r"\b(for|since|lasting|onset)?\s*(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(day|days|week|weeks|month|months|year|years|hour|hours)\b", 
                text_lower
            )
            if dur_match:
                entities["duration"] = dur_match.group(0)

        # 9. Temperature (Matches: "temp is 101 F", "temperature of 39 C")
        if not entities["temperature"]:
            temp_match = re.search(
                r"\b(temperature|temp|t)\s*(is|of)?\s*(\d{2,3}(\.\d)?)\s*(f|c|degrees|degree|fahrenheit|celsius)?\b", 
                text_lower
            )
            if temp_match:
                entities["temperature"] = temp_match.group(0).strip()

        # 10. Stroke Symptoms Specific Extraction
        fs_match = re.search(r"\b(facial\s+droop|facial\s+symmetry|face\s+symmetric|facial\s+weakness|drooping)\b", text_lower)
        if fs_match:
            entities["facial_symmetry"] = fs_match.group(0).strip()

        ad_match = re.search(r"\b(arm\s+drift|pronator\s+drift|arm\s+weakness|arms\s+equal)\b", text_lower)
        if ad_match:
            entities["arm_drift"] = ad_match.group(0).strip()

        sd_match = re.search(r"\b(speech\s+difficulty|slurred\s+speech|aphasia|speech\s+clear|dysarthria)\b", text_lower)
        if sd_match:
            entities["speech_difficulty"] = sd_match.group(0).strip()

        na_match = re.search(r"\b(neurological\s+assessment|neuro\s+exam|pupils\s+equal|cranial\s+nerves|nihss)\b", text_lower)
        if na_match:
            entities["neurological_assessment"] = na_match.group(0).strip()

        # 11. Neurological Symptoms Specific Extraction
        mf_match = re.search(r"\b(motor\s+function|motor\s+strength|strength\s+is\s+\d/\d|strength\s+normal|weakness)\b", text_lower)
        if mf_match:
            entities["motor_function"] = mf_match.group(0).strip()

        sf_match = re.search(r"\b(sensory\s+function|sensation\s+intact|sensory\s+loss|numbness|tingling)\b", text_lower)
        if sf_match:
            entities["sensory_function"] = sf_match.group(0).strip()

        # ----------------------------------------------------
        # KEYWORD VOCABULARY SEARCH
        # ----------------------------------------------------

        # Symptoms vocab
        symptoms_vocab = [
            "chest pain", "shortness of breath", "fever", "headache", "cough", "nausea", 
            "vomiting", "fatigue", "dizziness", "numbness", "weakness", "dyspnea", 
            "chills", "sweating", "palpitations", "abdominal pain", "diarrhea",
            "constipation", "sore throat", "rash", "joint pain", "muscle pain"
        ]
        for sym in symptoms_vocab:
            if sym in text_lower:
                entities["symptom"].append(sym)

        # Diseases vocab
        diseases_vocab = [
            "stroke", "neurological", "diabetes", "hypertension", "asthma", "pneumonia",
            "coronary artery disease", "myocardial infarction", "angina", "gerd", 
            "bronchitis", "copd", "cancer", "arrhythmia", "anxiety", "depression",
            "hyperlipidemia"
        ]
        for dis in diseases_vocab:
            if dis in text_lower:
                entities["disease"].append(dis)

        # Medications vocab
        medications_vocab = [
            "aspirin", "nitroglycerin", "albuterol", "advil", "tylenol", "ibuprofen", 
            "acetaminophen", "lisinopril", "metformin", "atorvastatin", "amlodipine", 
            "gabapentin", "prednisone", "amoxicillin", "heparin", "warfarin", "metoprolol"
        ]
        for med in medications_vocab:
            if med in text_lower:
                entities["medication"].append(med)

        # Family History extraction
        fam_history_regex = r"(family history of [^.\n]+|father had [^.\n]+|mother had [^.\n]+|parents have [^.\n]+|history of [^.\n]+ in family)"
        fam_matches = re.findall(fam_history_regex, text_lower)
        if fam_matches:
            entities["family_history"] = fam_matches[0].strip()

        # Associated symptoms parsing
        assoc_regex = r"(associated with [^.\n]+|accompanied by [^.\n]+|presenting with [^.\n]+|radiating to [^.\n]+)"
        assoc_matches = re.findall(assoc_regex, text_lower)
        for am in assoc_matches:
            entities["associated_symptoms"].append(am.strip())

        # Trigger factors parsing
        trigger_regex = r"(triggered by [^.\n]+|exacerbated by [^.\n]+|worse after [^.\n]+|worse with [^.\n]+|brought on by [^.\n]+)"
        trigger_matches = re.findall(trigger_regex, text_lower)
        for tm in trigger_matches:
            entities["trigger_factors"].append(tm.strip())

        # Risk Factors extraction
        risk_vocab = ["smoker", "smoking history", "tobacco use", "alcohol use", "obesity", "sedentary lifestyle", "hyperlipidemia", "family history of cad"]
        for rv in risk_vocab:
            if rv in text_lower:
                entities["risk_factors"].append(rv)

        # Clean duplicates
        entities["symptom"] = list(set(entities["symptom"]))
        entities["disease"] = list(set(entities["disease"]))
        entities["medication"] = list(set(entities["medication"]))
        entities["associated_symptoms"] = list(set(entities["associated_symptoms"]))
        entities["trigger_factors"] = list(set(entities["trigger_factors"]))
        entities["risk_factors"] = list(set(entities["risk_factors"]))

        # Check if medications list exists and medication_history is not set, set a fallback
        if entities["medication"] and not entities["medication_history"]:
            entities["medication_history"] = f"Medications listed: {', '.join(entities['medication'])}"

        # ----------------------------------------------------
        # CLINICAL EXTRACTION DEBUG LOGGING
        # ----------------------------------------------------
        print("\n--- [DEBUG] CLINICAL ENTITY EXTRACTION ---")
        for field_name, value in entities.items():
            if value:
                confidence = 1.00
                if isinstance(value, list) and len(value) > 0:
                    print(f"Field: {field_name:<25} | Matched: {str(value):<50} | Confidence: {confidence:.2f}")
                elif isinstance(value, str) and value.strip() != "":
                    print(f"Field: {field_name:<25} | Matched: '{value}':<50 | Confidence: {confidence:.2f}")
        print("-------------------------------------------\n")

        return entities

nlp_engine = MedicalNLPEngine()
