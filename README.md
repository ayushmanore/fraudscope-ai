# 🛡️ AML Shield India

**An enterprise-grade AI-powered Anti-Money Laundering (AML) platform tailored for the Indian banking and financial ecosystem.**

---

## 🧠 What It Does

AML Shield India detects, analyzes, and visualizes complex financial crimes specific to India:
- **Hawala networks** — underground informal money transfer
- **Benami accounts** — proxy ownership fraud
- **Smurfing** — structuring transactions below ₹50,000 reporting thresholds
- **GST over-invoicing** — shell company fund diversion
- **Circular revenue inflation** — A → B → C → A fund cycling

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 🕸️ **D3.js Network Graph** | Force-directed visualization of 8,000+ financial flows between accounts |
| 🤖 **Multi-Model AI Ensemble** | Isolation Forest + Random Forest with weighted fusion `(RF×0.55) + (IF×0.45)` |
| 🔍 **SHAP Explainability** | Per-alert breakdown: amount anomaly, payment mode, off-hours, round-number heuristics |
| 📈 **PageRank Scoring** | Identifies high-centrality money laundering hubs in the transaction graph |
| 🔗 **Community Detection** | Union-Find algorithm clusters suspicious transaction rings |
| ⚠️ **Compliance Alert Queue** | Full audit trail — mark fraud / clear / review with timestamped notes |
| 📊 **Risk Donut Charts** | Visual split of Low / Medium / High risk accounts |
| 🔁 **Transaction Simulator** | Simulate a new transfer live and see how it affects the network graph |

---

## 🛠️ Tech Stack

- **Backend:** Django 4.2.7 (Python 3)
- **Database:** SQLite3 via Django ORM
- **Frontend:** HTML5, CSS3, Vanilla JavaScript
- **Visualization:** D3.js (force graphs, donut charts, score gauges)
- **ML/AI:** Custom Python implementations (PageRank, Union-Find, Isolation Forest, Random Forest simulation, SHAP)

---

## 🇮🇳 Compliance Alignment

- PMLA (Prevention of Money Laundering Act)
- RBI AML / KYC Guidelines
- India-specific fraud pattern detection

---

## 🚀 Getting Started

### 1. Clone the repo
```bash
git clone https://github.com/YOUR_USERNAME/aml-shield-india.git
cd aml-shield-india
```

### 2. Create a virtual environment
```bash
python -m venv venv
venv\Scripts\activate   # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment
```bash
copy .env.example .env
# Edit .env and set your SECRET_KEY
```

### 5. Run migrations & import data
```bash
python manage.py migrate
python manage.py import_aml_data --flush
```

### 6. Start the dev server
```bash
python manage.py runserver
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000)

---

## 📂 Project Structure

```
aml-shield-india/
├── backend/
│   ├── generate_india_data.py     # Synthetic fraud data engine
│   └── dataset_master.json        # Generated transaction graph
├── dashboard/
│   ├── models.py                  # Account + Transaction models
│   ├── views.py                   # REST API endpoints
│   ├── urls.py                    # URL routing
│   ├── management/commands/       # import_aml_data CLI
│   ├── templates/dashboard/       # HTML templates
│   └── static/dashboard/
│       ├── css/fraudscope.css     # Dashboard styling
│       └── js/
│           ├── fraudscope-ui.js   # Client-side AI simulator + SHAP
│           └── fraudscope-charts.js # D3.js chart rendering
├── amlshield/
│   └── settings.py                # Django configuration
├── .env.example                   # Environment variable template
├── requirements.txt
└── manage.py
```

---

## 📄 License

MIT License — free to use, modify, and distribute.

---

> Built as a demonstration of AI-powered compliance tooling for the Indian financial sector.
