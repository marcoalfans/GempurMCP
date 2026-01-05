"""Attack surface analyzer."""

from typing import Any, Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime
from sqlalchemy.orm import Session

from ..targets.models import Target, Host, Endpoint
from ..knowledge.models import AttackPattern, TestCase
from ..knowledge.vector_store import VectorStore


@dataclass
class AttackSurface:
    """Representasi attack surface hasil analisis."""

    target_id: str
    endpoints: List[Dict[str, Any]]
    hosts: List[Dict[str, Any]]
    technologies: List[str]
    auth_mechanisms: List[str]
    parameters: List[Dict[str, Any]]
    patterns_detected: List[str]
    analysis_timestamp: datetime
    scanner_metadata: Optional[Dict[str, Any]] = None  # Burp scanner issues & context


@dataclass
class TestCandidate:
    """Kandidat test yang teridentifikasi."""

    test_id: str
    test_name: str
    pattern_id: str
    applicable_to: str  # URL/host/endpoint
    rationale: str
    confidence: float
    priority: int
    prerequisites: List[str]
    complexity: str
    impact: str


class AttackSurfaceAnalyzer:
    """Analyzer untuk mengidentifikasi attack surface & test candidates."""

    def __init__(self, knowledge_db: Any, target_db: Any, vector_store: Optional[VectorStore] = None):
        """Initialize analyzer dengan database connections."""
        self.knowledge_db = knowledge_db
        self.target_db = target_db
        self.vector_store = vector_store

    async def analyze_target(self, target_id: str) -> AttackSurface:
        """
        Analisis attack surface untuk target.
        
        Args:
            target_id: Target identifier
            
        Returns:
            AttackSurface object dengan hasil analisis
        """
        # Ambil data target dari database
        endpoints = await self._get_target_endpoints(target_id)
        hosts = await self._get_target_hosts(target_id)
        
        # Extract technologies & patterns
        technologies = self._extract_technologies(endpoints, hosts)
        auth_mechanisms = self._identify_auth_mechanisms(endpoints)
        parameters = self._extract_parameters(endpoints)
        patterns = self._detect_patterns(endpoints, hosts)
        
        # Extract scanner metadata from target (Burp issues)
        scanner_metadata = await self._get_scanner_metadata(target_id)
        
        return AttackSurface(
            target_id=target_id,
            endpoints=endpoints,
            hosts=hosts,
            technologies=technologies,
            auth_mechanisms=auth_mechanisms,
            parameters=parameters,
            patterns_detected=patterns,
            analysis_timestamp=datetime.utcnow(),
            scanner_metadata=scanner_metadata,
        )

    async def identify_test_candidates(
        self, attack_surface: AttackSurface
    ) -> List[TestCandidate]:
        """
        Identifikasi test candidates berdasarkan attack surface.
        
        Args:
            attack_surface: AttackSurface object
            
        Returns:
            List of TestCandidate
        """
        candidates = []
        
        # Query knowledge DB untuk test cases yang applicable
        test_cases = await self._query_applicable_tests(attack_surface)
        
        for test_case in test_cases:
            # Evaluasi applicability
            is_applicable, rationale = self._evaluate_applicability(
                test_case, attack_surface
            )
            
            if is_applicable:
                # Tentukan target spesifik (endpoint/host)
                targets = self._identify_test_targets(test_case, attack_surface)
                
                for target in targets:
                    candidate = TestCandidate(
                        test_id=test_case["test_id"],
                        test_name=test_case["name"],
                        pattern_id=test_case["pattern_id"],
                        applicable_to=target,
                        rationale=rationale,
                        confidence=self._calculate_confidence(test_case, attack_surface),
                        priority=self._calculate_priority(test_case, attack_surface),
                        prerequisites=test_case.get("prerequisites", []),
                        complexity=test_case["complexity"],
                        impact=test_case["impact"],
                    )
                    candidates.append(candidate)
        
        return candidates

    async def explain_recommendation(self, candidate: TestCandidate) -> str:
        """
        Generate penjelasan untuk rekomendasi test.
        
        Args:
            candidate: TestCandidate object
            
        Returns:
            Penjelasan dalam natural language
        """
        # Ambil detail dari knowledge DB
        test_details = await self._get_test_details(candidate.test_id)
        pattern_details = await self._get_pattern_details(candidate.pattern_id)
        
        explanation = f"""
# Test Recommendation: {candidate.test_name}

## Target
- **Applicable to:** {candidate.applicable_to}
- **Priority:** {candidate.priority}/10
- **Confidence:** {candidate.confidence:.0%}

## Rationale
{candidate.rationale}

## Attack Pattern
**Pattern ID:** {pattern_details['pattern_id']}
**Category:** {pattern_details['category']}

{pattern_details['description']}

## Test Objective
{test_details['objective']}

## Complexity & Impact
- **Complexity:** {candidate.complexity}
- **Potential Impact:** {candidate.impact}

## Prerequisites
{self._format_prerequisites(candidate.prerequisites)}

## Expected Outcomes
{self._format_success_indicators(test_details.get('success_indicators', []))}

## Notes
- This test requires human approval before execution
- Results will be logged for audit trail
- False positive patterns will be checked automatically
"""
        return explanation.strip()

    # Private helper methods
    
    async def _get_target_endpoints(self, target_id: str) -> List[Dict[str, Any]]:
        """Get endpoints dari target DB."""
        if not self.target_db:
            return []
        
        try:
            with Session(self.target_db) as session:
                endpoints = session.query(Endpoint).filter(
                    Endpoint.target_id == target_id
                ).all()
                
                result = []
                for ep in endpoints:
                    result.append({
                        "url": ep.url,
                        "method": ep.method,
                        "query_params": ep.query_params or [],
                        "body_params": ep.body_params or [],
                        "headers": ep.headers or {},
                        "status_codes": ep.status_codes or [],
                        "content_types": ep.content_types or [],
                        "requires_auth": ep.requires_auth,
                        "auth_type": ep.auth_type,
                        "technologies": ep.technologies or [],
                        "frameworks": ep.frameworks or [],
                    })
                
                return result
        except Exception as e:
            print(f"Error querying endpoints: {e}")
            return []

    async def _get_target_hosts(self, target_id: str) -> List[Dict[str, Any]]:
        """Get hosts dari target DB."""
        if not self.target_db:
            return []
        
        try:
            with Session(self.target_db) as session:
                hosts = session.query(Host).filter(
                    Host.target_id == target_id
                ).all()
                
                result = []
                for host in hosts:
                    result.append({
                        "hostname": host.hostname,
                        "ip_address": host.ip_address,
                        "ports": host.ports or {},
                        "services": host.services or {},
                        "os_guess": host.os_guess,
                        "technologies": host.technologies or [],
                        "discovered_by": host.discovered_by,
                    })
                
                return result
        except Exception as e:
            print(f"Error querying hosts: {e}")
            return []

    async def _get_scanner_metadata(self, target_id: str) -> Dict[str, Any]:
        """Get scanner metadata (Burp issues) dari target DB."""
        if not self.target_db:
            return {}
        
        try:
            with Session(self.target_db) as session:
                target = session.query(Target).filter(Target.target_id == target_id).first()
                
                if target and hasattr(target, 'metadata') and target.metadata:
                    # Handle both dict and MetaData object
                    metadata = target.metadata
                    if isinstance(metadata, dict):
                        return {
                            'issues': metadata.get('scanner_issues', []),
                            'import_date': metadata.get('burp_import_date', ''),
                            'last_update': metadata.get('last_burp_import', '')
                        }
                    else:
                        # MetaData object - try to access as dict
                        return {
                            'issues': getattr(metadata, 'scanner_issues', []),
                            'import_date': getattr(metadata, 'burp_import_date', ''),
                            'last_update': getattr(metadata, 'last_burp_import', '')
                        }
                
                return {}
        except Exception as e:
            print(f"Error querying scanner metadata: {e}")
            return {}

    def _extract_technologies(
        self, endpoints: List[Dict], hosts: List[Dict]
    ) -> List[str]:
        """Extract unique technologies dari endpoints & hosts."""
        techs = set()
        for endpoint in endpoints:
            techs.update(endpoint.get("technologies", []))
        for host in hosts:
            techs.update(host.get("technologies", []))
        return sorted(list(techs))

    def _identify_auth_mechanisms(self, endpoints: List[Dict]) -> List[str]:
        """Identify auth mechanisms yang digunakan."""
        auth_types = set()
        for endpoint in endpoints:
            if endpoint.get("requires_auth"):
                auth_type = endpoint.get("auth_type", "unknown")
                auth_types.add(auth_type)
        return sorted(list(auth_types))

    def _extract_parameters(self, endpoints: List[Dict]) -> List[Dict[str, Any]]:
        """Extract semua parameters dengan metadata."""
        params = []
        for endpoint in endpoints:
            for param in endpoint.get("query_params", []):
                params.append({
                    "name": param,
                    "type": "query",
                    "endpoint": endpoint["url"],
                })
            for param in endpoint.get("body_params", []):
                params.append({
                    "name": param,
                    "type": "body",
                    "endpoint": endpoint["url"],
                })
        return params

    def _detect_patterns(
        self, endpoints: List[Dict], hosts: List[Dict]
    ) -> List[str]:
        """Detect patterns dari data yang ada."""
        patterns = []
        
        # Detect dari endpoints
        for endpoint in endpoints:
            if not isinstance(endpoint, dict):
                continue
            # Check untuk common patterns
            if any(p in endpoint.get("url", "") for p in ["id=", "file=", "page="]):
                patterns.append("parameterized_endpoints")
            
            if endpoint.get("method") in ["POST", "PUT", "DELETE"]:
                patterns.append("state_changing_endpoints")
        
        # Detect dari hosts
        for host in hosts:
            if not isinstance(host, dict):
                continue
            ports = host.get("ports", {})
            if isinstance(ports, dict):
                if ports.get("3306") or ports.get("5432"):
                    patterns.append("database_exposed")
        
        return list(set(patterns))

    async def _query_applicable_tests(
        self, attack_surface: AttackSurface
    ) -> List[Dict[str, Any]]:
        """Query knowledge DB untuk test cases yang mungkin applicable menggunakan RAG."""
        if not self.knowledge_db:
            return []
        
        # Build ENHANCED semantic query using scanner issues (HIGH PRIORITY)
        query_parts = []
        
        # 1. HIGHEST PRIORITY: Scanner issue names and details (direct from Burp)
        scanner_metadata = attack_surface.__dict__.get('scanner_metadata', {})
        if scanner_metadata and scanner_metadata.get('issues'):
            for issue in scanner_metadata.get('issues', [])[:5]:  # Top 5 issues
                issue_text = f"{issue.get('name', '')} {issue.get('detail', '')}".strip()
                if issue_text:
                    query_parts.append(issue_text)
        
        # 2. HIGH PRIORITY: Patterns detected
        if attack_surface.patterns_detected:
            for pattern in attack_surface.patterns_detected:
                query_parts.append(f"security testing for {pattern}")
        
        # 3. MEDIUM PRIORITY: Technologies
        if attack_surface.technologies:
            tech_str = ', '.join(attack_surface.technologies[:3])
            query_parts.append(f"{tech_str} web application security")
        
        # 4. LOW PRIORITY: HTTP methods
        if attack_surface.endpoints:
            methods = list(set(ep['method'] for ep in attack_surface.endpoints[:5]))
            if 'POST' in methods or 'PUT' in methods or 'DELETE' in methods:
                query_parts.append("state-changing operations testing")
        
        # Build multi-query for better semantic matching
        query_text = " ".join(query_parts) if query_parts else "web application security testing"
        
        results = []
        
        # Semantic search via FAISS
        if self.vector_store and self.vector_store.index and self.vector_store.index.ntotal > 0:
            semantic_results = self.vector_store.search(
                query_text,
                top_k=10,
                return_scores=True
            )
            
            # Get full test case details dari SQLite
            with Session(self.knowledge_db) as session:
                for result in semantic_results:
                    if result['type'] == 'test_case':
                        test = session.query(TestCase).filter_by(
                            test_id=result['test_id']
                        ).first()
                        
                        if test:
                            results.append({
                                'test_id': test.test_id,
                                'name': test.name,
                                'pattern_id': test.pattern_id,
                                'description': test.description,
                                'objective': test.objective,
                                'applies_when': test.applies_when,
                                'prerequisites': test.prerequisites,
                                'method': test.method,
                                'complexity': 'medium',  # From pattern
                                'impact': 'medium',  # From pattern
                                'semantic_score': result.get('similarity_score', 0.0),
                            })
        
        return results[:10]  # Top 10 test candidates

    def _evaluate_applicability(
        self, test_case: Dict, attack_surface: AttackSurface
    ) -> tuple[bool, str]:
        """Evaluate apakah test case applicable untuk attack surface."""
        # TODO: Implement actual evaluation logic
        return True, "Test applicable based on detected patterns"

    def _identify_test_targets(
        self, test_case: Dict, attack_surface: AttackSurface
    ) -> List[str]:
        """Identify specific targets untuk test case."""
        targets = []
        
        # Default: return base domain/target
        if attack_surface.endpoints:
            # Use first endpoint as representative
            targets.append(attack_surface.endpoints[0].get('url', attack_surface.target_id))
        elif attack_surface.hosts:
            # Use first host
            host = attack_surface.hosts[0]
            hostname = host.get('hostname') or host.get('ip_address', attack_surface.target_id)
            targets.append(hostname)
        else:
            # Fallback to target_id
            targets.append(attack_surface.target_id)
        
        return targets

    def _calculate_confidence(
        self, test_case: Dict, attack_surface: AttackSurface
    ) -> float:
        """Calculate confidence score."""
        # TODO: Implement actual confidence calculation
        return 0.85

    def _calculate_priority(
        self, test_case: Dict, attack_surface: AttackSurface
    ) -> int:
        """Calculate priority score (1-10)."""
        # Base priority dari test case
        impact_weights = {"low": 2, "medium": 5, "high": 8, "critical": 10}
        base_priority = impact_weights.get(test_case.get("impact", "medium"), 5)
        
        # Adjust berdasarkan context
        # TODO: Implement more sophisticated priority calculation
        
        return min(10, max(1, base_priority))

    async def _get_test_details(self, test_id: str) -> Dict[str, Any]:
        """Get test details dari knowledge DB."""
        # TODO: Implement actual DB query
        return {"test_id": test_id, "objective": "Test objective"}

    async def _get_pattern_details(self, pattern_id: str) -> Dict[str, Any]:
        """Get pattern details dari knowledge DB."""
        # TODO: Implement actual DB query
        return {
            "pattern_id": pattern_id,
            "category": "web",
            "description": "Pattern description",
        }

    def _format_prerequisites(self, prerequisites: List[str]) -> str:
        """Format prerequisites untuk display."""
        if not prerequisites:
            return "- No specific prerequisites"
        return "\n".join(f"- {p}" for p in prerequisites)

    def _format_success_indicators(self, indicators: List[str]) -> str:
        """Format success indicators untuk display."""
        if not indicators:
            return "- See test documentation"
        return "\n".join(f"- {i}" for i in indicators)
