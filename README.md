# 🎯 BountyRadar

> **Automated Bug Bounty Scraper, Aggregator & Target Intelligence Platform**

BountyRadar continuously monitors, scrapes, and aggregates public bug bounty programs and vulnerability disclosure programs (VDPs) across the entire internet — including **HackerOne**, **Bugcrowd**, **Intigriti**, **YesWeHack**, and **thousands of self-hosted / independent bug bounty programs** via **RFC 9116 security.txt** and **Google Dorking**.

---

## ✨ Features

- **Universal Multi-Source Engine**:
  - **Major Platforms**: Scrapes full datasets & APIs from **HackerOne**, **Bugcrowd**, **Intigriti**, and **YesWeHack**.
  - **Independent & Self-Hosted Programs**: Ingests over **1,360+ verified independent company bug bounties** and VDPs (from `disclose.io` and self-hosted tech giants like Google VRP, Microsoft Bounty, Apple Security, Meta Whitehat, and Netflix).
  - **Industry Domain Classification**: Automatically tags every program by sector:
    - 🌾 **Agriculture & Food** (e.g. John Deere, Farmbot, USDA, PepsiCo, Coca-Cola, Starbucks)
    - 💳 **Finance & Banking** (e.g. PayPal, Stripe, American Express, ABN AMRO, Barclays, Affirm)
    - 🪙 **Crypto & Web3** (e.g. Binance, Coinbase, Kraken, Blockchain.com, Ledger)
    - 🏥 **Healthcare & Pharma** (e.g. Ada Health, HHS, Pfizer, Medical Apps)
    - 🏛️ **Government & Defense** (e.g. US DoD, Ministries, State & Federal Agencies)
    - 🛒 **E-Commerce & Retail** (e.g. Shopify, Walmart, Target, eBay, Etsy)
    - 🚗 **Automotive & Logistics** (e.g. Tesla, BMW, Audi, Aegean Airlines)
    - 💻 **Technology & SaaS** (e.g. Cloudflare, GitHub, Microsoft, Google, AWS)
    - 📡 **Telecommunications**, 🎮 **Media & Gaming**, 🎓 **Education**, ⚡ **Energy & Utilities**
  - **Google Dork & RFC 9116 Scanner Hub**:
    - Built-in curated library of specialized Google Dorks to find independent bug bounty policies on corporate sites.
    - Real-time RFC 9116 `security.txt` domain scanner: enter any corporate domain (e.g. `shopify.com`, `stripe.com`) to instantly parse their security disclosure policy and ingest it into your database.
  - Automatic classification of in-scope targets into: **Wildcards (`*.domain.com`)**, **Domains**, **URLs / Web Apps**, **CIDR / IP blocks**, **Android Apps**, **iOS Apps**, and **Source Code repositories**.
- **Modern Security Dashboard**:
  - Cyberpunk-inspired dark mode UI with real-time statistics.
  - Live full-text search across program names, handles, and in-scope assets.
  - Filtering by platform, reward type (Cash Bounties vs VDP/Swag), and asset types.
  - Toggle between **Interactive Cards** and **Data Table** views.
- **Scope Inspector**:
  - Deep-dive modal for every bug bounty program.
  - Detailed in-scope vs out-of-scope targets, bounty eligibility tags, and policy instructions.
  - One-click **"Copy All In-Scope Targets"** to clipboard.
- **Recon Tooling Export**:
  - Export targets as line-by-line `.txt` or `.json`.
  - Directly pipe exported scopes into reconnaissance tools like `subfinder`, `amass`, `nuclei`, or `httpx`.
- **Full RESTful API & Swagger Docs**:
  - Built with FastAPI with interactive Swagger UI at `/docs`.

---

## 🚀 Quick Start

### 1. Run with the launcher script:
```bash
./run.sh
```

### 2. Or run manually with Python:
```bash
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start server
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload
```

Open your browser at **[http://localhost:8080](http://localhost:8080)**.

---

## 📡 REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Serves the web dashboard |
| `GET` | `/api/stats` | Overall statistics, platform breakdown, and scraper state |
| `GET` | `/api/programs` | Filter and paginate programs (`?q=`, `?platform=`, `?bounties_only=`, `?target_type=`, `?sort=`) |
| `GET` | `/api/programs/{id}` | Detailed program view with complete scope list |
| `GET` | `/api/targets` | Search targets across all programs (`?q=example.com`) |
| `POST` | `/api/scrape/trigger` | Trigger background scraping sync (`?platform=...`) |
| `GET` | `/api/scrape/status` | Current progress and status of active scraper |
| `GET` | `/api/export` | Download in-scope targets (`?format=txt&target_type=wildcard`) |
| `GET` | `/api/dork/presets` | Get curated Google Dork queries for independent bug bounties |
| `POST` | `/api/dork/probe` | Probe RFC 9116 `security.txt` on any domain and ingest policy |
| `GET` | `/api/logs` | Scraper history logs |
| `GET` | `/docs` | Interactive Swagger API documentation |

---

## 🛠️ Recon Integration Example

Export all wildcard scope targets directly from BountyRadar and pipe them into your security recon pipeline:

```bash
# 1. Download all in-scope wildcards from BountyRadar
curl -s "http://localhost:8080/api/export?format=txt&target_type=wildcard" > wildcards.txt

# 2. Enumerate subdomains with subfinder
subfinder -dL wildcards.txt -all -silent -o subdomains.txt

# 3. Probe alive HTTP servers
cat subdomains.txt | httpx -silent -status-code -title -o alive_hosts.txt

# 4. Run template scans with Nuclei
nuclei -l alive_hosts.txt -t cves/ -severity critical,high
```

---

## 🏗️ Project Structure

```
.
├── app/
│   ├── config.py             # System paths, URLs, and configurations
│   ├── database.py           # SQLite schema, indexing, queries, WAL mode
│   ├── main.py               # FastAPI server and REST endpoints
│   ├── models.py             # Data schemas
│   └── scrapers/
│       ├── base.py           # BaseScraper interface & target classifier
│       ├── bounty_targets.py # Comprehensive HackerOne, Bugcrowd, Intigriti, YesWeHack parsers
│       ├── live_apis.py      # Direct API clients for live program feeds
│       └── manager.py        # Scraper orchestrator and status tracker
├── static/
│   ├── css/
│   │   └── styles.css        # Cyberpunk dashboard styles and animations
│   ├── js/
│   │   └── app.js            # UI logic, debouncing, modals, clipboard, polling
│   └── index.html            # Main web dashboard
├── data/                     # SQLite database storage (bounties.db)
├── requirements.txt          # Python dependencies
├── run.sh                    # Launcher script
└── README.md
```
