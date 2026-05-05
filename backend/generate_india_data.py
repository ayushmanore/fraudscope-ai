"""
Indian AML Dataset Generator — Multi-Profile Edition
Three distinct profiles:
  1. SALARIED EMPLOYEES  — Regular ₹20K–₹80K/month salary credits, small UPI/NEFT transfers
  2. BUSINESSMEN         — High-volume ₹50L–₹5Cr GST transactions, vendor payments, advance tax
  3. HAWALA / FRAUD RING — Circular cash-equivalent transfers, benami accounts, shell firms

All amounts in Indian Rupees (₹). Names drawn from Indian name pools.
"""

import random
import json
from datetime import datetime, timedelta

random.seed(2024)

# ─── Indian Name Pools ────────────────────────────────────────────────────────

FIRST_NAMES = [
    "Aarav","Arjun","Rohan","Vikram","Suresh","Ramesh","Ankit","Nikhil","Rahul","Amit",
    "Sanjay","Deepak","Rajesh","Manish","Pradeep","Karan","Varun","Harsh","Aakash","Mohit",
    "Priya","Sneha","Anjali","Pooja","Ritu","Kavya","Neha","Divya","Swati","Meera",
    "Sunita","Rekha","Geeta","Lalita","Usha","Ananya","Shreya","Nisha","Pallavi","Sonia",
    "Pankaj","Gaurav","Vivek","Alok","Dinesh","Hemant","Naresh","Yogesh","Umesh","Bharat"
]

LAST_NAMES = [
    "Sharma","Verma","Singh","Gupta","Agarwal","Joshi","Patel","Shah","Mehta","Tiwari",
    "Mishra","Yadav","Kumar","Dubey","Pandey","Chauhan","Rawat","Nair","Pillai","Iyer",
    "Reddy","Naidu","Rao","Krishnan","Menon","Bose","Ghosh","Das","Roy","Mukherjee",
    "Malhotra","Kapoor","Khanna","Chawla","Anand","Bajaj","Bansal","Goel","Mittal","Saxena"
]

BUSINESS_NAMES = [
    "Shree Ram Enterprises","Laxmi Trading Co","Ganesh Exports","Patel Brothers Pvt Ltd",
    "Sharma & Sons","Agarwal Commodities","Gupta Textiles","Singh Steel Works",
    "Bharat Auto Parts","Nav Durga Traders","Mahavir Impex","Krishna Industries",
    "Om Sai Traders","Jai Ambe Enterprises","Surya Constructions","Lotus Agro Pvt Ltd",
    "Rajhans Jewellers","Metro City Builders","Saraswati Chemicals","Triveni Exports",
    "Raj Metals","National Distributors","Eastern Trading Hub","Continental Spices",
    "Sunrise Logistics","Golden Gate Realtors","Diamond Fabrics","Silver Arc Technologies"
]

SHELL_NAMES = [
    "Apex Fintech Solutions LLP","Nexus Capital Advisors","Horizon Ventures Pvt Ltd",
    "Sterling Fiscal Services","Zenith Holdings","Prestige Asset Management",
    "Prime Wealth Consultants","Crown Fiduciary Services","Omega Financial Hub",
    "Alpha Trade Finance","Pinnacle Realty Trust","Summit Corporate Services"
]

CITIES = [
    "Mumbai","Delhi","Bangalore","Chennai","Hyderabad","Ahmedabad","Pune","Kolkata",
    "Jaipur","Surat","Lucknow","Kanpur","Nagpur","Indore","Thane","Bhopal","Visakhapatnam"
]

BANKS = [
    "SBI","HDFC Bank","ICICI Bank","Axis Bank","Kotak Mahindra","Punjab National Bank",
    "Bank of Baroda","Canara Bank","Yes Bank","IndusInd Bank","IDFC First","Federal Bank"
]

TX_MODES_SALARIED = ["NEFT","UPI","IMPS","RTGS","UPI"]
TX_MODES_BUSINESS = ["RTGS","NEFT","Cheque","IMPS","RTGS","NEFT"]
TX_MODES_HAWALA = ["NEFT","Cash Deposit","UPI","IMPS","NEFT"]

