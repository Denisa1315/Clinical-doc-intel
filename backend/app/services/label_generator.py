from typing import Dict, List, Any, Tuple

class WeakSupervisionLabelGenerator:
    @staticmethod
    def generate_labels(
        extracted_entities: Dict[str, Any], 
        resolved_template: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generates labels for:
        1. Quality Score and Category
        2. Missing Information Flags
        3. Diagnostic Risk Level and Category
        """
        expected_fields = resolved_template["expected_fields"]
        templates_applied = resolved_template["templates_applied"]
        is_critical = resolved_template["is_critical"]
        critical_symptoms = resolved_template["critical_symptoms_present"]

        if not expected_fields:
            # Default fallback if empty
            expected_fields = ["duration", "severity", "symptom", "medications", "family_history"]

        # Map entities to expected fields
        # Extracted entities keys might include: symptom, disease, medication, duration, severity, family_history,
        # associated_symptoms, trigger_factors, risk_factors, radiation, temperature, travel_history, etc.
        present_fields = []
        missing_info_flags = {}

        # Normalize the keys of extracted entities
        normalized_entities = {k.lower().replace(" ", "_"): v for k, v in extracted_entities.items()}

        for field in expected_fields:
            field_key = field.lower().replace(" ", "_")
            
            # Map alternate keys (singular/plural forms) to verify match
            alt_keys = [field_key]
            if field_key.endswith("s"):
                alt_keys.append(field_key[:-1])
            else:
                alt_keys.append(field_key + "s")
            
            # Additional custom clinical aliases mapping
            if "medication" in field_key:
                alt_keys.extend(["medication", "medications", "medication_history"])
            if "medical_history" in field_key:
                alt_keys.extend(["medical_history", "history", "disease", "diseases"])
            if "symptom" in field_key:
                alt_keys.extend(["symptom", "symptoms"])
                
            is_present = False
            for key in alt_keys:
                val = normalized_entities.get(key)
                if val is not None:
                    if isinstance(val, list) and len(val) > 0:
                        is_present = True
                        break
                    elif isinstance(val, str) and val.strip() != "":
                        is_present = True
                        break
                    elif isinstance(val, (int, float)):
                        is_present = True
                        break
                    elif isinstance(val, dict) and len(val) > 0:
                        is_present = True
                        break
            
            if is_present:
                present_fields.append(field)
                missing_info_flags[f"{field_key}_missing"] = 0
            else:
                missing_info_flags[f"{field_key}_missing"] = 1

        # Calculate Quality Score
        total_expected = len(expected_fields)
        total_present = len(present_fields)
        quality_score = int((total_present / total_expected) * 100) if total_expected > 0 else 100

        # Quality Categories
        if quality_score <= 40:
            quality_category = "Poor"
        elif quality_score <= 70:
            quality_category = "Average"
        else:
            quality_category = "Good"

        # Base Diagnostic Risk calculation
        if quality_score < 40:
            risk_level = "High"
        elif quality_score <= 70:
            risk_level = "Moderate"
        else:
            risk_level = "Low"

        # Additional Rule: If critical symptoms (Chest Pain, Shortness of Breath, Stroke, Neurological)
        # contain missing critical information, automatically increase risk level.
        # Critical information fields: for chest pain (duration, severity, radiation, trigger_factors, associated_symptoms, medical_history),
        # for shortness of breath (duration, severity, trigger_factors, associated_symptoms), etc.
        # Let's count missing fields for critical symptoms. If any required field for a critical symptom is missing,
        # we escalate.
        escalated = False
        missing_critical_fields = []
        if is_critical:
            # Check if any expected critical fields are missing
            for field in expected_fields:
                field_key = field.lower().replace(" ", "_")
                if missing_info_flags.get(f"{field_key}_missing") == 1:
                    missing_critical_fields.append(field)
                    escalated = True

        if escalated:
            if risk_level == "Low":
                risk_level = "Moderate"
            elif risk_level == "Moderate":
                risk_level = "High"

        # Assign probability score representing risk
        # A simple mathematical heuristic to represent diagnostic risk probability
        # High score gap + critical symptoms presence increases risk probability
        base_risk_prob = 1.0 - (quality_score / 100.0)
        if escalated:
            base_risk_prob = min(0.95, base_risk_prob + 0.15)
        # Smooth and round
        risk_probability = round(max(0.05, min(0.99, base_risk_prob)), 2)

        return {
            "quality_score": quality_score,
            "quality_category": quality_category,
            "missing_info_flags": missing_info_flags,
            "diagnostic_risk_level": risk_level,
            "diagnostic_risk_probability": risk_probability,
            "escalated": escalated,
            "missing_critical_fields": missing_critical_fields,
            "expected_fields": expected_fields,
            "present_fields": present_fields,
            "templates_applied": templates_applied
        }
