"""Database models untuk target database."""

from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, Boolean
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class untuk semua models."""

    pass


class Target(Base):
    """Target engagement information."""

    __tablename__ = "targets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    target_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    
    # Scope
    scope: Mapped[dict] = mapped_column(JSON, nullable=False)
    out_of_scope: Mapped[dict] = mapped_column(JSON, default=dict)
    
    # Metadata
    scanner_metadata: Mapped[dict] = mapped_column(JSON, default=dict)
    engagement_type: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="active")
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    hosts = relationship("Host", back_populates="target", cascade="all, delete-orphan")
    endpoints = relationship("Endpoint", back_populates="target", cascade="all, delete-orphan")


class Host(Base):
    """Discovered hosts & services."""

    __tablename__ = "hosts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    target_id: Mapped[str] = mapped_column(String(100), ForeignKey("targets.target_id"))
    
    # Host info
    hostname: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False)
    
    # Services
    ports: Mapped[dict] = mapped_column(JSON, default=dict)  # port -> service mapping
    services: Mapped[dict] = mapped_column(JSON, default=dict)
    
    # Fingerprinting
    os_guess: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    technologies: Mapped[list] = mapped_column(JSON, default=list)
    
    # Provenance
    discovered_by: Mapped[str] = mapped_column(String(100), nullable=False)
    discovered_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    # Relationship
    target = relationship("Target", back_populates="hosts")


class Endpoint(Base):
    """HTTP endpoints & parameters."""

    __tablename__ = "endpoints"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    target_id: Mapped[str] = mapped_column(String(100), ForeignKey("targets.target_id"))
    
    # Endpoint info
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    method: Mapped[str] = mapped_column(String(10), nullable=False)
    
    # Parameters
    query_params: Mapped[list] = mapped_column(JSON, default=list)
    body_params: Mapped[list] = mapped_column(JSON, default=list)
    headers: Mapped[dict] = mapped_column(JSON, default=dict)
    
    # Response characteristics
    status_codes: Mapped[list] = mapped_column(JSON, default=list)
    content_types: Mapped[list] = mapped_column(JSON, default=list)
    response_patterns: Mapped[dict] = mapped_column(JSON, default=dict)
    
    # Auth & session
    requires_auth: Mapped[bool] = mapped_column(Boolean, default=False)
    auth_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    # Technologies
    technologies: Mapped[list] = mapped_column(JSON, default=list)
    frameworks: Mapped[list] = mapped_column(JSON, default=list)
    
    # Provenance
    discovered_by: Mapped[str] = mapped_column(String(100), nullable=False)
    discovered_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    # Relationship
    target = relationship("Target", back_populates="endpoints")


class TestResult(Base):
    """Test execution results."""

    __tablename__ = "test_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    target_id: Mapped[str] = mapped_column(String(100), ForeignKey("targets.target_id"))
    
    # Test info
    test_id: Mapped[str] = mapped_column(String(100), nullable=False)
    test_name: Mapped[str] = mapped_column(String(255), nullable=False)
    
    # Context
    endpoint_url: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)
    host: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Result
    status: Mapped[str] = mapped_column(String(50), nullable=False)  # pass/fail/error/skip
    finding: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Evidence
    evidence: Mapped[dict] = mapped_column(JSON, default=dict)
    confidence: Mapped[float] = mapped_column(default=0.0)
    
    # Metadata
    executed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    executed_by: Mapped[str] = mapped_column(String(100), nullable=False)
    
    # Notes
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class ReconSession(Base):
    """Recon session tracking."""

    __tablename__ = "recon_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    target_id: Mapped[str] = mapped_column(String(100), ForeignKey("targets.target_id"))
    
    session_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    session_type: Mapped[str] = mapped_column(String(50), nullable=False)  # nmap/burp/subfinder
    
    # Delta tracking
    new_findings: Mapped[dict] = mapped_column(JSON, default=dict)
    changed_findings: Mapped[dict] = mapped_column(JSON, default=dict)
    
    # Metadata
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="running")
