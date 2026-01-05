"""Knowledge pack importer untuk populate database."""

import json
from pathlib import Path
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from .models import AttackPattern, TestCase, CVEKnowledge, Heuristic
from .vector_store import VectorStore


class KnowledgePackImporter:
    """Import knowledge packs ke database + vector store."""
    
    def __init__(self, db_engine, vector_store: VectorStore):
        """
        Initialize importer.
        
        Args:
            db_engine: SQLAlchemy engine
            vector_store: VectorStore instance
        """
        self.db_engine = db_engine
        self.vector_store = vector_store
    
    def import_pack(self, pack_path: Path):
        """
        Import knowledge pack dari directory.
        
        Pack structure:
        pack_name/
          pack.json          # Metadata
          patterns/          # Attack patterns
            *.json
          tests/             # Test cases
            *.json
          cves/              # CVE knowledge (optional)
            *.json
          heuristics/        # Reasoning heuristics (optional)
            *.json
        """
        if not pack_path.is_dir():
            raise ValueError(f"Pack path tidak ditemukan: {pack_path}")
        
        # Load pack metadata
        pack_meta_path = pack_path / "pack.json"
        if not pack_meta_path.exists():
            raise ValueError(f"pack.json tidak ditemukan di {pack_path}")
        
        with open(pack_meta_path) as f:
            pack_meta = json.load(f)
        
        print(f"\n📦 Importing knowledge pack: {pack_meta['name']}")
        print(f"   Version: {pack_meta['version']}")
        print(f"   Description: {pack_meta['description']}")
        
        # Import components
        stats = {
            'patterns': 0,
            'tests': 0,
            'cves': 0,
            'heuristics': 0,
        }
        
        # 1. Attack Patterns
        patterns_dir = pack_path / "patterns"
        if patterns_dir.exists():
            stats['patterns'] = self._import_attack_patterns(patterns_dir)
        
        # 2. Test Cases
        tests_dir = pack_path / "tests"
        if tests_dir.exists():
            stats['tests'] = self._import_test_cases(tests_dir)
        
        # 3. CVE Knowledge (optional)
        cves_dir = pack_path / "cves"
        if cves_dir.exists():
            stats['cves'] = self._import_cves(cves_dir)
        
        # 4. Heuristics (optional)
        heuristics_dir = pack_path / "heuristics"
        if heuristics_dir.exists():
            stats['heuristics'] = self._import_heuristics(heuristics_dir)
        
        # Save vector store
        self.vector_store.save()
        
        print(f"\n✅ Import complete!")
        print(f"   Patterns: {stats['patterns']}")
        print(f"   Tests: {stats['tests']}")
        print(f"   CVEs: {stats['cves']}")
        print(f"   Heuristics: {stats['heuristics']}")
        
        return stats
    
    def _import_attack_patterns(self, patterns_dir: Path) -> int:
        """Import attack patterns dari JSON files."""
        pattern_files = list(patterns_dir.glob("*.json"))
        if not pattern_files:
            return 0
        
        print(f"\n   Importing {len(pattern_files)} attack patterns...")
        
        # Prepare for vector store
        documents_for_embedding = []
        
        with Session(self.db_engine) as session:
            for pattern_file in pattern_files:
                with open(pattern_file) as f:
                    data = json.load(f)
                
                # Create AttackPattern
                pattern = AttackPattern(
                    pattern_id=data['pattern_id'],
                    name=data['name'],
                    category=data['category'],
                    description=data['description'],
                    required_conditions=data.get('required_conditions', {}),
                    preconditions=data.get('preconditions', {}),
                    complexity=data['complexity'],
                    impact=data['impact'],
                    references=data.get('references', {}),
                    mitre_id=data.get('mitre_id'),
                )
                
                # Merge or insert
                existing = session.query(AttackPattern).filter_by(
                    pattern_id=data['pattern_id']
                ).first()
                
                if existing:
                    # Update existing
                    for key, value in pattern.__dict__.items():
                        if not key.startswith('_'):
                            setattr(existing, key, value)
                else:
                    session.add(pattern)
                
                # Prepare for embedding
                documents_for_embedding.append({
                    'id': f"pattern:{data['pattern_id']}",
                    'text': f"{data['name']}. {data['description']}",
                    'type': 'attack_pattern',
                    'pattern_id': data['pattern_id'],
                    'category': data['category'],
                })
            
            session.commit()
        
        # Add ke vector store
        if documents_for_embedding:
            self.vector_store.add_documents(documents_for_embedding)
        
        return len(pattern_files)
    
    def _import_test_cases(self, tests_dir: Path) -> int:
        """Import test cases dari JSON files."""
        test_files = list(tests_dir.glob("*.json"))
        if not test_files:
            return 0
        
        print(f"   Importing {len(test_files)} test cases...")
        
        documents_for_embedding = []
        
        with Session(self.db_engine) as session:
            for test_file in test_files:
                with open(test_file) as f:
                    data = json.load(f)
                
                test = TestCase(
                    test_id=data['test_id'],
                    name=data['name'],
                    pattern_id=data['pattern_id'],
                    description=data['description'],
                    objective=data['objective'],
                    applies_when=data.get('applies_when', {}),
                    prerequisites=data.get('prerequisites', {}),
                    method=data['method'],
                    tool_required=data.get('tool_required'),
                    success_indicators=data.get('success_indicators', []),
                    false_positive_patterns=data.get('false_positive_patterns', []),
                )
                
                existing = session.query(TestCase).filter_by(
                    test_id=data['test_id']
                ).first()
                
                if existing:
                    for key, value in test.__dict__.items():
                        if not key.startswith('_'):
                            setattr(existing, key, value)
                else:
                    session.add(test)
                
                # Prepare for embedding
                documents_for_embedding.append({
                    'id': f"test:{data['test_id']}",
                    'text': f"{data['name']}. {data['objective']}",
                    'type': 'test_case',
                    'test_id': data['test_id'],
                    'pattern_id': data['pattern_id'],
                })
            
            session.commit()
        
        if documents_for_embedding:
            self.vector_store.add_documents(documents_for_embedding)
        
        return len(test_files)
    
    def _import_cves(self, cves_dir: Path) -> int:
        """Import CVE knowledge dari JSON files."""
        cve_files = list(cves_dir.glob("*.json"))
        if not cve_files:
            return 0
        
        print(f"   Importing {len(cve_files)} CVEs...")
        
        documents_for_embedding = []
        
        with Session(self.db_engine) as session:
            for cve_file in cve_files:
                with open(cve_file) as f:
                    data = json.load(f)
                
                cve = CVEKnowledge(
                    cve_id=data['cve_id'],
                    description=data['description'],
                    severity=data['severity'],
                    cvss_score=data.get('cvss_score'),
                    affected_products=data.get('affected_products', []),
                    affected_versions=data.get('affected_versions', {}),
                    detection_methods=data.get('detection_methods', []),
                    exploitation_complexity=data['exploitation_complexity'],
                    requires_auth=data.get('requires_auth', False),
                    requires_user_interaction=data.get('requires_user_interaction', False),
                    references=data.get('references', []),
                )
                
                existing = session.query(CVEKnowledge).filter_by(
                    cve_id=data['cve_id']
                ).first()
                
                if existing:
                    for key, value in cve.__dict__.items():
                        if not key.startswith('_'):
                            setattr(existing, key, value)
                else:
                    session.add(cve)
                
                # Prepare for embedding
                documents_for_embedding.append({
                    'id': f"cve:{data['cve_id']}",
                    'text': f"{data['cve_id']}. {data['description']}",
                    'type': 'cve',
                    'cve_id': data['cve_id'],
                    'severity': data['severity'],
                })
            
            session.commit()
        
        if documents_for_embedding:
            self.vector_store.add_documents(documents_for_embedding)
        
        return len(cve_files)
    
    def _import_heuristics(self, heuristics_dir: Path) -> int:
        """Import heuristics dari JSON files."""
        heuristic_files = list(heuristics_dir.glob("*.json"))
        if not heuristic_files:
            return 0
        
        print(f"   Importing {len(heuristic_files)} heuristics...")
        
        with Session(self.db_engine) as session:
            for heuristic_file in heuristic_files:
                with open(heuristic_file) as f:
                    data = json.load(f)
                
                heuristic = Heuristic(
                    heuristic_id=data['heuristic_id'],
                    name=data['name'],
                    category=data['category'],
                    condition=data['condition'],
                    action=data['action'],
                    priority=data.get('priority', 5),
                    confidence=data.get('confidence', 0.8),
                    rationale=data['rationale'],
                    enabled=data.get('enabled', True),
                )
                
                existing = session.query(Heuristic).filter_by(
                    heuristic_id=data['heuristic_id']
                ).first()
                
                if existing:
                    for key, value in heuristic.__dict__.items():
                        if not key.startswith('_'):
                            setattr(existing, key, value)
                else:
                    session.add(heuristic)
            
            session.commit()
        
        return len(heuristic_files)
