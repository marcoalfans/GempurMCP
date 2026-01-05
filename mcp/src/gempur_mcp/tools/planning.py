"""MCP tools untuk test planning."""

from typing import Any, Dict

from mcp.server import Server
from mcp.types import Tool, TextContent

from ..reasoning import TestPlanGenerator, TestCandidate
from ..config import settings
from .db_utils import get_standalone_db_engines, verify_target_exists


async def register_planning_tools(
    server: Server, plan_generator: TestPlanGenerator
) -> None:
    """Register planning tools ke MCP server."""
    
    # Internal tool implementations
    async def _generate_test_plan(arguments: Dict[str, Any]) -> list[TextContent]:
        """
        Generate test plan untuk target.
        
        Args:
            target_id: Target identifier
            max_tests: Maximum tests dalam plan (default: 10)
            candidates_json: JSON string berisi test candidates
        
        Returns:
            Structured test plan
        """
        target_id = arguments.get("target_id")
        max_tests = arguments.get("max_tests", settings.max_recommendations)
        
        if not target_id:
            return [TextContent(type="text", text="Error: target_id required")]
        
        try:
            # Use standalone mode if plan_generator not initialized
            if not plan_generator:
                knowledge_db, target_db = get_standalone_db_engines()
                
                # Verify target exists
                if not verify_target_exists(target_id, target_db):
                    return [TextContent(type="text", text=f"Error: Target '{target_id}' not found. Import data first.")]
                
                from ..reasoning import AttackSurfaceAnalyzer
                temp_analyzer = AttackSurfaceAnalyzer(
                    knowledge_db=knowledge_db,
                    target_db=target_db,
                    vector_store=None
                )
                temp_generator = TestPlanGenerator(analyzer=temp_analyzer)
                
                # Generate plan
                plan = await temp_generator.generate_test_plan(
                    target_id=target_id,
                    candidates=candidates,
                    max_tests=max_tests,
                )
            else:
                # Generate plan with existing generator
                plan = await plan_generator.generate_test_plan(
                    target_id=target_id,
                    candidates=candidates,
                    max_tests=max_tests,
                )
            
            result = f"""# Test Plan - {plan.plan_id}

## Overview
- **Target:** {plan.target_id}
- **Total Tests:** {plan.total_tests}
- **Estimated Duration:** {plan.estimated_duration}
- **Created:** {plan.created_at.isoformat()}

## Test Phases

"""
            for phase in plan.test_phases:
                result += f"""### Phase {phase.phase_number}: {phase.phase_name}
{phase.description}

**Duration:** {phase.estimated_duration}  
**Prerequisites Met:** {'✓ Yes' if phase.prerequisites_met else '✗ No'}  
**Tests in Phase:** {len(phase.tests)}

"""
                for i, test in enumerate(phase.tests, 1):
                    result += f"""  {i}. **{test.test_name}** (Priority: {test.priority}/10)
     - Target: {test.applicable_to}
     - Impact: {test.impact} | Complexity: {test.complexity}
     
"""
            
            result += f"""
## Metadata
- Total candidates evaluated: {plan.metadata.get('total_candidates', 0)}
- Selection criteria: {plan.metadata.get('filtering_criteria', 'N/A')}

---
**Note:** All tests require human approval before execution.
"""
            return [TextContent(type="text", text=result)]
        except Exception as e:
            return [TextContent(type="text", text=f"Error generating test plan: {str(e)}")]

    async def _validate_prerequisites(arguments: Dict[str, Any]) -> list[TextContent]:
        """
        Validate prerequisites untuk test.
        
        Args:
            test_id: Test identifier
            target_id: Target identifier
        
        Returns:
            Prerequisite validation result
        """
        test_id = arguments.get("test_id")
        target_id = arguments.get("target_id")
        
        if not test_id or not target_id:
            return [TextContent(type="text", text="Error: test_id and target_id required")]
        
        try:
            # TODO: Create actual test candidate from storage
            candidate = TestCandidate(
                test_id=test_id,
                test_name="Test",
                pattern_id="",
                applicable_to="",
                rationale="",
                confidence=0.0,
                priority=0,
                prerequisites=[],
                complexity="medium",
                impact="medium",
            )
            
            met, missing = await plan_generator.validate_prerequisites(
                candidate, target_id
            )
            
            if met:
                result = f"""# Prerequisites Validation - {test_id}

✓ **All prerequisites met**

Test can be executed immediately upon approval.
"""
            else:
                result = f"""# Prerequisites Validation - {test_id}

✗ **Missing prerequisites:**

"""
                for prereq in missing:
                    result += f"- {prereq}\n"
                
                result += "\nPlease complete missing prerequisites before executing this test."
            
            return [TextContent(type="text", text=result)]
        except Exception as e:
            return [TextContent(type="text", text=f"Error validating prerequisites: {str(e)}")]

    async def _estimate_impact(arguments: Dict[str, Any]) -> list[TextContent]:
        """
        Estimate impact dari test execution.
        
        Args:
            test_id: Test identifier
            impact_level: Impact level (low/medium/high/critical)
            complexity: Complexity level (low/medium/high)
        
        Returns:
            Impact assessment
        """
        test_id = arguments.get("test_id")
        impact_level = arguments.get("impact_level", "medium")
        complexity = arguments.get("complexity", "medium")
        
        if not test_id:
            return [TextContent(type="text", text="Error: test_id required")]
        
        try:
            # Create candidate for assessment
            candidate = TestCandidate(
                test_id=test_id,
                test_name="Test",
                pattern_id="",
                applicable_to="",
                rationale="",
                confidence=0.85,
                priority=7,
                prerequisites=[],
                complexity=complexity,
                impact=impact_level,
            )
            
            assessment = await plan_generator.estimate_impact(candidate)
            
            result = f"""# Impact Assessment - {test_id}

## Risk Profile
- **Impact Level:** {assessment['impact_level']}
- **Complexity:** {assessment['complexity']}
- **Confidence:** {assessment['confidence']:.0%}

## Risk Assessment
{assessment['risk_assessment']}

## Execution Recommendation
{assessment['recommended_timing']}

## Approval Required
{'✓ Yes' if assessment['requires_approval'] else '✗ No'}

---
**Important:** Always review test details before execution.
"""
            return [TextContent(type="text", text=result)]
        except Exception as e:
            return [TextContent(type="text", text=f"Error estimating impact: {str(e)}")]
    
    # Return the tool handlers for external dispatcher
    return {
        "generate_test_plan": _generate_test_plan,
        "validate_prerequisites": _validate_prerequisites,
        "estimate_impact": _estimate_impact,
    }


