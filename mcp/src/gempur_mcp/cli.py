"""CLI commands untuk Gempur-MCP."""

import asyncio
import json
import logging
from pathlib import Path

import click

from .config import settings
from .db_init import get_or_create_databases, populate_target_from_burp
from .knowledge.importer import KnowledgePackImporter
from .knowledge.vector_store import VectorStore

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("gempur-mcp.cli")


@click.group()
def cli():
    """Gempur-MCP CLI tools."""
    pass


@cli.command()
@click.option(
    "--burp-json",
    type=click.Path(exists=True, path_type=Path),
    help="Path to Burp Suite scanner results JSON file",
)
def init_db(burp_json: Path | None):
    """Initialize target and knowledge databases."""
    logger.info("Initializing Gempur-MCP databases...")
    
    # Create databases
    knowledge_db, target_db = get_or_create_databases(
        knowledge_db_path=settings.knowledge_db_path,
        target_db_path=settings.target_db_path,
    )
    
    logger.info("Databases created successfully")
    
    # Populate from Burp if provided
    if burp_json:
        logger.info(f"Loading Burp Suite results from {burp_json}")
        with open(burp_json, "r") as f:
            burp_data = json.load(f)
        
        populate_target_from_burp(target_db, burp_data)
        logger.info("Target database populated from Burp Suite results")
    
    logger.info("Database initialization complete")


@cli.command()
@click.argument("burp_json", type=click.Path(exists=True, path_type=Path))
def import_burp(burp_json: Path):
    """
    Import Burp Suite scanner results into target database.
    
    NOTE: This CLI command is for convenience. The primary method is via MCP tool:
          import_burp_data(scanner_results=...)
    
    This allows direct import from Burp Suite MCP → Gempur-MCP without manual files.
    """
    logger.info(f"Importing Burp Suite results from {burp_json}")
    
    # Get existing database
    _, target_db = get_or_create_databases(
        knowledge_db_path=settings.knowledge_db_path,
        target_db_path=settings.target_db_path,
    )
    
    # Load and populate
    with open(burp_json, "r") as f:
        burp_data = json.load(f)
    
    populate_target_from_burp(target_db, burp_data)
    logger.info("Import complete")
    logger.info("Tip: Use MCP tool 'import_burp_data' for real-time import from Burp Suite")


@cli.command()
def list_targets():
    """List all targets in database."""
    from sqlalchemy.orm import Session
    from .targets.models import Target
    
    _, target_db = get_or_create_databases(
        knowledge_db_path=settings.knowledge_db_path,
        target_db_path=settings.target_db_path,
    )
    
    with Session(target_db) as session:
        targets = session.query(Target).all()
        
        if not targets:
            click.echo("No targets found in database")
            return
        
        click.echo(f"\nFound {len(targets)} target(s):\n")
        for target in targets:
            click.echo(f"  • {target.target_id} - {target.name}")
            click.echo(f"    Status: {target.status}")
            click.echo(f"    Type: {target.engagement_type}")
            click.echo(f"    Hosts: {len(target.hosts)}")
            click.echo(f"    Endpoints: {len(target.endpoints)}")
            click.echo()


@cli.command()
@click.argument("pack_path", type=click.Path(exists=True, path_type=Path))
def import_knowledge(pack_path: Path):
    """
    Import knowledge pack into knowledge database.
    
    PACK_PATH: Path to knowledge pack directory containing pack.json
    """
    logger.info(f"Importing knowledge pack from {pack_path}")
    
    # Get databases
    knowledge_db, _ = get_or_create_databases(
        knowledge_db_path=settings.knowledge_db_path,
        target_db_path=settings.target_db_path,
    )
    
    # Initialize vector store
    vector_index_path = settings.knowledge_db_path.parent / "knowledge_vectors.index"
    vector_store = VectorStore(index_path=vector_index_path)
    
    # Import pack
    importer = KnowledgePackImporter(knowledge_db, vector_store)
    stats = importer.import_pack(pack_path)
    
    click.echo("\n✅ Knowledge pack imported successfully!")
    click.echo(f"   Patterns: {stats['patterns']}")
    click.echo(f"   Tests: {stats['tests']}")
    click.echo(f"   CVEs: {stats['cves']}")
    click.echo(f"   Heuristics: {stats['heuristics']}")
    click.echo(f"\n   Vector store: {vector_store.get_stats()['total_vectors']} embeddings")


if __name__ == "__main__":
    cli()
