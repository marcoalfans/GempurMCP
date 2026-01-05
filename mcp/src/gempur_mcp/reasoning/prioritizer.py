"""Test plan generator & prioritizer."""

from typing import Any, Dict, List
from dataclasses import dataclass, field
from datetime import datetime

from .analyzer import TestCandidate


@dataclass
class TestPlan:
    """Test plan dengan prioritization."""

    plan_id: str
    target_id: str
    test_phases: List["TestPhase"]
    total_tests: int
    estimated_duration: str
    created_at: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TestPhase:
    """Fase dalam test plan."""

    phase_number: int
    phase_name: str
    description: str
    tests: List[TestCandidate]
    prerequisites_met: bool
    estimated_duration: str


class TestPlanGenerator:
    """Generator untuk test plans yang prioritized & structured."""

    def __init__(self, analyzer: Any):
        """Initialize generator dengan analyzer."""
        self.analyzer = analyzer

    async def generate_test_plan(
        self,
        target_id: str,
        candidates: List[TestCandidate],
        max_tests: int = 10,
    ) -> TestPlan:
        """
        Generate test plan dari candidates.
        
        Args:
            target_id: Target identifier
            candidates: List of test candidates
            max_tests: Maximum tests dalam plan
            
        Returns:
            TestPlan object
        """
        # Sort candidates berdasarkan priority & confidence
        sorted_candidates = self._prioritize_candidates(candidates)
        
        # Select top candidates
        selected = sorted_candidates[:max_tests]
        
        # Group into phases
        phases = self._organize_into_phases(selected)
        
        # Calculate estimates
        duration = self._estimate_duration(selected)
        
        plan_id = f"plan_{target_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        return TestPlan(
            plan_id=plan_id,
            target_id=target_id,
            test_phases=phases,
            total_tests=len(selected),
            estimated_duration=duration,
            created_at=datetime.utcnow(),
            metadata={
                "total_candidates": len(candidates),
                "selected": len(selected),
                "filtering_criteria": "priority + confidence",
            },
        )

    def _prioritize_candidates(
        self, candidates: List[TestCandidate]
    ) -> List[TestCandidate]:
        """
        Prioritize candidates berdasarkan multiple factors.
        
        Priority factors:
        - Priority score (from analyzer)
        - Confidence score
        - Impact level
        - Complexity (prefer lower complexity first)
        """
        def score_candidate(c: TestCandidate) -> float:
            """Calculate composite score."""
            impact_weights = {"low": 0.5, "medium": 1.0, "high": 1.5, "critical": 2.0}
            complexity_weights = {"low": 1.0, "medium": 0.8, "high": 0.6}
            
            score = (
                c.priority * 10 +  # Priority contributes most
                c.confidence * 15 +  # Confidence is important
                impact_weights.get(c.impact, 1.0) * 5 +
                complexity_weights.get(c.complexity, 0.8) * 3
            )
            return score
        
        return sorted(candidates, key=score_candidate, reverse=True)

    def _organize_into_phases(
        self, candidates: List[TestCandidate]
    ) -> List[TestPhase]:
        """
        Organize tests into logical phases.
        
        Phases:
        1. Reconnaissance & Information Gathering
        2. Authentication & Session Testing
        3. Input Validation & Injection
        4. Business Logic & Authorization
        5. Advanced & Specialized Tests
        """
        phases_config = {
            1: {
                "name": "Reconnaissance",
                "description": "Information gathering & fingerprinting",
                "keywords": ["info", "recon", "fingerprint", "enumerate"],
            },
            2: {
                "name": "Authentication",
                "description": "Authentication & session management testing",
                "keywords": ["auth", "session", "login", "token"],
            },
            3: {
                "name": "Input Validation",
                "description": "Input validation & injection testing",
                "keywords": ["injection", "xss", "sqli", "input", "validation"],
            },
            4: {
                "name": "Business Logic",
                "description": "Business logic & authorization testing",
                "keywords": ["authz", "authorization", "access", "privilege"],
            },
            5: {
                "name": "Advanced Testing",
                "description": "Advanced & specialized security tests",
                "keywords": ["advanced", "race", "crypto", "xxe"],
            },
        }
        
        # Assign candidates to phases
        phase_assignments: Dict[int, List[TestCandidate]] = {i: [] for i in range(1, 6)}
        
        for candidate in candidates:
            # Determine phase berdasarkan test name & pattern
            assigned = False
            test_name_lower = candidate.test_name.lower()
            
            for phase_num, config in phases_config.items():
                if any(kw in test_name_lower for kw in config["keywords"]):
                    phase_assignments[phase_num].append(candidate)
                    assigned = True
                    break
            
            # Default to phase 5 jika tidak match
            if not assigned:
                phase_assignments[5].append(candidate)
        
        # Create TestPhase objects
        phases = []
        for phase_num in sorted(phase_assignments.keys()):
            if not phase_assignments[phase_num]:
                continue
            
            config = phases_config[phase_num]
            phase = TestPhase(
                phase_number=phase_num,
                phase_name=config["name"],
                description=config["description"],
                tests=phase_assignments[phase_num],
                prerequisites_met=True,  # TODO: Check actual prerequisites
                estimated_duration=self._estimate_phase_duration(
                    phase_assignments[phase_num]
                ),
            )
            phases.append(phase)
        
        return phases

    def _estimate_duration(self, candidates: List[TestCandidate]) -> str:
        """Estimate total duration untuk all tests."""
        # Rough estimates berdasarkan complexity
        complexity_minutes = {"low": 10, "medium": 30, "high": 60}
        
        total_minutes = sum(
            complexity_minutes.get(c.complexity, 30) for c in candidates
        )
        
        hours = total_minutes // 60
        minutes = total_minutes % 60
        
        if hours > 0:
            return f"{hours}h {minutes}m"
        return f"{minutes}m"

    def _estimate_phase_duration(self, candidates: List[TestCandidate]) -> str:
        """Estimate duration untuk satu phase."""
        return self._estimate_duration(candidates)

    async def validate_prerequisites(
        self, test_candidate: TestCandidate, target_id: str
    ) -> tuple[bool, List[str]]:
        """
        Validate apakah prerequisites untuk test sudah terpenuhi.
        
        Args:
            test_candidate: Test candidate
            target_id: Target identifier
            
        Returns:
            (prerequisites_met, missing_prerequisites)
        """
        missing = []
        
        for prereq in test_candidate.prerequisites:
            # Check di target DB apakah prerequisite sudah ada
            # TODO: Implement actual prerequisite checking
            pass
        
        return len(missing) == 0, missing

    async def estimate_impact(
        self, test_candidate: TestCandidate
    ) -> Dict[str, Any]:
        """
        Estimate impact & risk dari test.
        
        Returns:
            Dictionary dengan impact assessment
        """
        return {
            "impact_level": test_candidate.impact,
            "complexity": test_candidate.complexity,
            "confidence": test_candidate.confidence,
            "requires_approval": True,
            "risk_assessment": self._assess_risk(test_candidate),
            "recommended_timing": self._recommend_timing(test_candidate),
        }

    def _assess_risk(self, candidate: TestCandidate) -> str:
        """Assess risk level dari test."""
        if candidate.impact == "critical" and candidate.complexity == "high":
            return "High risk - requires careful execution"
        elif candidate.impact in ["high", "critical"]:
            return "Medium risk - monitor carefully"
        else:
            return "Low risk - safe to execute"

    def _recommend_timing(self, candidate: TestCandidate) -> str:
        """Recommend timing untuk test execution."""
        if candidate.impact in ["high", "critical"]:
            return "Execute during maintenance window"
        return "Can be executed anytime with approval"