def rnd_name():
    return f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"

def acc_id(prefix):
    return f"{prefix}{random.randint(100000,999999)}"

def ts(days_back=60):
    base = datetime(2026, 3, 1)
    delta = timedelta(days=random.randint(0, days_back),
                      hours=random.randint(6, 22),
                      minutes=random.randint(0, 59))
    return (base - delta).strftime("%Y-%m-%dT%H:%M:%S")

def rupees(mn, mx):
    """Random amount in INR, rounded to nearest 100"""
    return round(random.uniform(mn, mx) / 100) * 100

# ─── DATASET 1: SALARIED EMPLOYEES ───────────────────────────────────────────
# Profile: Monthly salary ₹25K–₹1.2L, small daily spends, occasional EMIs,
#          FD deposits, insurance premiums. Low variance, predictable cadence.

def build_salaried_dataset():
    random.seed(101)
    accounts = {}
    transactions = []
    tx_counter = [1]

    def add_tx(src, dst, amount, mode, note, flagged=False, category=""):
        transactions.append({
            "id": f"SAL-TX{tx_counter[0]:05d}",
            "source": src,
            "target": dst,
            "amount": amount,
            "currency": "INR",
            "mode": mode,
            "note": note,
            "category": category,
            "timestamp": ts(60),
            "flagged": flagged
        })
        tx_counter[0] += 1

    # 20 salaried employees
    employees = []
    employers = []

    # 5 employer accounts (companies that pay salary)
    employer_names = ["Infosys Ltd","TCS Payroll A/C","Wipro Technologies","HCL Systems","Cognizant India"]
    for i in range(5):
        eid = acc_id("EMP")
        accounts[eid] = {
            "id": eid, "name": employer_names[i],
            "profile": "employer", "type": "legitimate",
            "city": random.choice(["Bangalore","Pune","Hyderabad","Chennai","Noida"]),
            "bank": random.choice(BANKS),
            "monthly_payroll": rupees(5000000, 50000000),
            "risk_score": round(random.uniform(0.03, 0.10), 3),
            "balance": rupees(5000000, 50000000),
            "pagerank": 0, "community": 0
        }
        employers.append(eid)

    # 20 salaried persons
    for i in range(20):
        sid = acc_id("SAL")
        salary = rupees(25000, 120000)
        name = rnd_name()
        city = random.choice(CITIES)
        accounts[sid] = {
            "id": sid, "name": name,
            "profile": "salaried",
            "type": "legitimate",
            "city": city,
            "bank": random.choice(BANKS),
            "employer": random.choice(employers),
            "monthly_salary": salary,
            "risk_score": round(random.uniform(0.04, 0.18), 3),
            "balance": rupees(salary * 0.5, salary * 8),
            "pagerank": 0, "community": 0,
            "occupation": random.choice(["Software Engineer","Teacher","Bank Clerk","Govt Employee","Nurse","Accountant","HR Executive"])
        }
        employees.append(sid)

    # 5 utility/merchant accounts (recipients of spending)
    merchants = []
    merchant_names = ["Amazon India","Reliance JioMart","BigBasket","Swiggy","Zomato","Netflix India","Paytm Wallet","PhonePe","Ola Cabs","MakeMyTrip"]
    for i in range(5):
        mid = acc_id("MRC")
        accounts[mid] = {
            "id": mid, "name": random.choice(merchant_names),
            "profile": "merchant", "type": "legitimate",
            "city": "Pan India",
            "bank": "HDFC Bank",
            "risk_score": round(random.uniform(0.02, 0.08), 3),
            "balance": rupees(10000000, 100000000),
            "pagerank": 0, "community": 0
        }
        merchants.append(mid)

    # 3 shell / suspicious accounts that try to siphon from salaried
    shells = []
    for i in range(3):
        shid = acc_id("SHL")
        accounts[shid] = {
            "id": shid, "name": SHELL_NAMES[i],
            "profile": "shell", "type": "shell",
            "city": random.choice(["Mumbai","Delhi"]),
            "bank": random.choice(BANKS),
            "risk_score": round(random.uniform(0.55, 0.78), 3),
            "balance": rupees(500000, 3000000),
            "pagerank": 0, "community": 0
        }
        shells.append(shid)

    # ── Generate Transactions ──

    # Monthly salary credits (employer → employee) for 3 months
    for emp_id in employees:
        employer = accounts[emp_id]["employer"]
        salary = accounts[emp_id]["monthly_salary"]
        for month_offset in [0, 30, 60]:
            credit = rupees(salary * 0.92, salary * 0.95)  # TDS deducted
            add_tx(employer, emp_id, credit, "NEFT",
                   f"SAL CREDIT {accounts[emp_id]['name'].upper()[:10]}", False, "SALARY")

    # Routine monthly expenses
    expense_types = [
        (1200, 4500, "UPI", "RENT PAYMENT"),
        (500, 2000, "UPI", "GROCERY-BIGBASKET"),
        (300, 1200, "UPI", "FOOD-SWIGGY"),
        (500, 2000, "NEFT", "LIC PREMIUM"),
        (2000, 15000, "NEFT", "HOME LOAN EMI"),
        (800, 3000, "UPI", "ELECTRICITY BILL"),
        (299, 999, "UPI", "OTT SUBSCRIPTION"),
    ]
    for emp_id in employees:
        for _ in range(random.randint(8, 14)):
            mn, mx, mode, note = random.choice(expense_types)
            merchant = random.choice(merchants)
            add_tx(emp_id, merchant, rupees(mn, mx), mode, note, False, "EXPENSE")

    # Peer transfers (friendly UPI, splitting bills)
    for _ in range(20):
        src, dst = random.sample(employees, 2)
        add_tx(src, dst, rupees(200, 3000), "UPI",
               random.choice(["DINNER SPLIT","MOVIE TICKETS","PETROL SHARE","CRICKET POOL"]),
               False, "P2P")

    # FD deposits (to bank)
    for emp_id in random.sample(employees, 8):
        bank_acc = random.choice(merchants)  # repurpose merchant as bank FD
        add_tx(emp_id, bank_acc, rupees(50000, 300000), "NEFT", "FD DEPOSIT", False, "INVESTMENT")

    # ── SUSPICIOUS PATTERNS (anomalous for salaried) ──
    # Round-trip: salary → shell → back (loan fraud / benami)
    victims = random.sample(employees, 3)
    for v in victims:
        shell = random.choice(shells)
        amount = rupees(80000, 400000)  # way above normal tx size
        add_tx(v, shell, amount, "NEFT", "PERSONAL LOAN", True, "SUSPICIOUS")
        add_tx(shell, v, rupees(amount * 0.85, amount * 0.95), "IMPS", "RETURN TRANSFER", True, "SUSPICIOUS")

    # Smurfing: multiple small deposits just under ₹50,000 (Indian reporting threshold for cash)
    smurf_shell = shells[1]
    for _ in range(6):
        src = random.choice(employees)
        add_tx(src, smurf_shell, rupees(45000, 49900), "Cash Deposit",
               "CASH DEP", True, "SUSPICIOUS")

    # Salary diversion ring: emp → shell → shell → fraud account
    add_tx(employees[0], shells[0], rupees(150000, 500000), "NEFT", "INVESTMENT", True, "SUSPICIOUS")
    add_tx(shells[0], shells[2], rupees(130000, 450000), "RTGS", "FUND TRANSFER", True, "SUSPICIOUS")

    return _finalize("salaried", accounts, transactions)


