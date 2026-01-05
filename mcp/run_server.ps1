# Run Gempur-MCP server dengan UTF-8 encoding fix

$env:PYTHONIOENCODING = "utf-8"
$ErrorActionPreference = "Stop"

Write-Host "Starting Gempur-MCP server with UTF-8 encoding..." -ForegroundColor Green

D:\Project\GempurMCP\.venv\Scripts\python.exe -m gempur_mcp.server
