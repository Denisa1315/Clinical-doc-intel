import os
import sys
import json
from datetime import datetime, timedelta

# Add backend directory to sys.path so we can import services
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.core.database import SessionLocal, engine, Base
from app.core.security import get_password_hash
from app.models.db_models import (
    User, Transcript, ClinicalEntity, QualityAssessment, 
    MissingInformationResult, DiagnosticRiskResult, Recommendation
)

def main():
    # Recreate tables
    Base.metadata.create_all(bind=engine)
    print("Database schema verified/created.")

    db = SessionLocal()
    try:
        # Check if users already exist
        if db.query(User).filter(User.email == "clinician@cdis.ai").first():
            print("Database already seeded.")
            return

        print("Seeding users...")
        admin = User(
            email="admin@cdis.ai",
            hashed_password=get_password_hash("AdminPass123!"),
            role="Admin"
        )
        clinician = User(
            email="clinician@cdis.ai",
            hashed_password=get_password_hash("ClinicianPass123!"),
            role="Clinician"
        )
        db.add_all([admin, clinician])
        db.commit()
        db.refresh(clinician)
        print("Default users created: admin@cdis.ai, clinician@cdis.ai")

        # Seed 3 Transcripts (Good, Average, Poor) representing the three documentation templates
        print("Seeding transcripts...")

        # 1. GOOD QUALITY CHEST PAIN TRANSCRIPT
        t1 = Transcript(
            user_id=clinician.id,
            title="Cardiology Consult - Chest Pain Investigation",
            patient_name="John Doe",
            date="2026-06-10",
            raw_text=(
                "Patient is a 58-year-old male who presents with severe chest pain that began 3 days ago. "
                "The pain is crushing in nature, rating 8/10, and is radiating to his left arm. "
                "He states the chest discomfort is triggered by physical exertion and is associated with significant sweating and mild nausea. "
                "Patient has a medical history of hypertension and a family history of coronary artery disease. "
                "Current medications include Lisinopril 10mg daily."
            ),
            created_at=datetime.utcnow() - timedelta(days=3)
        )
        db.add(t1)
        db.commit()
        db.refresh(t1)

        # Entities
        entities_t1 = [
            ("symptom", "chest pain"),
            ("severity", "severe"),
            ("duration", "3 days"),
            ("radiation", "radiating to his left arm"),
            ("trigger_factors", "triggered by physical exertion"),
            ("associated_symptoms", "associated with significant sweating"),
            ("associated_symptoms", "mild nausea"),
            ("medical_history", "medical history of hypertension"),
            ("family_history", "family history of coronary artery disease"),
            ("medication", "lisinopril"),
            ("disease", "hypertension"),
            ("disease", "coronary artery disease")
        ]
        for ent_type, val in entities_t1:
            db.add(ClinicalEntity(transcript_id=t1.id, entity_type=ent_type, entity_value=val))
        
        db.add(QualityAssessment(transcript_id=t1.id, score=100.0, category="Good", model_used="Weak Supervision Rules"))
        db.add(DiagnosticRiskResult(transcript_id=t1.id, risk_level="Low", probability=0.10))
        
        fields_t1 = ["duration", "severity", "radiation", "associated_symptoms", "trigger_factors", "medical_history"]
        for field in fields_t1:
            db.add(MissingInformationResult(transcript_id=t1.id, field_name=field, is_missing=False, confidence_score=0.05))
        
        db.add(Recommendation(
            transcript_id=t1.id,
            text=(
                "### CLINICAL DOCUMENTATION AUDIT SUMMARY\n"
                "**Audit Template**: Chest Pain  \n"
                "**Documentation Quality**: 100/100 (Good)  \n"
                "**Diagnostic Documentation Risk**: Low Risk (Confidence: 10%)  \n\n"
                "#### 1. CRITICAL GAPS IDENTIFIED\n"
                "None. The clinical transcript is complete and adheres to documentation standards for chest pain.\n\n"
                "#### 2. RATIONALE & RISK ANALYSIS\n"
                "The documentation risk is low. Core symptoms, duration, severity, radiation, trigger factors, and relevant histories are clearly noted, facilitating quick diagnostic reasoning.\n\n"
                "#### 3. RECOMMENDATIONS\n"
                "Maintain current reporting standards. Document the patient's vitals (e.g. blood pressure, heart rate) and baseline ECG results as a follow-up."
            ),
            generated_by="RuleEngine"
        ))

        # 2. AVERAGE QUALITY FEVER TRANSCRIPT
        t2 = Transcript(
            user_id=clinician.id,
            title="Urgent Care - Fever and Chills",
            patient_name="Sarah Smith",
            date="2026-06-11",
            raw_text=(
                "A 24-year-old female presents with moderate fever and chills. "
                "Symptoms have been ongoing for 2 days. She has a temperature of 101.5 F. "
                "Denies any cough or shortness of breath. No other details provided."
            ),
            created_at=datetime.utcnow() - timedelta(days=2)
        )
        db.add(t2)
        db.commit()
        db.refresh(t2)

        # Entities
        entities_t2 = [
            ("symptom", "fever"),
            ("symptom", "chills"),
            ("severity", "moderate"),
            ("duration", "2 days"),
            ("temperature", "101.5 F")
        ]
        for ent_type, val in entities_t2:
            db.add(ClinicalEntity(transcript_id=t2.id, entity_type=ent_type, entity_value=val))
        
        db.add(QualityAssessment(transcript_id=t2.id, score=60.0, category="Average", model_used="Weak Supervision Rules"))
        db.add(DiagnosticRiskResult(transcript_id=t2.id, risk_level="Moderate", probability=0.45))
        
        # Expected for Fever: duration, temperature, associated_symptoms, travel_history, medication_history
        gaps_t2 = [
            ("duration", False),
            ("temperature", False),
            ("associated_symptoms", False), # chills is associated
            ("travel_history", True),
            ("medication_history", True)
        ]
        for field, is_miss in gaps_t2:
            db.add(MissingInformationResult(transcript_id=t2.id, field_name=field, is_missing=is_miss, confidence_score=0.92 if is_miss else 0.08))

        db.add(Recommendation(
            transcript_id=t2.id,
            text=(
                "### CLINICAL DOCUMENTATION AUDIT SUMMARY\n"
                "**Audit Template**: Fever  \n"
                "**Documentation Quality**: 60/100 (Average)  \n"
                "**Diagnostic Documentation Risk**: Moderate Risk (Confidence: 45%)  \n\n"
                "#### 1. CRITICAL GAPS IDENTIFIED\n"
                "- **Travel History**: Missing recent travel history. This is vital for evaluating infectious etiologies (e.g. malaria, endemic pathogens).\n"
                "- **Medication History**: No record of anti-pyretics used (e.g. acetaminophen, ibuprofen) to control the fever.\n\n"
                "#### 2. RECOMMENDATIONS\n"
                "Please update the chart with:\n"
                "1. Document if the patient has traveled out of the country in the past 14 days.\n"
                "2. Clarify if the patient has taken fever-reducing medications at home and the dosages used."
            ),
            generated_by="RuleEngine"
        ))

        # 3. POOR QUALITY CHEST PAIN TRANSCRIPT
        t3 = Transcript(
            user_id=clinician.id,
            title="Emergency Dept - Patient complains of chest pain",
            patient_name="Robert Taylor",
            date="2026-06-12",
            raw_text=(
                "Patient is a 65-year-old male who complains of chest pain. "
                "Gave sublingual nitroglycerin. Pain resolved."
            ),
            created_at=datetime.utcnow() - timedelta(days=1)
        )
        db.add(t3)
        db.commit()
        db.refresh(t3)

        # Entities
        entities_t3 = [
            ("symptom", "chest pain"),
            ("medication", "nitroglycerin")
        ]
        for ent_type, val in entities_t3:
            db.add(ClinicalEntity(transcript_id=t3.id, entity_type=ent_type, entity_value=val))
        
        db.add(QualityAssessment(transcript_id=t3.id, score=16.7, category="Poor", model_used="Weak Supervision Rules"))
        db.add(DiagnosticRiskResult(transcript_id=t3.id, risk_level="High", probability=0.95))
        
        # Expected for Chest pain: duration, severity, radiation, associated_symptoms, trigger_factors, medical_history
        gaps_t3 = ["duration", "severity", "radiation", "associated_symptoms", "trigger_factors", "medical_history"]
        for field in gaps_t3:
            db.add(MissingInformationResult(transcript_id=t3.id, field_name=field, is_missing=True, confidence_score=0.95))

        db.add(Recommendation(
            transcript_id=t3.id,
            text=(
                "### CLINICAL DOCUMENTATION AUDIT SUMMARY\n"
                "**Audit Template**: Chest Pain  \n"
                "**Documentation Quality**: 16.7/100 (Poor)  \n"
                "**Diagnostic Documentation Risk**: High Risk (Confidence: 95%)  \n\n"
                "#### 1. CRITICAL GAPS IDENTIFIED\n"
                "- **Symptom Duration**: No timeline on chest pain onset.\n"
                "- **Symptom Severity**: No rating (e.g. 1-10 scale) or description of pain severity.\n"
                "- **Radiation**: Missing information on whether pain radiates to the arm, neck, or jaw.\n"
                "- **Associated Symptoms**: Shortness of breath, sweating, or nausea are not documented.\n"
                "- **Trigger Factors**: Omitted aggravating/alleviating triggers.\n"
                "- **Medical History**: Hypertension, smoking, and cardiac history are not recorded.\n\n"
                "#### 2. RATIONALE & RISK ANALYSIS\n"
                "Flagged as **HIGH RISK**. Evaluating acute chest pain in a 65-year-old without documenting duration, radiation, and cardiac history is clinically unsafe and exposes the provider to high diagnostic liability.\n\n"
                "#### 3. ACTIONABLE STRATEGY\n"
                "Update the medical record immediately. Re-interview the patient or check family members regarding:\n"
                "- When did the pain start? Was it sudden or gradual?\n"
                "- Did the pain radiate to the arm or jaw?\n"
                "- Does the patient have a history of heart disease, smoking, or diabetes?"
            ),
            generated_by="RuleEngine"
        ))

        db.commit()
        print("Database seeded with sample records successfully!")

    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    main()