# ─── DATASET 2: BUSINESSMEN ───────────────────────────────────────────────────
# Profile: High-volume GST-registered traders, real estate, wholesale.
#          Tx range ₹1L–₹5Cr. RTGS dominant. Tax payments, vendor advances.

def build_business_dataset():
    random.seed(202)
    accounts = {}
    transactions = []
    tx_counter = [1]

    def add_tx(src, dst, amount, mode, note, flagged=False, category=""):
        transactions.append({
            "id": f"BIZ-TX{tx_counter[0]:05d}",
            "source": src,
            "target": dst,
            "amount": amount,
            "currency": "INR",
            "mode": mode,
            "note": note,
            "category": category,
            "timestamp": ts(60),
            "flagged": flagged
        })
        tx_counter[0] += 1

    # 18 legitimate business accounts
    businesses = []
    for i in range(18):
        bid = acc_id("BIZ")
        bname = random.choice(BUSINESS_NAMES)
        city = random.choice(CITIES)
        annual_turnover = rupees(5000000, 500000000)
        accounts[bid] = {
            "id": bid,
            "name": bname,
            "profile": "businessman",
            "type": "legitimate",
            "city": city,
            "bank": random.choice(BANKS),
            "gstin": f"27{random.randint(10000000000000, 99999999999999)}Z{random.randint(0,9)}",
            "sector": random.choice(["Trading","Manufacturing","Real Estate","Export","Retail","Construction"]),
            "annual_turnover": annual_turnover,
            "risk_score": round(random.uniform(0.08, 0.28), 3),
            "balance": rupees(annual_turnover * 0.02, annual_turnover * 0.15),
            "pagerank": 0, "community": 0
        }
        businesses.append(bid)

    # Govt/Tax accounts
    tax_accounts = []
    for name in ["Income Tax Dept - TDS","GST Network","Customs Duty A/C","Advance Tax Pool"]:
        tid = acc_id("GOV")
        accounts[tid] = {
            "id": tid, "name": name,
            "profile": "government", "type": "legitimate",
            "city": "New Delhi", "bank": "SBI",
            "risk_score": 0.01, "balance": 9999999999,
            "pagerank": 0, "community": 0
        }
        tax_accounts.append(tid)

    # Shell companies (over-invoicing / under-invoicing fraud)
    shells = []
    for i in range(6):
        shid = acc_id("SHL")
        accounts[shid] = {
            "id": shid, "name": SHELL_NAMES[i+4],
            "profile": "shell", "type": "shell",
            "city": random.choice(["Mumbai","Ahmedabad","Delhi"]),
            "bank": random.choice(BANKS),
            "risk_score": round(random.uniform(0.50, 0.72), 3),
            "balance": rupees(1000000, 20000000),
            "pagerank": 0, "community": 0
        }
        shells.append(shid)

    # Fraud ring (hawala nodes embedded in business network)
    fraud_ring = []
    for i in range(4):
        fid = acc_id("HAW")
        accounts[fid] = {
            "id": fid,
            "name": f"{rnd_name()} (Benami)",
            "profile": "hawala_agent",
            "type": "fraud",
            "city": random.choice(["Mumbai","Delhi","Surat","Ahmedabad"]),
            "bank": random.choice(BANKS),
            "risk_score": round(random.uniform(0.78, 0.97), 3),
            "balance": rupees(500000, 5000000),
            "pagerank": 0, "community": 0
        }
        fraud_ring.append(fid)

    # ── Generate Transactions ──

    # B2B payments (vendor to vendor)
    for _ in range(50):
        src, dst = random.sample(businesses, 2)
        sector_src = accounts[src]["sector"]
        amount = rupees(100000, 5000000)
        note_map = {
            "Trading": "GOODS PURCHASE INV",
            "Manufacturing": "RAW MATERIAL SUPPLY",
            "Real Estate": "PLOT ADVANCE PAYMENT",
            "Export": "EXPORT CONSIGNMENT",
            "Retail": "STOCK PURCHASE",
            "Construction": "MATERIAL ADVANCE"
        }
        add_tx(src, dst, amount, random.choice(["RTGS","NEFT","Cheque"]),
               f"{note_map.get(sector_src,'PAYMENT')} #{random.randint(1000,9999)}",
               False, "B2B")

    # Tax payments
    for biz in businesses:
        turnover = accounts[biz]["annual_turnover"]
        # GST (quarterly)
        for _ in range(2):
            add_tx(biz, random.choice(tax_accounts),
                   rupees(turnover * 0.015, turnover * 0.05),
                   "NEFT", "GST CHALLAN PAYMENT", False, "TAX")
        # TDS
        add_tx(biz, tax_accounts[0], rupees(10000, 500000), "NEFT", "TDS DEPOSIT", False, "TAX")
        # Advance tax
        if random.random() > 0.5:
            add_tx(biz, tax_accounts[3], rupees(50000, 2000000), "RTGS", "ADVANCE TAX Q3", False, "TAX")

    # Salary payouts from businesses
    for biz in random.sample(businesses, 8):
        for _ in range(random.randint(5, 15)):
            add_tx(biz, random.choice(businesses),
                   rupees(30000, 150000), "NEFT",
                   f"SALARY CREDIT {rnd_name()[:8].upper()}", False, "SALARY")

    # ── SUSPICIOUS PATTERNS ──

    # Over-invoicing / ghost vendor payments (business → shell)
    for biz in random.sample(businesses, 5):
        shell = random.choice(shells)
        amount = rupees(500000, 10000000)
        add_tx(biz, shell, amount, "RTGS",
               f"CONSULTING FEE INV#{random.randint(100,999)}", True, "SUSPICIOUS")
        # Shell passes to fraud ring
        add_tx(shell, random.choice(fraud_ring),
               rupees(amount * 0.8, amount * 0.95), "NEFT",
               "FUND TRANSFER", True, "SUSPICIOUS")

    # Circular business ring (round-tripping to inflate revenue)
    ring_members = random.sample(businesses, 4)
    base_amount = rupees(2000000, 8000000)
    for i in range(len(ring_members)):
        src = ring_members[i]
        dst = ring_members[(i+1) % len(ring_members)]
        add_tx(src, dst, rupees(base_amount*0.95, base_amount*1.05),
               "RTGS", f"GOODS SUPPLY AGR#{i+1}", True, "SUSPICIOUS")

    # Hawala circular ring
    for i in range(len(fraud_ring)):
        src = fraud_ring[i]
        dst = fraud_ring[(i+1) % len(fraud_ring)]
        add_tx(src, dst, rupees(500000, 3000000), "NEFT",
               "PERSONAL TRANSFER", True, "SUSPICIOUS")

    # Cross-injection: business cash out via hawala
    add_tx(businesses[0], fraud_ring[0], rupees(1000000, 5000000),
           "RTGS", "ADVANCE PAYMENT", True, "SUSPICIOUS")
    add_tx(fraud_ring[-1], shells[0], rupees(800000, 4000000),
           "NEFT", "LOAN REPAYMENT", True, "SUSPICIOUS")

    return _finalize("business", accounts, transactions)


