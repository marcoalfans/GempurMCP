"""Database models untuk knowledge database."""

from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base class untuk semua models."""

    pass


class AttackPattern(Base):
    """Attack patterns & taxonomy."""

    __tablename__ = "attack_patterns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pattern_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Attack surface requirements
    required_conditions: Mapped[dict] = mapped_column(JSON, nullable=False)
    preconditions: Mapped[dict] = mapped_column(JSON, default=dict)
    
    # Testing metadata
    complexity: Mapped[str] = mapped_column(String(20), nullable=False)  # low/medium/high
    impact: Mapped[str] = mapped_column(String(20), nullable=False)  # low/medium/high/critical
    
    # References
    references: Mapped[dict] = mapped_column(JSON, default=dict)
    mitre_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class TestCase(Base):
    """Test case templates."""

    __tablename__ = "test_cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    test_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    pattern_id: Mapped[str] = mapped_column(String(100), nullable=False)
    
    # Test definition
    description: Mapped[str] = mapped_column(Text, nullable=False)
    objective: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Applicability rules
    applies_when: Mapped[dict] = mapped_column(JSON, nullable=False)
    prerequisites: Mapped[dict] = mapped_column(JSON, default=dict)
    
    # Test execution metadata
    method: Mapped[str] = mapped_column(String(50), nullable=False)  # manual/automated/hybrid
    tool_required: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Expected outcomes
    success_indicators: Mapped[list] = mapped_column(JSON, default=list)
    false_positive_patterns: Mapped[list] = mapped_column(JSON, default=list)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class CVEKnowledge(Base):
    """CVE contextual knowledge."""

    __tablename__ = "cve_knowledge"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cve_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    
    # CVE details
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    cvss_score: Mapped[Optional[float]] = mapped_column(nullable=True)
    
    # Affected systems
    affected_products: Mapped[list] = mapped_column(JSON, default=list)
    affected_versions: Mapped[dict] = mapped_column(JSON, default=dict)
    
    # Detection & exploitation
    detection_methods: Mapped[list] = mapped_column(JSON, default=list)
    exploitation_complexity: Mapped[str] = mapped_column(String(20), nullable=False)
    
    # Context
    requires_auth: Mapped[bool] = mapped_column(default=False)
    requires_user_interaction: Mapped[bool] = mapped_column(default=False)
    
    # References
    references: Mapped[list] = mapped_column(JSON, default=list)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class Heuristic(Base):
    """Heuristics untuk reasoning engine."""

    __tablename__ = "heuristics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    heuristic_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    
    # Rule definition
    condition: Mapped[dict] = mapped_column(JSON, nullable=False)
    action: Mapped[dict] = mapped_column(JSON, nullable=False)
    
    # Priority & confidence
    priority: Mapped[int] = mapped_column(Integer, default=5)  # 1-10
    confidence: Mapped[float] = mapped_column(default=0.8)  # 0.0-1.0
    
    # Explanation
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    
    enabled: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
