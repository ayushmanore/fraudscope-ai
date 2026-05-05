# Comprehensive System Architecture & Project Documentation: AML Shield India

## 1. Executive Summary & Objective

**AML Shield India** is an enterprise-grade Anti-Money Laundering (AML) platform, custom-engineered to detect, analyze, and visualize complex financial crimes specific to the Indian banking and tax ecosystems (e.g., Hawala, Benami, GST over-invoicing, TDS evasion).

The system features two major components functioning in tandem:
1. **The Synthetic Data Engine:** A Python-based graph and transaction simulator capable of procedurally generating thousands of realistic accounts, legitimate financial flows, and hidden illicit rings. 
2. **The FraudScope Dashboard:** A responsive, Django-powered investigation interface that mimics production Machine Learning (ML) execution, allowing compliance officers to evaluate AI predictions, view Explainable AI (SHAP) breakdowns, and manage an alert queue.

Originally designed as a Flask prototype, it has been fully rebuilt into a robust **Django MVC Architecture** coupled with advanced client-side processing using **D3.js** for network mapping and visual analytics.

---

## 2. Technology Stack & Directory Structure

### Core Technologies
- **Backend Framework:** Django 4.2.7 (Python 3)
- **Database Engine:** SQLite3 (development mode), interacting via Django's integrated Object-Relational Mapping (ORM).
- **Core ML Processing:** Handled via custom mathematical implementations (PageRank, Union-Find) within Python.
- **Frontend Presentation:** HTML5, CSS3, and Vanilla JavaScript.
- **Visualization Library:** **D3.js (Data-Driven Documents)** handles the force-directed node networking, donut charts, and dynamic score gauges.

### Critical Project Structure
* `backend/` 
  * `generate_india_data.py`: The heart of the synthetic data generation and mathematical fraud simulation.
* `dashboard/` (Main Django Application)
  * `models.py`: Defines the `Account` and `Transaction` SQL schemas.
  * `views.py`: Controls API responses, data aggregation, and template rendering.
  * `urls.py`: Defines the routing (home, account details, alerting queues).
  * `management/commands/import_aml_data.py`: Custom CLI tool to ingest JSON payloads into the Django SQL database.
  * `templates/dashboard/`: HTML layouts including the unified Dashboard and Alert queues.
  * `static/dashboard/js/`: Hosts `fraudscope-features.js` (The client-side AI Simulator) and `fraudscope-charts.js` (D3.js graphics rendering).

---

## 3. Database Schema & Models

The platform tracks the ecosystem via `dashboard/models.py`, which is fundamentally normalized to form a directed financial graph:

### 3.1. `Account` Model (The Nodes)
Accounts serve as vertices within the transactional graph.
- **Identity Fields:** `account_id` (Primary Key), `name`, `bank`, `city`.
- **Classification Fields:** `account_type` (legitimate, shell, fraud), `profile` (salaried, businessman, hawala_operator).
- **Graph & Risk Metrics (Calculated):** 
  - `risk_score`: Float between 0.0 – 1.0 representing mathematical anomalousness.
  - `pagerank`: Measurement of the node's centrality to the flow of funds.
  - `community`: Integer ID representing cluster assignment (via Union-Find).
  - `balance`: Current INR balance.
  - `metadata`: JSON blob storing extra descriptors (GSTINs, occupational data).

### 3.2. `Transaction` Model (The Edges)
- **Relationships:** `source` (Foreign Key to Account), `target` (Foreign Key to Account).
- **Financial Metadata:** `amount` (INR), `mode` (UPI, NEFT, IMPS, RTGS, Cash), `category`, `timestamp`.
- **Compliance Status:**
  - `flagged` (Boolean): Defines if the rule-engine considered it anomalous during generation.
  - `status` (Enum): `pending`, `review` (Under review), `fraud` (Confirmed), `cleared` (False Positive).
  - `reviewer_note`: Text field for compliance officers to audit findings.
  - `updated_at`: Auto-timestamp for compliance SLA tracking.

---

## 4. The Data Generation Engine: `generate_india_data.py`