# ─── DATASET 3: HAWALA NETWORK ────────────────────────────────────────────────
# Profile: Pure hawala / underground banking. Frequent round-number transfers,
#          no economic purpose, many-to-one aggregation, cross-border links.
#          Amounts: ₹50K–₹50L per leg. High velocity.

def build_hawala_dataset():
    random.seed(303)
    accounts = {}
    transactions = []
    tx_counter = [1]

    def add_tx(src, dst, amount, mode, note, flagged=False, category=""):
        transactions.append({
            "id": f"HAW-TX{tx_counter[0]:05d}",
            "source": src,
            "target": dst,
            "amount": amount,
            "currency": "INR",
            "mode": mode,
            "note": note,
            "category": category,
            "timestamp": ts(30),
            "flagged": flagged
        })
        tx_counter[0] += 1

    def round_amount(mn, mx):
        """Hawala uses very round numbers"""
        return random.choice([
            round(random.uniform(mn, mx) / 50000) * 50000,
            round(random.uniform(mn, mx) / 100000) * 100000,
            round(random.uniform(mn, mx) / 500000) * 500000,
        ])

    # 8 "clean front" accounts (appear legitimate)
    fronts = []
    front_names = ["Sonu Provision Store","Monu Mobile Repair","Lucky Grocery","Fast Track Couriers",
                   "New India Saree House","Om Prakash & Co","Shree Ji Jewellers","Hari Kirpa Travels"]
    for i in range(8):
        fid = acc_id("FRN")
        accounts[fid] = {
            "id": fid,
            "name": front_names[i],
            "profile": "front_business",
            "type": "shell",
            "city": random.choice(["Delhi","Mumbai","Ahmedabad","Surat"]),
            "bank": random.choice(BANKS),
            "risk_score": round(random.uniform(0.42, 0.65), 3),
            "balance": rupees(500000, 3000000),
            "pagerank": 0, "community": 0
        }
        fronts.append(fid)

    # 12 hawala operator accounts
    operators = []
    operator_names = [
        "Irfan Shaikh","Salim Mirza","Riyaz Khan","Farooq Bhai",
        "Munna Chacha","Bada Seth","Dubai Contact","Karachi Link",
        "Abdullah Trader","Rafiq Usman","Zubair & Sons","Haider Ali"
    ]
    for i in range(12):
        oid = acc_id("OPR")
        accounts[oid] = {
            "id": oid,
            "name": operator_names[i],
            "profile": "hawala_operator",
            "type": "fraud",
            "city": random.choice(["Mumbai","Delhi","Hyderabad","Ahmedabad","Surat"]),
            "bank": random.choice(BANKS),
            "risk_score": round(random.uniform(0.68, 0.95), 3),
            "balance": rupees(1000000, 10000000),
            "pagerank": 0, "community": 0
        }
        operators.append(oid)

    # 6 benami accounts (name-lender accounts)
    benames = []
    for i in range(6):
        bid = acc_id("BNM")
        accounts[bid] = {
            "id": bid,
            "name": rnd_name() + " (Benami)",
            "profile": "benami",
            "type": "fraud",
            "city": random.choice(CITIES),
            "bank": random.choice(BANKS),
            "risk_score": round(random.uniform(0.72, 0.92), 3),
            "balance": rupees(200000, 2000000),
            "pagerank": 0, "community": 0
        }
        benames.append(bid)

    # ── Generate Transactions ──

    # Aggregation: many fronts → single operator (smurfing equivalent)
    for _ in range(3):
        aggregator = random.choice(operators[:4])
        for front in random.sample(fronts, random.randint(4, 7)):
            add_tx(front, aggregator,
                   round_amount(400000, 2000000),
                   "Cash Deposit",
                   f"CASH DEP {random.randint(1,999):03d}", True, "AGGREGATION")

    # Layering: operator → operator chains
    for _ in range(15):
        chain_len = random.randint(2, 4)
        chain = random.sample(operators, chain_len)
        amount = round_amount(1000000, 10000000)
        for i in range(len(chain)-1):
            add_tx(chain[i], chain[i+1],
                   round(amount * (0.98 - i*0.005) / 100) * 100,
                   random.choice(["NEFT","IMPS"]),
                   random.choice(["PERSONAL TRANSFER","LOAN REPAYMENT","ADVANCE","SETTLEMENT"]),
                   True, "LAYERING")

    # Circular rings (3 rings of different sizes)
    ring_configs = [
        random.sample(operators, 3),
        random.sample(operators, 4),
        random.sample(operators[:6] + benames[:3], 4),
    ]
    for ring in ring_configs:
        amount = round_amount(500000, 5000000)
        for i in range(len(ring)):
            add_tx(ring[i], ring[(i+1) % len(ring)],
                   round(amount * random.uniform(0.95, 1.05) / 100) * 100,
                   "NEFT", "TRANSFER", True, "CIRCULAR_RING")

    # Placement: benami accounts receive and hold
    for op in random.sample(operators, 5):
        ben = random.choice(benames)
        add_tx(op, ben, round_amount(500000, 3000000),
               "IMPS", "PERSONAL", True, "PLACEMENT")

    # Some "clean" looking transactions from fronts
    for _ in range(12):
        src = random.choice(fronts)
        dst = random.choice(fronts + operators[:3])
        if src != dst:
            add_tx(src, dst, rupees(10000, 80000), "UPI",
                   random.choice(["GOODS SUPPLY","PAYMENT","ADVANCE","STOCK"]),
                   False, "COVER")

    # Cross operator final extraction
    for ben in benames[:3]:
        add_tx(ben, random.choice(fronts),
               round_amount(300000, 1000000),
               "NEFT", "LOAN RETURN", True, "EXTRACTION")

    return _finalize("hawala", accounts, transactions)


