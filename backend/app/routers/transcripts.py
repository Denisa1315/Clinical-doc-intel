from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from app.core.database import get_db
from app.routers.auth import get_current_user
from app.models.db_models import (
    User, Transcript, ClinicalEntity, QualityAssessment, 
    MissingInformationResult, DiagnosticRiskResult, Recommendation, AuditLog
)
from app.models.schema import TranscriptCreate, FullAnalysisResponse, TranscriptResponse
from app.services.nlp_engine import nlp_engine
from app.services.knowledge_base import knowledge_base
from app.services.label_generator import WeakSupervisionLabelGenerator
from app.services.ml_pipeline import ml_pipeline
from app.services.shap_explainer import shap_explainer
from app.services.llm_recommender import llm_recommender

router = APIRouter(prefix="/transcripts", tags=["Transcripts"])

@router.post("/analyze", response_model=FullAnalysisResponse)
async def analyze_transcript(
    transcript_in: TranscriptCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    text = transcript_in.raw_text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Transcript text cannot be empty.")

    # 1. Store base Transcript in database
    db_transcript = Transcript(
        user_id=current_user.id,
        title=transcript_in.title,
        raw_text=text,
        patient_name=transcript_in.patient_name,
        date=transcript_in.date
    )
    db.add(db_transcript)
    db.commit()
    db.refresh(db_transcript)

    # 2. Extract entities using NLP Engine
    entities = nlp_engine.extract_entities(text)
    
    # Save entities to Database
    for ent_type, ent_vals in entities.items():
        if isinstance(ent_vals, list):
            for val in ent_vals:
                db_ent = ClinicalEntity(
                    transcript_id=db_transcript.id,
                    entity_type=ent_type,
                    entity_value=str(val)
                )
                db.add(db_ent)
        elif isinstance(ent_vals, str) and ent_vals:
            db_ent = ClinicalEntity(
                transcript_id=db_transcript.id,
                entity_type=ent_type,
                entity_value=ent_vals
            )
            db.add(db_ent)
    db.commit()

    # 3. Apply Knowledge Base rules & generate weak supervision labels
    symptoms = entities.get("symptom", [])
    resolved_template = knowledge_base.resolve_templates_for_symptoms(symptoms)
    weak_labels = WeakSupervisionLabelGenerator.generate_labels(entities, resolved_template)

    # 4. Predict Quality Score via ML model
    ml_quality_score, ml_quality_cat = ml_pipeline.predict_quality(
        text, entities, weak_labels["quality_score"]
    )
    
    # Save Quality Assessment to DB
    db_quality = QualityAssessment(
        transcript_id=db_transcript.id,
        score=ml_quality_score,
        category=ml_quality_cat,
        model_used="Ensemble Regressor (XGBoost/LightGBM)" if ml_pipeline.quality_model else "Weak Supervision Rules"
    )
    db.add(db_quality)

    # 5. Predict Information Gaps via ML Multi-Label Classifier
    ml_gaps = ml_pipeline.predict_gaps(
        text, entities, weak_labels["missing_info_flags"]
    )
    
    # Save gaps results to DB
    for key, gap_data in ml_gaps.items():
        field_name = key.replace("_missing", "")
        db_gap = MissingInformationResult(
            transcript_id=db_transcript.id,
            field_name=field_name,
            is_missing=bool(gap_data["is_missing"]),
            confidence_score=float(gap_data["confidence"])
        )
        db.add(db_gap)

    # 6. Predict Diagnostic Risk via ML Classifier
    ml_risk = ml_pipeline.predict_risk(
        text, entities, weak_labels["diagnostic_risk_level"], weak_labels["diagnostic_risk_probability"]
    )
    
    # Save Risk Result to DB
    db_risk = DiagnosticRiskResult(
        transcript_id=db_transcript.id,
        risk_level=ml_risk["risk_level"],
        probability=ml_risk["probability"]
    )
    db.add(db_risk)
    db.commit()

    # 7. Compute SHAP explainability values
    shap_data = shap_explainer.get_explanation(text, entities, ml_risk["risk_level"])

    # 8. Generate LLM recommendations (Ollama Async query)
    missing_fields_list = [k.replace("_missing", "") for k, v in ml_gaps.items() if v["is_missing"]]
    recommendation_text = await llm_recommender.generate_recommendation(
        transcript_text=text,
        quality_score=ml_quality_score,
        quality_category=ml_quality_cat,
        missing_fields=missing_fields_list,
        risk_level=ml_risk["risk_level"],
        risk_probability=ml_risk["probability"],
        templates_applied=resolved_template["templates_applied"]
    )
    
    # Save Recommendation to DB
    db_rec = Recommendation(
        transcript_id=db_transcript.id,
        text=recommendation_text,
        generated_by="Ollama (Llama3)" if "CLINICAL DOCUMENTATION AUDIT SUMMARY" not in recommendation_text else "CDIS Rule Engine Fallback"
    )
    db.add(db_rec)
    
    # 9. Create Audit Log for analytics
    db_audit = AuditLog(
        user_id=current_user.id,
        action="TRANSCRIPT_ANALYZE",
        target_table="transcripts",
        target_id=db_transcript.id
    )
    db.add(db_audit)
    db.commit()

    # Formulate schema response
    # Organize extracted entities for output response
    formatted_entities = {
        "symptoms": entities.get("symptom", []),
        "diseases": entities.get("disease", []),
        "medications": entities.get("medication", []),
        "duration": entities.get("duration", ""),
        "severity": entities.get("severity", ""),
        "radiation": entities.get("radiation", ""),
        "temperature": entities.get("temperature", ""),
        "associated_symptoms": entities.get("associated_symptoms", []),
        "trigger_factors": entities.get("trigger_factors", []),
        "risk_factors": entities.get("risk_factors", []),
        "family_history": entities.get("family_history", ""),
        "travel_history": entities.get("travel_history", ""),
        "medication_history": entities.get("medication_history", ""),
        "medical_history": entities.get("medical_history", ""),
        "smoking_history": entities.get("smoking_history", ""),
        "frequency": entities.get("frequency", ""),
        "facial_symmetry": entities.get("facial_symmetry", ""),
        "arm_drift": entities.get("arm_drift", ""),
        "speech_difficulty": entities.get("speech_difficulty", ""),
        "neurological_assessment": entities.get("neurological_assessment", ""),
        "motor_function": entities.get("motor_function", ""),
        "sensory_function": entities.get("sensory_function", "")
    }

    # Format gaps for response payload
    formatted_gaps = {}
    for k, v in ml_gaps.items():
        formatted_gaps[k.replace("_missing", "")] = {
            "is_missing": v["is_missing"],
            "confidence": v["confidence"]
        }

    return {
        "transcript": db_transcript,
        "entities": formatted_entities,
        "quality": {
            "score": ml_quality_score,
            "category": ml_quality_cat,
            "model_used": db_quality.model_used
        },
        "gaps": formatted_gaps,
        "risk": {
            "risk_level": ml_risk["risk_level"],
            "probability": ml_risk["probability"]
        },
        "explanation": shap_data,
        "recommendation": recommendation_text
    }

@router.get("/history", response_model=List[Dict[str, Any]])
def get_transcript_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns a history list of analyzed transcripts with quality and risk ratings.
    """
    transcripts = (
        db.query(Transcript)
        .filter(Transcript.user_id == current_user.id)
        .order_by(Transcript.created_at.desc())
        .all()
    )
    
    history_list = []
    for t in transcripts:
        # Load associated quality, risk and template info
        quality = t.quality_assessment
        risk = t.risk_result
        
        # Load symptom names for quick summary display
        symptoms_entities = (
            db.query(ClinicalEntity)
            .filter(ClinicalEntity.transcript_id == t.id, ClinicalEntity.entity_type == "symptom")
            .all()
        )
        symptoms_list = [se.entity_value for se in symptoms_entities]

        history_list.append({
            "id": t.id,
            "title": t.title,
            "patient_name": t.patient_name,
            "date": t.date,
            "created_at": t.created_at,
            "symptoms": symptoms_list,
            "quality_score": quality.score if quality else 0.0,
            "quality_category": quality.category if quality else "N/A",
            "risk_level": risk.risk_level if risk else "N/A",
            "risk_probability": risk.probability if risk else 0.0
        })
        
    return history_list

@router.get("/{transcript_id}", response_model=FullAnalysisResponse)
def get_transcript_detail(
    transcript_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieves full detailed reports for a past analysis.
    """
    transcript = (
        db.query(Transcript)
        .filter(Transcript.id == transcript_id, Transcript.user_id == current_user.id)
        .first()
    )
    if not transcript:
        raise HTTPException(status_code=404, detail="Transcript analysis not found.")

    # Gather entities
    entities_db = transcript.entities
    entities = {
        "symptoms": [], "diseases": [], "medications": [], "duration": "", 
        "severity": "", "radiation": "", "temperature": "", "associated_symptoms": [], 
        "trigger_factors": [], "risk_factors": [], "family_history": "", 
        "travel_history": "", "medication_history": "", "medical_history": "",
        "smoking_history": "", "frequency": "", "facial_symmetry": "", "arm_drift": "",
        "speech_difficulty": "", "neurological_assessment": "", "motor_function": "",
        "sensory_function": ""
    }
    
    # Map entities back to category lists or strings
    for ent in entities_db:
        t = ent.entity_type
        v = ent.entity_value
        if t in ["symptom", "disease", "medication", "associated_symptoms", "trigger_factors", "risk_factors"]:
            # Standardize names
            key = f"{t}s" if not t.endswith("s") else t
            if key == "medications":
                entities["medications"].append(v)
            elif key == "symptoms":
                entities["symptoms"].append(v)
            elif key == "diseases":
                entities["diseases"].append(v)
            else:
                entities[key].append(v)
        else:
            entities[t] = v

    # Gather quality, gaps, risk, and recommendation
    quality = transcript.quality_assessment
    gaps_db = transcript.missing_info_results
    risk = transcript.risk_result
    recommendation = transcript.recommendations[0] if transcript.recommendations else None

    # Reconstruct gaps dict
    gaps = {}
    for g in gaps_db:
        gaps[g.field_name] = {
            "is_missing": g.is_missing,
            "confidence": g.confidence_score
        }

    # Recompute SHAP explanation dynamically (or fallback safely)
    shap_data = shap_explainer.get_explanation(
        transcript.raw_text, 
        {
            "symptom": entities["symptoms"], "disease": entities["diseases"], 
            "medication": entities["medications"], "duration": entities["duration"],
            "severity": entities["severity"], "radiation": entities["radiation"],
            "temperature": entities["temperature"], "family_history": entities["family_history"]
        },
        risk.risk_level if risk else "Moderate"
    )

    return {
        "transcript": transcript,
        "entities": entities,
        "quality": {
            "score": quality.score if quality else 0.0,
            "category": quality.category if quality else "N/A",
            "model_used": quality.model_used if quality else "N/A"
        },
        "gaps": gaps,
        "risk": {
            "risk_level": risk.risk_level if risk else "N/A",
            "probability": risk.probability if risk else 0.0
        },
        "explanation": shap_data,
        "recommendation": recommendation.text if recommendation else "No recommendation available."
    }

@router.delete("/{transcript_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transcript(
    transcript_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    transcript = (
        db.query(Transcript)
        .filter(Transcript.id == transcript_id, Transcript.user_id == current_user.id)
        .first()
    )
    if not transcript:
        raise HTTPException(status_code=404, detail="Transcript analysis not found.")

    db.delete(transcript)
    
    # Audit log
    db_audit = AuditLog(
        user_id=current_user.id,
        action="TRANSCRIPT_DELETE",
        target_table="transcripts",
        target_id=transcript_id
    )
    db.add(db_audit)
    db.commit()
