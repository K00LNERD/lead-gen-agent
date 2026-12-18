# B2B Radius Lead Generation & ERP Sales Intelligence Agent

An AI-powered B2B prospecting, radius-based industrial cluster scanner, and sales CRM dashboard built to discover, verify, and enrich mid-market companies (₹10 Cr – ₹200 Cr annual revenue) for **HostBooks ERP** sales outreach across India and GCC markets.

---

## Key Capabilities

### 1. AI Radius Lead Scanner (`radius_agent.py`)
Give the agent any anchor company or plant name and a target radius (e.g., `5 km` or `10 km`), and it maps surrounding industrial prospects end-to-end:
- **Location Resolution (`resolve_location`)**: Runs multi-query Tavily web searches (with automatic DuckDuckGo fallback) across factory addresses, registered offices, and Indian business directories (`zaubacorp.com`, `indiamart.com`, `justdial.com`), then uses Gemini to pinpoint the exact city, state, and industrial zone (e.g., `IMT Manesar`, `Noida Sector 63`, `Raipur`).
- **Industrial Cluster Discovery (`find_neighbors`)**: Scans chambers of commerce, trade fair directories (`indiatradefair.com`, `phdcci.in`), and industrial listings around the resolved zone to extract up to 12 physical manufacturing, F&B, logistics, chemical, packaging, or engineering companies within the specified radius.
- **Parallel Decision-Maker Enrichment (`enrich_single_company`)**: Uses `ThreadPoolExecutor` to concurrently research each prospect and extract:
  - **Owner / Managing Director**
  - **CFO / Finance Head**
  - **IT Head / CIO**
  - **Procurement Head**
  - **Office / Factory Boardline**, **Website**, **Estimated Revenue**, and **Current ERP/Accounting Stack** (e.g., Tally, SAP, Busy, Oracle).
- **Mid-Market Revenue Qualification (`is_revenue_in_range`)**: Filters prospects to the **₹10 Crores – ₹200 Crores** band, handling comma-separated values, text indicators (e.g., *"below ₹10 Cr"*, *"above ₹200 Cr"*), USD/million equivalents, and overlapping revenue ranges.
- **Live Progress Streaming**: Writes step-by-step execution logs to `radius_scan_progress.log` for real-time UI polling.

### 2. Interactive Sales CRM Dashboard (`lead_generation_dashboard.html` + `server.py`)
Served locally on port `3005` via `server.py` (`ThreadingTCPServer` with hot-reload of `radius_agent.py` per scan):
- **Targeted Leads Pipeline**: Search and filter verified mid-market leads by industry, region (`India` / `GCC`), priority, and conversion status, alongside live portfolio metrics.
- **Lead Intelligence Drawer**: View each prospect's operational pain points, ERP gaps, HostBooks ERP product fit, a pre-generated personalized CFO outreach pitch (with one-click copy), and persistent call notes / Minutes of Meeting (MOM).
- **Live Radius Scanner Tab**: Trigger area scans from the browser, watch live agent logs stream in the console panel, inspect prospect cards with distance and revenue badges, and import leads into the CRM with one click.
- **HostBooks ERP Solution Catalog**: Built-in reference covering Automated Tax & GST/TDS Compliance, HORECA Multi-Location & POS, Manufacturing (MRP), and Warehouse & WMS Consolidation.

### 3. Lead Harvesting, Verification & Data Sync Scripts
- **`harvest_ncr_companies.py`**: Harvests real Delhi NCR industrial and exhibitor companies from ITPO, PHDCCI, Delhi Chamber of Commerce, Faridabad Industries Association (FIA), Noida Entrepreneurs Association (NEA), and Gurgaon/Manesar associations into `ncr_companies_registry.json`.
- **`real_leads_scraper.py`**: Multi-threaded enrichment pipeline writing verified leads across `leads_data.json`, `leads_data.csv`, and `lead_generation_dashboard.html`.
- **`generate_leads.py`**: Business existence verification using Google Places API (`places.googleapis.com`) with Tavily + Gemini verification guardrails.
- **`filter_leads.py`**: Normalizes INR Crores and GCC currency revenues, removes placeholder URLs, and keeps JSON, CSV, and embedded HTML dashboard data in sync.

### 4. Customized Research Backend (`backend/` & `ui/`)
Extends the underlying multi-agent research pipeline with HostBooks-specific domain context (`backend/hostbooks_profile.md`), customized prompts (`backend/prompts.py`), and Gemini node configurations (`backend/nodes/briefing.py`, `backend/nodes/editor.py`, `backend/nodes/researchers/base.py`).

---

## Project Structure

```text
company-research-agent/
├── server.py                        # HTTP server (port 3005) & API endpoints
├── radius_agent.py                  # 3-step AI radius scanner & revenue filter
├── lead_generation_dashboard.html   # B2B CRM & Radius Scanner frontend UI
├── leads_data.json / .csv           # Curated mid-market leads database
├── harvest_ncr_companies.py         # NCR chamber & trade directory harvester
├── real_leads_scraper.py            # Parallel lead scraper & verifier
├── generate_leads.py                # Google Places + Tavily/Gemini verifier
├── filter_leads.py                  # Revenue & data quality normalization script
├── backend/
│   ├── hostbooks_profile.md         # HostBooks ERP capabilities & target profile
│   ├── prompts.py                   # Customized B2B research prompts
│   └── nodes/                       # Briefing, editor, and researcher nodes
└── ui/                              # React frontend components
```

---

## Quick Start

### 1. Configure Environment Variables
Copy `.env.example` to `.env` and add your keys:
```env
TAVILY_API_KEY=your_tavily_api_key
GEMINI_API_KEY=your_gemini_api_key
```

### 2. Start the Dashboard & API Server
```bash
.venv/bin/python server.py
```
Then open **[http://localhost:3005](http://localhost:3005)** in your browser.

### 3. Run a Standalone Radius Scan (CLI)
```bash
.venv/bin/python radius_agent.py --test
```

---

## API Endpoints (`server.py`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the B2B Lead Generation & Radius Scanner Dashboard |
| `GET` | `/api/scan-status` | Returns live logs from `radius_scan_progress.log` |
| `POST` | `/api/scan-radius` | Runs a radius scan for `{"company": "<name>", "radius": 5}` |
| `POST` | `/api/import-lead` | Imports a scanned prospect into `leads_data.json` & syncs the dashboard |
| `POST` | `/api/save-mom` | Saves call notes / MOM for a lead ID across JSON and HTML |