Given the strict confidentiality of financial data (RBI / PMLA regulations), real banking data cannot be used. Therefore, the system utilizes a powerful procedural generation engine. Random operations are seeded (`random.seed(2024)`) so outcomes are perfectly reproducible for live demonstrations. 

The engine creates a total ecosystem categorized into three independent datasets that are eventually merged into `dataset_master.json`:

### 4.1. Dataset 1: The Salaried Profile (Retail Banking)
- **Scale:** 20 employees, 5 legitimate employers (e.g., "Infosys Ltd"), 5 major merchants (e.g., "Swiggy", "Amazon"), and 3 hostile shell accounts.
- **Normal Patterns Mimicked:** Recurring payroll credits on the 1st of the month, routine UPI outflows for utilities, occasional NEFT fixed-deposit placements. 
- **Fraud Topologies Injected:**
  - **Round-Tripping Fraud:** Salary sent to a shell account (as a "Loan"), 90% returned shortly after, masking illicit money entry.
  - **Smurfing:** Repeated transactions cleverly kept below ₹49,900 to evade India’s ₹50k cash deposit reporting threshold.

### 4.2. Dataset 2: The Businessman Profile (Corporate Banking)
- **Scale:** 18 legitimate GST-registered accounts, Government tax pools, 6 Shell companies, and 4 Hawala Rings.
- **Normal Patterns Mimicked:** Heavy RTGS/NEFT traffic mimicking B2B supply chain payments (₹10L to ₹5Cr invoices), quarterly GST challenges, and Advance Tax deductions.
- **Fraud Topologies Injected:**
  - **Over-Invoicing:** Legitimate businesses paying bloated invoices to "consulting" shell entities, which then divert the funds to Hawala loops.
  - **Circular Revenue Inflation:** Businesses bouncing funds in an identical cycle (A → B → C → A) strictly to inflate their Annual Turnover for bank credit.

### 4.3. Dataset 3: The Hawala Network (Underground Banking)
- **Scale:** 8 "Clean Fronts" (e.g., grocery stores), 12 core Hawala Operators, and 6 Benami (proxy) accounts.
- **Normal Patterns Mimicked (Cover):** "Clean" fronts conduct minor UPI legitimate trades to obfuscate their real purpose.
- **Fraud Topologies Injected:**
  - **Aggregation / Placement:** Fronts pool cash from illicit sources and funnel (smurf) round amounts (e.g., exactly ₹5,00,000) into Operator hubs.
  - **Layering:** Chains of operator-to-operator transfers involving slight, deceptive deductions (`amount * 0.98`) to disrupt basic ledger-matching.
  - **Extraction:** Movement from the underground network into Benami (proxy names without real business) accounts to be permanently integrated back into society.

### 4.4. Graph Mathematics Applied
At the end of generation, algorithms traverse the synthetic logs:
1. **Simulated PageRank (`simulate_pagerank`):** Standard Google PageRank runs for 20 iterations (Damping = 0.85). Nodes acting as heavy distributors or sinks (classic fraud indicators) light up mathematically.
2. **Community Detection (`find_communities`):** Implements a Union-Find (Disjoint-Set) algorithm to clump addresses that transact heavily amongst themselves. Accounts assigned to the same 'community' as a flagged shell immediately inherit associative risk.

---

## 5. FraudScope: Application Features and Frontend Mechanics

Once ingested via Django (`python manage.py import_aml_data --flush`), the UI serves the data to the investigator. The web-client uses sophisticated JavaScript (`fraudscope-features.js`) to mimic enterprise machine learning platforms live in the browser.

### 5.1. Explainable AI Engine (SHAP Values)
When an investigator selects an alert, the system calculates feature importance locally rather than delivering an opaque "Black Box" score. Features are independently weighted:
- **Transaction Amount Anomaly:** `(Current Amount / Network Max) * 0.9` 
- **Categorical Risk Factor:** E.g., Internal rule weights assigned: `SUSPICIOUS = 0.95`, `LAYERING = 0.90`, `B2B = 0.10`, `SALARY = 0.05`.
- **Round Number Heuristics:** If transaction amount `Modulo 50k == 0` or `100k == 0`, rule score spikes to `0.78` (typical human-operated Hawala trait).
- **Off-Hours Trading:** Transactions hitting between 10:00 PM and 06:00 AM receive an isolated score of `0.65`.
- **Payment Modality:** IMPS and Cash are natively weighted much higher (`0.82`) than UPI (`0.10`) for structured risk.

