# Changelog

All notable changes to Gempur-MCP will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed - 2026-01-05 🔥 CRITICAL
- **Fixed database persistence bug** - Tools now automatically write to database without MCP server running
- **Implemented automatic fallback** - Database connections created automatically when server unavailable
- **Added data verification** - Import operations now verify data was actually written to database
- **Enhanced Claude Desktop compatibility** - All tools work seamlessly without server setup

### Added - 2026-01-05
- **Standalone database utilities** - New `tools/db_utils.py` module for automatic database management
- **Database verification tools** - Scripts to check and verify database contents
- **Comprehensive test suite** - End-to-end workflow testing from import to plan generation
- **Critical issue documentation** - Detailed analysis of database persistence problem and solution

### Added
- MCP server implementation with Model Context Protocol support
- Knowledge database with vector search (FAISS + sentence-transformers)
- Burp Suite scanner integration for contextual analysis
- Attack surface analyzer with RAG-based test selection
- Stateful target database for persistent reconnaissance
- Web-basic knowledge pack with 5 patterns and 5 test cases
- Smart test prioritization based on scanner findings
- Docker MCP integration support
- CLI tool for knowledge database management
- Comprehensive documentation and examples

### Features
- **Import Burp Data** - Import scanner results with metadata extraction
- **Analyze Attack Surface** - Identify technologies, patterns, endpoints
- **Identify Test Candidates** - RAG-based matching of vulnerabilities to tests
- **Generate Test Plan** - Prioritized, actionable test recommendations
- **Query Knowledge** - Semantic search across attack patterns and CVEs
- **Validate Prerequisites** - Check test requirements before execution
- **Estimate Impact** - Assess risk and impact of test execution

### Technical
- SQLite for knowledge and target databases
- FAISS vector store for semantic search
- SQLAlchemy ORM with proper schema design
- Sentence-transformers for text embeddings
- MCP protocol implementation
- Python 3.11+ support

### Security
- Human-in-the-loop control for all critical operations
- Separation of knowledge and target data
- No automatic exploitation or attack execution
- Authorization checking and validation
- Secure metadata handling

## [0.1.0] - 2026-01-05

### Initial Release
- Basic project structure
- Core MCP server functionality
- Knowledge database foundation
- Target database schema
- Initial documentation

---

## Future Roadmap

### Planned Features
- [ ] Additional knowledge packs (API testing, cloud security)
- [ ] Nmap MCP integration
- [ ] Subfinder MCP integration
- [ ] Enhanced CVE database
- [ ] False positive pattern learning
- [ ] Test effectiveness tracking
- [ ] Multi-target management
- [ ] Export to common formats (Markdown, PDF)
- [ ] Integration with popular pentesting frameworks

### Under Consideration
- [ ] PostgreSQL support for large deployments
- [ ] Real-time collaboration features
- [ ] Automated evidence collection
- [ ] Custom knowledge pack builder GUI
- [ ] Report generation templates

---

For detailed changes, see the [commit history](https://github.com/yourusername/GempurMCP/commits).
