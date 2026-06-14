from pydantic import BaseModel, EmailStr, Field
from typing import List, Dict, Any, Optional
from datetime import datetime

# Auth Schemas
class Token(BaseModel):
    access_token: str
    token_type: str
    email: str
    role: str

class TokenData(BaseModel):
    email: Optional[str] = None

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    role: str = "Clinician"

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    email: EmailStr
    role: str
    created_at: datetime

    class Config:
        from_attributes = True

# Entities & Model Outputs
class ClinicalEntitySchema(BaseModel):
    entity_type: str
    entity_value: str
    confidence: float
    start_char: Optional[int] = None
    end_char: Optional[int] = None

    class Config:
        from_attributes = True

class QualityAssessmentSchema(BaseModel):
    score: float
    category: str
    model_used: str

    class Config:
        from_attributes = True

class MissingInformationResultSchema(BaseModel):
    field_name: str
    is_missing: bool
    confidence_score: float

    class Config:
        from_attributes = True

class DiagnosticRiskResultSchema(BaseModel):
    risk_level: str
    probability: float

    class Config:
        from_attributes = True

class RecommendationSchema(BaseModel):
    text: str
    generated_by: str
    created_at: datetime

    class Config:
        from_attributes = True

# Main Request/Response Schemas
class TranscriptCreate(BaseModel):
    title: str
    raw_text: str
    patient_name: Optional[str] = None
    date: Optional[str] = None

class TranscriptResponse(BaseModel):
    id: int
    title: str
    raw_text: str
    patient_name: Optional[str] = None
    date: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

# Explainability Schema
class ShapContribution(BaseModel):
    feature: str
    value: float
    impact: str

class ShapGlobalImportance(BaseModel):
    feature: str
    importance: float

class ExplainabilitySchema(BaseModel):
    base_value: float
    prediction_value: float
    contributions: List[ShapContribution]
    global_importance: List[ShapGlobalImportance]

# Full Analysis Response
class FullAnalysisResponse(BaseModel):
    transcript: TranscriptResponse
    entities: Dict[str, Any]
    quality: QualityAssessmentSchema
    gaps: Dict[str, Any]
    risk: DiagnosticRiskResultSchema
    explanation: ExplainabilitySchema
    recommendation: str

class AuditLogSchema(BaseModel):
    id: int
    user_id: int
    action: str
    target_table: Optional[str] = None
    target_id: Optional[int] = None
    timestamp: datetime

    class Config:
        from_attributes = True