*Visual output:* A red-to-green gradient sliding bar natively built over D3, narrating to the agent the "primary driver" behind the flag.

### 5.2. Multi-Model Ensemble Simulator
In real-world environments, a combination of Supervised and Unsupervised models is strictly required. The frontend graphically simulates this execution:
1. **Isolation Forest (Anomaly Detection):** Simulates an unsupervised algorithmic evaluation focusing strictly on dimensional deviations. Adds organic mathematical noise utilizing structural string seeding to appear hyper-realistic. Returns a probability bounding the anomaly size.
2. **Random Forest (Classification):** Relies on structured features to assign probability of fraudulence based on historical classification. 
3. **The Ensemble Output:** Provides a composite metric combining the two models: `(RF * 0.55) + (IF * 0.45)`. An interactive threshold UI allows agents to dictate when an alert triggers the **FRAUD DETECTED** strict status.

### 5.3. Dynamic Neighborhood Analysis (D3.js Graphing)
Within the **Transaction Simulator**, investigators can script a synthetic transfer live. 
1. The JS script identifies the Source and Target.
2. It mines the global JSON maps and extracts the 1st-degree transactional neighbors up to a hard cap of 60 links. 
3. It spawns a `d3.forceSimulation()` instance combining `forceLink` (edges), `forceManyBody` (node repulsion matching charge constraints), and `forceCollide`. 
4. The requested simulated transaction is rendered over the network as a bold, dashed blue vector, dynamically proving how the network adjusts to the proposed flow in real-time.

---

## 6. Django Backend Capabilities and Views (`dashboard/views.py`)

The Django layer serves as the secure intermediary orchestrating data delivery. 

### 6.1. Dataset Segregation (`_build_india_datasets`)
Before pushing data to D3 components, the Python logic dynamically clusters the database contents into JSON packages organized identically by the initial generation profiles (Salaried, Business, Hawala). It calculates top-level aggregations on the fly: High Risk counts, Flagged Volume in INR, Community dispersion, drastically reducing client-side load times.

### 6.2. Web API Endpoints & State Management
- `dashboard()`: Delivers summary statistics, the top 60 accounts (by risk variance), the 20 most recent logs, and un-resolved alerts queue. Includes a search query (`?q=`) capability against names, cities, and IDs.
- `account_detail(account_id)`: Unpacks the deep 360-degree view of a single entity. Merges their incoming and outgoing transactional logs natively through a single `django.db.models.Q` object for maximum efficiency.
- `update_transaction_status(transaction_id)`: The endpoint protecting the data integrity. Strictly requires HTTP POST, restricts entries dynamically to valid Enums (`STATUS_CHOICES`), saves the `reviewer_note`, and updates the transactional resolution timestamps.

---

## 7. Operational Workflow (The User Experience)

1. **Dashboard Triage:** The investigator logs in and observes the high-level metrics (Total alert volume left over from overnight batches). D3 Donut Charts graphically segment account risk allocations.
2. **Queue Management:** Opening the `Alert Queue` via the navigation bar displays unhandled transactions.
3. **Deep Investigation:** Clicking an Alert initiates the **Model Workshop / Explainability view**. The user sees exactly *why* it was flagged—down to whether the AI disliked the time of day, or the source node's association mapping.
4. **Graph Validation:** By observing the mini-D3 map, the user can verify if the node sits on a suspicious edge of the graph.
5. **Resolution:** Utilizing the Django POST endpoints, the compliance officer selects "Confirm Fraud" or marks it "Cleared" along with a mandatory audit note, shifting the queue state permanently.

---
*End of Documentation — Comprehensive Architectural Deep-Dive. Formatted for complete export to Microsoft Word or PDF formatting tools.*
