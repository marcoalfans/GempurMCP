# Target Database Directory

This directory stores **target-specific** reconnaissance and testing data.

## Contents

- `targets.db` - SQLite database containing target information (auto-generated)
- Target hosts, endpoints, and discovered vulnerabilities
- Test execution results and evidence
- Session state for stateful testing

## Database Schema

### Tables:
- **targets** - Target definitions and scanner metadata
- **hosts** - Discovered hosts and services  
- **endpoints** - Web endpoints and parameters
- **test_results** - Test execution results
- **recon_sessions** - Reconnaissance session history

## Auto-Generation

The database is automatically created when you:
1. Import Burp Suite scanner results
2. Run any target analysis tool
3. Start the MCP server

## Important

⚠️ **Do not commit `*.db` files to version control** - they contain sensitive target data.

The `.gitignore` file is configured to exclude database files.
