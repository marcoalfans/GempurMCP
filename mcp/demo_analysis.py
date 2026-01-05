"""Demo Gempur-MCP analysis dengan RAG recommendations."""

import sys
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from gempur_mcp.db_init import get_or_create_databases
from gempur_mcp.config import settings
from gempur_mcp.knowledge.vector_store import VectorStore
from gempur_mcp.reasoning.analyzer import AttackSurfaceAnalyzer
from gempur_mcp.reasoning.planner import TestPlanGenerator


async def demo_analysis():
    """Demo complete analysis flow."""
    
    print("=" * 70)
    print("  🎯 Gempur-MCP: Knowledge-Driven Security Testing")
    print("=" * 70)
    
    # 1. Initialize
    print("\n📦 Initializing databases...")
    knowledge_db, target_db = get_or_create_databases(
        knowledge_db_path=settings.knowledge_db_path,
        target_db_path=settings.target_db_path,
    )
    
    print("🧠 Loading vector store for semantic search...")
    vector_index_path = settings.knowledge_db_path.parent / "knowledge_vectors.index"
    vector_store = VectorStore(index_path=vector_index_path)
    
    stats = vector_store.get_stats()
    print(f"   ✓ {stats['total_vectors']} embeddings loaded ({stats['model']})")
    
    # 2. Initialize analyzer
    analyzer = AttackSurfaceAnalyzer(
        knowledge_db=knowledge_db,
        target_db=target_db,
        vector_store=vector_store,
    )
    
    planner = TestPlanGenerator(analyzer=analyzer)
    
    # 3. Analyze target
    target_id = "rdms.ptsmi.co.id"
    print(f"\n🔍 Analyzing target: {target_id}")
    print("-" * 70)
    
    attack_surface = await analyzer.analyze_target(target_id)
    
    print(f"\n📊 Attack Surface Summary:")
    print(f"   • Endpoints: {len(attack_surface.endpoints)}")
    print(f"   • Hosts: {len(attack_surface.hosts)}")
    print(f"   • Technologies: {len(attack_surface.technologies)}")
    print(f"   • Auth Mechanisms: {len(attack_surface.auth_mechanisms)}")
    
    if attack_surface.technologies:
        print(f"\n🛠️  Technologies Detected:")
        for tech in attack_surface.technologies:
            print(f"   • {tech}")
    
    # 4. Get test recommendations (RAG-based)
    print(f"\n🎯 Identifying Test Candidates (RAG-based semantic search)...")
    print("-" * 70)
    
    candidates = await analyzer.identify_test_candidates(attack_surface)
    
    print(f"\n✅ Found {len(candidates)} test candidates:\n")
    
    for i, cand in enumerate(candidates, 1):
        print(f"{i}. {cand.test_name}")
        print(f"   Priority: {cand.priority}/10 | Confidence: {cand.confidence:.0%} | Impact: {cand.impact}")
        print(f"   Target: {cand.applicable_to}")
        print(f"   Rationale: {cand.rationale}")
        print()
    
    # 5. Generate test plan
    if candidates:
        print("\n📋 Generating Test Plan...")
        print("-" * 70)
        
        test_plan = await planner.generate_test_plan(
            target_id=target_id,
            candidates=candidates[:3]  # Top 3
        )
        
        print(f"\n{test_plan.title}")
        print(f"Target: {test_plan.target_id}")
        print(f"Priority: {test_plan.priority}")
        print(f"Estimated Duration: {test_plan.estimated_duration}")
        print(f"\nTests Planned: {len(test_plan.test_sequence)}")
        
        for i, test in enumerate(test_plan.test_sequence, 1):
            print(f"\n  {i}. {test['test_name']}")
            print(f"     Order: {test['execution_order']} | Duration: {test.get('estimated_duration', 'N/A')}")
    
    print("\n" + "=" * 70)
    print("  ✅ Analysis Complete!")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(demo_analysis())