def get_planning_tool_definitions() -> list[Tool]:
    """Get tool definitions untuk planning tools."""
    return [
        Tool(
            name="generate_test_plan",
            description="Generate structured & prioritized test plan untuk target",
            inputSchema={
                "type": "object",
                "properties": {
                    "target_id": {
                        "type": "string",
                        "description": "Target identifier",
                    },
                    "max_tests": {
                        "type": "integer",
                        "description": "Maximum tests dalam plan",
                        "default": 10,
                    },
                },
                "required": ["target_id"],
            },
        ),
        Tool(
            name="validate_prerequisites",
            description="Validate apakah prerequisites untuk test sudah terpenuhi",
            inputSchema={
                "type": "object",
                "properties": {
                    "test_id": {
                        "type": "string",
                        "description": "Test identifier",
                    },
                    "target_id": {
                        "type": "string",
                        "description": "Target identifier",
                    },
                },
                "required": ["test_id", "target_id"],
            },
        ),
        Tool(
            name="estimate_impact",
            description="Estimate impact & risk dari test execution",
            inputSchema={
                "type": "object",
                "properties": {
                    "test_id": {
                        "type": "string",
                        "description": "Test identifier",
                    },
                    "impact_level": {
                        "type": "string",
                        "enum": ["low", "medium", "high", "critical"],
                        "description": "Impact level",
                    },
                    "complexity": {
                        "type": "string",
                        "enum": ["low", "medium", "high"],
                        "description": "Test complexity",
                    },
                },
                "required": ["test_id"],
            },
        ),
    ]
