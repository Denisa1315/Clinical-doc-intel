from sqlalchemy import Column, Integer, String, Float, ForeignKey, Text, DateTime, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="Clinician") # Admin or Clinician
    created_at = Column(DateTime, default=datetime.utcnow)

    transcripts = relationship("Transcript", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")

class Transcript(Base):
    __tablename__ = "transcripts"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    raw_text = Column(Text, nullable=False)
    patient_name = Column(String(255), nullable=True)
    date = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="transcripts")
    entities = relationship("ClinicalEntity", back_populates="transcript", cascade="all, delete-orphan")
    quality_assessment = relationship("QualityAssessment", back_populates="transcript", uselist=False, cascade="all, delete-orphan")
    missing_info_results = relationship("MissingInformationResult", back_populates="transcript", cascade="all, delete-orphan")
    risk_result = relationship("DiagnosticRiskResult", back_populates="transcript", uselist=False, cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="transcript", cascade="all, delete-orphan")

class ClinicalEntity(Base):
    __tablename__ = "clinical_entities"
    
    id = Column(Integer, primary_key=True, index=True)
    transcript_id = Column(Integer, ForeignKey("transcripts.id", ondelete="CASCADE"), nullable=False)
    entity_type = Column(String(100), nullable=False) # symptom, disease, medication, duration, etc.
    entity_value = Column(String(255), nullable=False)
    confidence = Column(Float, default=1.0)
    start_char = Column(Integer, nullable=True)
    end_char = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    transcript = relationship("Transcript", back_populates="entities")

class QualityAssessment(Base):
    __tablename__ = "quality_assessments"
    
    id = Column(Integer, primary_key=True, index=True)
    transcript_id = Column(Integer, ForeignKey("transcripts.id", ondelete="CASCADE"), nullable=False)
    score = Column(Float, nullable=False)
    category = Column(String(50), nullable=False) # Poor, Average, Good
    model_used = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    transcript = relationship("Transcript", back_populates="quality_assessment")

class MissingInformationResult(Base):
    __tablename__ = "missing_information_results"
    
    id = Column(Integer, primary_key=True, index=True)
    transcript_id = Column(Integer, ForeignKey("transcripts.id", ondelete="CASCADE"), nullable=False)
    field_name = Column(String(100), nullable=False)
    is_missing = Column(Boolean, default=True)
    confidence_score = Column(Float, default=1.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    transcript = relationship("Transcript", back_populates="missing_info_results")

class DiagnosticRiskResult(Base):
    __tablename__ = "diagnostic_risk_results"
    
    id = Column(Integer, primary_key=True, index=True)
    transcript_id = Column(Integer, ForeignKey("transcripts.id", ondelete="CASCADE"), nullable=False)
    risk_level = Column(String(50), nullable=False) # Low, Moderate, High
    probability = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    transcript = relationship("Transcript", back_populates="risk_result")

class Recommendation(Base):
    __tablename__ = "recommendations"
    
    id = Column(Integer, primary_key=True, index=True)
    transcript_id = Column(Integer, ForeignKey("transcripts.id", ondelete="CASCADE"), nullable=False)
    text = Column(Text, nullable=False)
    generated_by = Column(String(100), nullable=False) # LLM, RuleEngine
    created_at = Column(DateTime, default=datetime.utcnow)

    transcript = relationship("Transcript", back_populates="recommendations")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    action = Column(String(255), nullable=False) # e.g. "TRANSCRIPT_ANALYZE", "USER_REGISTER"
    target_table = Column(String(100), nullable=True)
    target_id = Column(Integer, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="audit_logs")
