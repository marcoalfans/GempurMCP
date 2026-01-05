"""Database initialization utilities."""

import logging
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from .targets.models import Base as TargetBase
from .knowledge.models import Base as KnowledgeBase

logger = logging.getLogger("gempur-mcp.db")


def init_target_db(db_path: Path) -> None:
    """
    Initialize target database with schema.
    
    Args:
        db_path: Path to target database file
    """
    # Ensure directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Check if database already exists
    db_exists = db_path.exists()
    
    # Create database engine
    db_url = f"sqlite:///{db_path}"
    engine = create_engine(db_url, echo=False)
    
    # Create all tables (safe to call even if tables exist)
    if not db_exists:
        logger.info(f"Creating target database schema at {db_path}")
        TargetBase.metadata.create_all(engine)
        logger.info("Target database initialized successfully")
    else:
        logger.info(f"Using existing target database at {db_path}")
        # Still call create_all to ensure schema is up-to-date
        TargetBase.metadata.create_all(engine)
    
    return engine


def init_knowledge_db(db_path: Path) -> None:
    """
    Initialize knowledge database with schema.
    
    Args:
        db_path: Path to knowledge database file
    """
    # Ensure directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Check if database already exists
    db_exists = db_path.exists()
    
    # Create database engine
    db_url = f"sqlite:///{db_path}"
    engine = create_engine(db_url, echo=False)
    
    # Create all tables (safe to call even if tables exist)
    if not db_exists:
        logger.info(f"Creating knowledge database schema at {db_path}")
        KnowledgeBase.metadata.create_all(engine)
        logger.info("Knowledge database initialized successfully")
    else:
        logger.info(f"Using existing knowledge database at {db_path}")
        # Still call create_all to ensure schema is up-to-date
        KnowledgeBase.metadata.create_all(engine)
    
    return engine


def populate_target_from_burp(target_db_engine: Any, burp_scanner_results: dict) -> None:
    """
    Populate target database from Burp Suite scanner results.
    
    Args:
        target_db_engine: SQLAlchemy engine for target database
        burp_scanner_results: Scanner results from Burp Suite
    """
    from .targets.models import Target, Host, Endpoint
    
    logger.info("Populating target database from Burp Suite scanner results")
    
    with Session(target_db_engine) as session:
        # Extract base URL from first issue
        if not burp_scanner_results:
            logger.warning("No scanner results to populate")
            return
            
        base_url = burp_scanner_results[0].get("baseUrl", "")
        http_service = burp_scanner_results[0].get("httpService", {})
        host = http_service.get("host", "")
        port = http_service.get("port", 443)
        secure = http_service.get("secure", True)
        
        # Check if target already exists
        existing_target = session.query(Target).filter_by(target_id=host).first()
        # Extract scanner issues metadata for better semantic search
        scanner_issues = []
        for issue in burp_scanner_results:
            scanner_issues.append({
                'name': issue.get('name', ''),
                'detail': issue.get('detail', ''),
                'severity': issue.get('severity', ''),
                'confidence': issue.get('confidence', ''),
                'baseUrl': issue.get('baseUrl', '')
            })
        
        if existing_target:
            logger.info(f"Target {host} already exists, updating scanner metadata...")
            target = existing_target
            # Update metadata dengan scanner issues
            target.scanner_metadata = target.scanner_metadata or {}
            target.scanner_metadata['scanner_issues'] = scanner_issues
            target.scanner_metadata['last_burp_import'] = __import__('datetime').datetime.now().isoformat()
        else:
            # Create new target dengan scanner metadata
            logger.info(f"Creating new target: {host}")
            target = Target(
                target_id=host,
                name=f"Target: {host}",
                scope={"domains": [host], "ports": [port]},
                out_of_scope={},
                engagement_type="web_app",
                status="active",
                scanner_metadata={
                    'scanner_issues': scanner_issues,
                    'burp_import_date': __import__('datetime').datetime.now().isoformat()
                }
            )
            session.add(target)
            session.flush()
        
        # Check if host already exists
        existing_host = session.query(Host).filter_by(
            target_id=host,
            ip_address=host
        ).first()
        
        if not existing_host:
            # Create host entry
            host_entry = Host(
                target_id=host,
                ip_address=host,
                hostname=host,
                ports=[port],
                services=[{"port": port, "protocol": "https" if secure else "http"}],
                technologies=["nginx/1.24.0", "PHP/7.4.33", "Laravel"],
                os_guess="",
                discovered_by="burp_import"
            )
            session.add(host_entry)
            logger.info(f"Added host entry for {host}")
        
        # Add endpoints from scanner results
        endpoints_added = 0
        for issue in burp_scanner_results:
            for req_resp in issue.get("requestResponses", []):
                request = req_resp.get("request", "")
                if not request:
                    continue
                
                # Parse request line
                lines = request.split("\r\n")
                if not lines:
                    continue
                    
                request_line = lines[0]
                parts = request_line.split(" ")
                if len(parts) < 2:
                    continue
                
                method = parts[0]
                path = parts[1]
                url = f"{base_url}{path}" if not path.startswith("http") else path
                
                # Check if endpoint already exists
                existing_endpoint = session.query(Endpoint).filter_by(
                    target_id=host,
                    url=url,
                    method=method
                ).first()
                
                if not existing_endpoint:
                    # Extract parameters from request
                    query_params = []
                    if "?" in path:
                        query_string = path.split("?", 1)[1]
                        for param in query_string.split("&"):
                            if "=" in param:
                                param_name = param.split("=", 1)[0]
                                query_params.append({"name": param_name, "type": "query"})
                    
                    endpoint = Endpoint(
                        target_id=host,
                        url=url,
                        method=method,
                        query_params=query_params,
                        technologies=["nginx", "PHP", "Laravel"],
                        requires_auth=False,  # Will be updated based on analysis
                        discovered_by="burp_import"
                    )
                    session.add(endpoint)
                    endpoints_added += 1
        
        session.commit()
        logger.info(f"Added {endpoints_added} new endpoints to database")


def get_or_create_databases(knowledge_db_path: Path, target_db_path: Path) -> tuple[Any, Any]:
    """
    Get or create both knowledge and target databases.
    
    Args:
        knowledge_db_path: Path to knowledge database
        target_db_path: Path to target database
    
    Returns:
        Tuple of (knowledge_engine, target_engine)
    """
    knowledge_engine = init_knowledge_db(knowledge_db_path)
    target_engine = init_target_db(target_db_path)
    
    return knowledge_engine, target_engine