# ─── Shared utilities ─────────────────────────────────────────────────────────

def simulate_pagerank(accounts, transactions, iterations=20, damping=0.85):
    n = len(accounts)
    if n == 0: return {}
    ranks = {k: 1.0/n for k in accounts}
    out_edges = {k: [] for k in accounts}
    for tx in transactions:
        if tx["source"] in accounts and tx["target"] in accounts:
            out_edges[tx["source"]].append(tx["target"])
    for _ in range(iterations):
        new_ranks = {}
        for acc_id in accounts:
            incoming = sum(
                ranks[src] / len(out_edges[src])
                for src in accounts
                if acc_id in out_edges[src] and out_edges[src]
            )
            new_ranks[acc_id] = (1 - damping)/n + damping * incoming
        ranks = new_ranks
    max_r = max(ranks.values()) or 1
    return {k: round(v/max_r, 4) for k, v in ranks.items()}

def find_communities(accounts, transactions):
    parent = {k: k for k in accounts}
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    def union(x, y):
        px, py = find(x), find(y)
        if px != py: parent[px] = py
    for tx in transactions:
        if tx["source"] in accounts and tx["target"] in accounts:
            union(tx["source"], tx["target"])
    comms = {}
    for k in accounts:
        r = find(k)
        comms.setdefault(r, []).append(k)
    return list(comms.values())

