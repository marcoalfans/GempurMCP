"""Standalone database utilities untuk MCP tools.

Modul ini menyediakan akses database yang tidak bergantung pada MCP server running.
Sangat penting untuk integrasi dengan Claude Desktop.
"""

from pathlib import Path
from typing import Any, Tuple

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from ..config import settings


def get_standalone_db_engines() -> Tuple[Any, Any]:
    """
    Get or create database engines untuk standalone tool execution.
    
    Fungsi ini memastikan tools bisa bekerja tanpa MCP server running,
    yang essential untuk Claude Desktop integration.
    
    Returns:
        Tuple of (knowledge_engine, target_engine)
    """
    from ..targets.models import Base as TargetBase
    from ..knowledge.models import Base as KnowledgeBase
    
    # Initialize Target Database
    target_db_path = settings.target_db_path
    target_db_path.parent.mkdir(parents=True, exist_ok=True)
    
    target_db_url = f"sqlite:///{target_db_path}"
    target_engine = create_engine(target_db_url, echo=False)
    
    # Ensure schema exists
    TargetBase.metadata.create_all(target_engine)
    
    # Initialize Knowledge Database
    knowledge_db_path = settings.knowledge_db_path
    knowledge_db_path.parent.mkdir(parents=True, exist_ok=True)
    
    knowledge_db_url = f"sqlite:///{knowledge_db_path}"
    knowledge_engine = create_engine(knowledge_db_url, echo=False)
    
    # Ensure schema exists
    KnowledgeBase.metadata.create_all(knowledge_engine)
    
    return knowledge_engine, target_engine


def get_target_from_db(target_id: str, target_db: Any = None) -> Any:
    """
    Get target object from database.
    
    Args:
        target_id: Target identifier
        target_db: Database engine (optional, will create if None)
    
    Returns:
        Target object or None
    """
    from ..targets.models import Target
    
    if not target_db:
        _, target_db = get_standalone_db_engines()
    
    with Session(target_db) as session:
        return session.query(Target).filter_by(target_id=target_id).first()


def verify_target_exists(target_id: str, target_db: Any = None) -> bool:
    """
    Verify if target exists in database.
    
    Args:
        target_id: Target identifier
        target_db: Database engine (optional)
    
    Returns:
        True if target exists
    """
    return get_target_from_db(target_id, target_db) is not None


def get_database_stats(target_db: Any = None) -> dict:
    """
    Get database statistics.
    
    Args:
        target_db: Database engine (optional)
    
    Returns:
        Dictionary with counts
    """
    from ..targets.models import Target, Host, Endpoint
    
    if not target_db:
        _, target_db = get_standalone_db_engines()
    
    with Session(target_db) as session:
        return {
            'targets': session.query(Target).count(),
            'hosts': session.query(Host).count(),
            'endpoints': session.query(Endpoint).count(),
        }
