import httpx
import os
from typing import Dict, List, Any

class LLMRecommendationEngine:
    def __init__(self):
        # Read from environment variables
        self.ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
        self.ollama_model = os.getenv("OLLAMA_MODEL", "llama3")
        self.timeout = 15.0 # seconds

    async def generate_recommendation(
        self, 
        transcript_text: str,
        quality_score: float,
        quality_category: str,
        missing_fields: List[str],
        risk_level: str,
        risk_probability: float,
        templates_applied: List[str]
    ) -> str:
        """
        Queries Ollama to generate professional clinical documentation recommendations.
        Falls back to a structured rule-based recommendation if Ollama is unreachable.
        """
        # Format list of missing fields for prompt
        missing_fields_str = ", ".join([f.replace("_", " ").title() for f in missing_fields]) if missing_fields else "None"
        templates_str = ", ".join(templates_applied) if templates_applied else "General"

        system_instruction = (
            "You are an expert Clinical Documentation Auditor. Your role is to evaluate medical transcriptions "
            "and suggest documentation improvements. You do not diagnose diseases. You only focus on "
            "the completeness, quality, and clinical safety of the documentation."
        )

        user_prompt = f"""
Audit details:
- Clinical Template Applied: {templates_str}
- ML-Predicted Quality Score: {quality_score}/100 ({quality_category})
- ML-Predicted Diagnostic Risk Level: {risk_level} (Confidence: {int(risk_probability * 100)}%)
- Clinical Information Gaps (Missing Fields): {missing_fields_str}

Raw Transcript:
\"\"\"{transcript_text}\"\"\"

Generate a clinical documentation analysis report with:
1. SUMMARY OF AUDIT: Explain why the ML model graded this transcription as {quality_category} quality and {risk_level} risk.
2. CRITICAL DOCUMENTATION GAPS: Briefly list what critical clinical information is missing and why it causes diagnostic uncertainty.
3. RECOMMENDATIONS & ACTIONABLE STEPS: Suggest exactly what the clinician should document next time or ask the patient (e.g., questions regarding duration, severity, radiation, trigger factors) to complete this file.

Keep the tone professional, objective, and supportive. Keep it concise (under 250 words).
IMPORTANT: DO NOT attempt to diagnose the patient or predict diseases.
"""

        try:
            # Query Ollama via httpx
            payload = {
                "model": self.ollama_model,
                "prompt": f"{system_instruction}\n\n{user_prompt}",
                "stream": False,
                "options": {
                    "temperature": 0.2
                }
            }
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.ollama_url}/api/generate",
                    json=payload
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return data.get("response", "").strip()
                else:
                    print(f"Ollama returned status {response.status_code}. Using fallback recommender.")
                    return self._generate_rule_based_fallback(
                        quality_score, quality_category, missing_fields, risk_level, risk_probability, templates_applied
                    )

        except Exception as e:
            print(f"Error communicating with Ollama: {e}. Using fallback recommender.")
            return self._generate_rule_based_fallback(
                quality_score, quality_category, missing_fields, risk_level, risk_probability, templates_applied
            )

    def _generate_rule_based_fallback(
        self,
        quality_score: float,
        quality_category: str,
        missing_fields: List[str],
        risk_level: str,
        risk_probability: float,
        templates_applied: List[str]
    ) -> str:
        """
        Creates a high-quality, structured fallback clinical recommendation report.
        """
        templates_str = ", ".join(templates_applied) if templates_applied else "General Encounter"
        missing_fields_clean = [f.replace("_", " ").title() for f in missing_fields]
        
        report = f"### CLINICAL DOCUMENTATION AUDIT SUMMARY\n"
        report += f"**Audit Template**: {templates_str}  \n"
        report += f"**Documentation Quality**: {quality_score}/100 ({quality_category})  \n"
        report += f"**Diagnostic Documentation Risk**: {risk_level} Risk (Confidence: {int(risk_probability * 100)}%)  \n\n"

        report += "#### 1. CRITICAL GAPS IDENTIFIED\n"
        if missing_fields_clean:
            report += f"The machine learning model detected that the following required fields are missing: \n"
            for field in missing_fields_clean:
                report += f"- **{field}**: Incomplete documentation on this parameter introduces diagnostic ambiguity.\n"
        else:
            report += "No major information gaps were identified. The transcript meets documentation requirements.\n"

        report += "\n#### 2. RATIONALE & RISK ANALYSIS\n"
        if risk_level == "High":
            report += "The diagnostic documentation risk is flagged as **HIGH** because critical symptoms (e.g. Chest Pain, Shortness of Breath) are documented without crucial context parameters. This can lead to potential diagnostic delays, poor communication, or liability issues.\n"
        elif risk_level == "Moderate":
            report += "The documentation risk is **MODERATE**. While core symptom parameters are noted, secondary diagnostic markers are missing, which could limit clinical justification for treatments.\n"
        else:
            report += "The documentation risk is **LOW**. The notes provide clear clinical context, allowing for robust clinical decision-making.\n"

        report += "\n#### 3. ACTIONABLE IMPROVEMENT RECOMMENDATIONS\n"
        if missing_fields_clean:
            report += "Please update the patient record with the following clarifications:\n"
            for field in missing_fields_clean:
                field_lower = field.lower()
                if "duration" in field_lower:
                    report += "- Document the precise onset and duration of the symptoms (e.g. hours, days, weeks).\n"
                elif "severity" in field_lower:
                    report += "- Specify the severity scale (e.g. 1-10 pain scale, mild/moderate/severe rating).\n"
                elif "radiation" in field_lower:
                    report += "- Detail if pain radiates to other areas (e.g. radiating to arm, neck, or back).\n"
                elif "associated symptoms" in field_lower:
                    report += "- Explicitly record presence or absence of secondary symptoms (e.g. sweating, nausea, cough).\n"
                elif "trigger factors" in field_lower:
                    report += "- Record triggers or aggravating factors (e.g. exertion, food intake, position changes).\n"
                elif "history" in field_lower:
                    report += "- Include details on medical, medication, or family histories related to the symptom.\n"
                else:
                    report += f"- Provide additional documentation concerning the patient's {field}.\n"
        else:
            report += "- Maintain current reporting standards. Ensure any future diagnostic tests or treatment plans are appended to this transcript."

        return report

llm_recommender = LLMRecommendationEngine()
