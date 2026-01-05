# Architecture – Gempur-MCP

## 1. Overview

Gempur-MCP menggunakan arsitektur **MCP-first, multi-tool, dan stateful**.
Semua komponen dipisahkan secara jelas antara:
- **Reasoning & orchestration**
- **Execution (tools)**
- **Knowledge & state (database eksternal)**

Tujuannya adalah memastikan sistem:
- mudah diperluas,
- aman (non-autonomous),
- dan tetap berada di bawah kontrol manusia.

---

## 2. High-Level Architecture

```
Human Pentester
      |
      v
LLM (MCP Orchestrator)
      |
      v
+------------------------+
|      Gempur-MCP        |
| Knowledge & Reasoning  |
+------------------------+
      |
      +--------------------+--------------------+
      |                    |                    |
      v                    v                    v
 Burp MCP             Nmap MCP           Subfinder
(Web Executor)      (Network Recon)     (Asset Discovery)
      |
      v
+--------------------------------------------------+
|        External Databases (Pluggable)             |
|  Global Knowledge DB  |  Target Recon DB          |
+--------------------------------------------------+
```

---

## 3. Component Responsibilities

### 3.1 LLM (MCP Orchestrator)
- Menjadi mediator antar MCP server
- Menggabungkan konteks dari:
  - Gempur-MCP
  - Database
  - Input manusia
- Menghasilkan *plan*, *prioritas*, dan *penjelasan*

LLM **tidak mengeksekusi aksi teknis langsung**.

---

### 3.2 Gempur-MCP Core
- Reasoning engine
- Attack-surface analyzer
- Test-plan generator
- Prioritization logic
- Explanation layer (why / why not)

Gempur-MCP **read-only terhadap target**.

---

### 3.3 Tool MCP

#### Burp Suite MCP
- HTTP history & sitemap
- Manual request replay
- Evidence collection
- Retesting

#### Nmap MCP
- Host discovery
- Port & service fingerprinting
- Incremental network recon

#### Subfinder 
- Passive subdomain enumeration
- Asset expansion
- Change detection

Semua tool:
- dikontrol via MCP
- dijalankan hanya dengan persetujuan manusia

---

## 4. Database Architecture

### 4.1 Global Knowledge Database
Berisi pengetahuan pentest universal:
- Attack surface taxonomy
- Test-case templates
- Preconditions & applicability rules
- CVE knowledge (kontekstual)
- Payload metadata
- False-positive patterns

Database ini **tidak menyimpan data target**.

---

### 4.2 Target Recon Database
Berisi fakta per engagement:
- Subdomain & host
- Port & service
- Endpoint & parameter
- Teknologi & fingerprint
- Provenance & timestamp
- Delta antar sesi
- Hasil test

Digunakan untuk:
- menghindari scan berulang
- mengurangi asumsi
- meningkatkan presisi test

Didalam Database ini, dipisahkan untuk tiap target yg berbeda-beda

---

## 5. Data Flow (Simplified)

1. Manusia memasukkan target & scope
2. Recon MCP dijalankan (Subfinder / Nmap)
3. Data recon disimpan ke Target Recon DB
4. Gempur-MCP menganalisis data + knowledge
5. LLM menghasilkan test plan & prioritas
6. Manusia menyetujui
7. Eksekusi via Burp MCP
8. Hasil disimpan kembali sebagai state

---

## 6. Security & Control

- Human-In-The-Loop mandatory
- Tidak ada autonomous exploitation
- Tool access dibatasi (allowlist)
- Database dapat dihapus per engagement

---

## 7. Extensibility

Gempur-MCP dapat diperluas dengan:
- MCP tool baru (mis. nuclei-mcp, amass-mcp)
- Knowledge database baru
- Model LLM yang berbeda

Tanpa mengubah arsitektur inti.
