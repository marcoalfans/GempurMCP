"""Configuration management untuk Gempur-MCP."""

from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings untuk Gempur-MCP server."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Database paths
    knowledge_db_path: Path = Field(
        default=Path("../knowledge-db/knowledge.db"),
        description="Path ke global knowledge database",
    )
    target_db_path: Path = Field(
        default=Path("../target-db/targets.db"),
        description="Path ke target recon database",
    )
    
    # Database credentials (for future PostgreSQL/MySQL support)
    # Currently unused with SQLite, but reserved for migration
    gempur_db_user: str = Field(
        default="gempur_user",
        description="Database username for Gempur-MCP databases",
    )
    gempur_db_password: str = Field(
        default="change_me_in_production",
        description="Database password (CHANGE THIS in production!)",
    )
    gempur_db_host: str = Field(
        default="localhost",
        description="Database host (for future PostgreSQL/MySQL)",
    )
    gempur_db_port: int = Field(
        default=5432,
        description="Database port (5432 for PostgreSQL, 3306 for MySQL)",
    )

    # Logging
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(default="json", description="Log format (json/text)")

    # MCP Server
    mcp_server_name: str = Field(default="gempur-mcp", description="MCP server name")
    mcp_server_version: str = Field(default="0.1.0", description="MCP server version")

    # Security & Control
    require_approval: bool = Field(
        default=True,
        description="Require human approval for critical actions",
    )
    max_recommendations: int = Field(
        default=10,
        description="Maximum recommendations per query",
    )

    # External MCP Servers (optional)
    burp_mcp_url: Optional[str] = Field(
        default=None,
        description="Burp Suite MCP server URL",
    )
    nmap_mcp_url: Optional[str] = Field(
        default=None,
        description="Nmap MCP server URL",
    )
    subfinder_mcp_url: Optional[str] = Field(
        default=None,
        description="Subfinder MCP server URL",
    )

    def get_knowledge_db_uri(self) -> str:
        """Get SQLAlchemy URI untuk knowledge database."""
        return f"sqlite+aiosqlite:///{self.knowledge_db_path.absolute()}"

    def get_target_db_uri(self) -> str:
        """Get SQLAlchemy URI untuk target database."""
        return f"sqlite+aiosqlite:///{self.target_db_path.absolute()}"


# Global settings instance
settings = Settings()
