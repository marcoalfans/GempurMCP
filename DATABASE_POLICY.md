# Database Inclusion Policy

## ✅ INCLUDED in Repository

### `knowledge-db/knowledge.db`
- **What:** Attack patterns, test cases, CVE data, security heuristics
- **Why:** This is PUBLIC security knowledge (OWASP, CWE, MITRE)
- **Size:** Small (~100KB for web-basic pack)
- **Source:** Generated from `knowledge-db/packs/*/` JSON files
- **Must be included:** Yes - core to project functionality

**This database contains:**
- Attack patterns (XSS, SQLi, CSRF, etc.)
- Test cases and methodologies
- CVE references
- Security best practices

## ❌ EXCLUDED from Repository

### `target-db/*.db`
- **What:** Actual vulnerability scan results from tested targets
- **Why:** Contains SENSITIVE information about real systems
- **Security:** Never commit - violates responsible disclosure
- **Generated:** Automatically when importing Burp Suite scanner results

**This database contains:**
- Target hostnames, IPs, ports
- Discovered vulnerabilities
- HTTP requests/responses
- Session tokens, cookies
- Scanner metadata from actual pentests

### `knowledge-db/*.index` 
- **What:** FAISS vector search indices
- **Why:** Large binary files, automatically regenerated
- **Size:** Can be 1-10MB+
- **Generated:** Created from knowledge.db on first use

## 🔄 Regeneration

If `knowledge.db` is missing or corrupted, regenerate with:

```bash
python regenerate_knowledge.py
```

This will:
1. Create fresh `knowledge-db/knowledge.db` 
2. Import all patterns from `knowledge-db/packs/web-basic/`
3. Generate FAISS vectors
4. Save vector index

## 📊 Summary

| File | Included? | Why |
|------|-----------|-----|
| `knowledge-db/knowledge.db` | ✅ Yes | Public security knowledge |
| `knowledge-db/*.index` | ❌ No | Binary, regenerated automatically |
| `target-db/*.db` | ❌ No | Sensitive scan results |
| `knowledge-db/packs/**/*.json` | ✅ Yes | Source knowledge data |

---

**Golden Rule:** If it contains YOUR scan results → EXCLUDE  
**Golden Rule:** If it contains PUBLIC knowledge → INCLUDE