def _finalize(dataset_name, accounts, transactions):
    pr = simulate_pagerank(accounts, transactions)
    for k in accounts:
        accounts[k]["pagerank"] = pr.get(k, 0)
    comms = find_communities(accounts, transactions)
    comm_map = {a: i for i, c in enumerate(comms) for a in c}
    for k in accounts:
        accounts[k]["community"] = comm_map.get(k, 0)

    flagged = [t for t in transactions if t["flagged"]]
    flagged_vol = sum(t["amount"] for t in flagged)

    dataset = {
        "dataset_name": dataset_name,
        "currency": "INR",
        "accounts": list(accounts.values()),
        "transactions": transactions,
        "stats": {
            "total_accounts": len(accounts),
            "total_transactions": len(transactions),
            "flagged_transactions": len(flagged),
            "flagged_volume_inr": round(flagged_vol, 2),
            "communities": len(comms),
            "high_risk_accounts": sum(1 for a in accounts.values() if a["risk_score"] > 0.6)
        }
    }
    path = f"dataset_{dataset_name}.json"
    with open(path, "w") as f:
        json.dump(dataset, f, indent=2, ensure_ascii=False)

    print(f"✅ [{dataset_name.upper()}] {len(accounts)} accounts | {len(transactions)} txns "
          f"| {len(flagged)} flagged | ₹{flagged_vol:,.0f} suspicious volume")
    return dataset


# ─── Run all three ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n🇮🇳  Indian AML Dataset Generator\n" + "="*45)
    d1 = build_salaried_dataset()
    d2 = build_business_dataset()
    d3 = build_hawala_dataset()

    # Combined master dataset
    all_accounts = d1["accounts"] + d2["accounts"] + d3["accounts"]
    all_txns = d1["transactions"] + d2["transactions"] + d3["transactions"]
    master = {
        "currency": "INR",
        "datasets": ["salaried", "business", "hawala"],
        "accounts": all_accounts,
        "transactions": all_txns,
        "stats": {
            "total_accounts": len(all_accounts),
            "total_transactions": len(all_txns),
            "flagged_transactions": sum(1 for t in all_txns if t["flagged"]),
            "flagged_volume_inr": sum(t["amount"] for t in all_txns if t["flagged"])
        }
    }
    with open("dataset_master.json", "w") as f:
        json.dump(master, f, indent=2, ensure_ascii=False)

    print(f"\n📦 Master dataset: {len(all_accounts)} accounts | {len(all_txns)} transactions")
    print("Files written: dataset_salaried.json, dataset_business.json, dataset_hawala.json, dataset_master.json\n")
