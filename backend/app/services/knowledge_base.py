import os
import json
from typing import Dict, List, Any

class ClinicalKnowledgeBase:
    def __init__(self, filepath: str = None):
        if filepath is None:
            # Locate file in the same directory
            base_dir = os.path.dirname(os.path.abspath(__file__))
            filepath = os.path.join(base_dir, "clinical_knowledge_base.json")
        
        self.filepath = filepath
        self.templates = self._load_templates()

    def _load_templates(self) -> Dict[str, Any]:
        try:
            with open(self.filepath, 'r') as f:
                return json.load(f)
        except Exception as e:
            # Log error and return built-in fallback
            print(f"Error loading clinical knowledge base: {e}")
            return {
                "chest_pain": {
                    "display_name": "Chest Pain",
                    "required_fields": ["duration", "severity", "radiation", "associated_symptoms", "trigger_factors", "medical_history"],
                    "critical": True
                },
                "fever": {
                    "display_name": "Fever",
                    "required_fields": ["duration", "temperature", "associated_symptoms", "travel_history", "medication_history"],
                    "critical": False
                },
                "headache": {
                    "display_name": "Headache",
                    "required_fields": ["duration", "severity", "frequency", "associated_symptoms"],
                    "critical": False
                },
                "shortness_of_breath": {
                    "display_name": "Shortness of Breath",
                    "required_fields": ["duration", "severity", "trigger_factors", "smoking_history", "associated_symptoms"],
                    "critical": True
                },
                "default": {
                    "display_name": "General Encounter",
                    "required_fields": ["duration", "severity", "symptom", "medications", "family_history"],
                    "critical": False
                }
            }

    def get_template(self, symptom_key: str) -> Dict[str, Any]:
        normalized_key = symptom_key.lower().replace(" ", "_")
        return self.templates.get(normalized_key, self.templates.get("default"))

    def resolve_templates_for_symptoms(self, symptoms: List[str]) -> Dict[str, Any]:
        """
        Determines applicable templates based on a list of extracted symptoms.
        Returns a dictionary containing expected fields, critical symptoms list, and a merged template.
        """
        resolved_fields = set()
        critical_symptoms = []
        templates_applied = []
        is_critical = False

        normalized_symptoms = [s.lower().replace(" ", "_") for s in symptoms]
        
        # Match symptom keys against known templates
        matched_keys = []
        for sym_key in self.templates.keys():
            if sym_key == "default":
                continue
            # Check if template key is in any extracted symptom or vice versa
            for ns in normalized_symptoms:
                if sym_key in ns or ns in sym_key:
                    matched_keys.append(sym_key)
                    break

        if not matched_keys:
            # Fallback to default template
            default_tmpl = self.templates["default"]
            resolved_fields.update(default_tmpl["required_fields"])
            templates_applied.append(default_tmpl["display_name"])
        else:
            for m_key in set(matched_keys):
                tmpl = self.templates[m_key]
                resolved_fields.update(tmpl["required_fields"])
                templates_applied.append(tmpl["display_name"])
                if tmpl.get("critical", False):
                    critical_symptoms.append(tmpl["display_name"])
                    is_critical = True

        return {
            "templates_applied": list(set(templates_applied)),
            "expected_fields": list(resolved_fields),
            "critical_symptoms_present": critical_symptoms,
            "is_critical": is_critical
        }

knowledge_base = ClinicalKnowledgeBase()
