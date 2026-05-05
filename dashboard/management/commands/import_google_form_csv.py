"""
import_google_form_csv.py
-------------------------
Django management command to import a Google Form CSV response export
into the AML Shield India database (Account + Transaction models).

Expected Google Form columns (exact question titles from the form guide):
    Timestamp                              <- auto-added by Google Forms
    Your Name
    Sender Name
    Sender Account / UPI ID
    Sender Bank
    Sender City
    Receiver Name
    Receiver Account / UPI ID
    Receiver Bank
    Receiver City
    Amount (INR INR)
    Transaction Mode
    Category
    Date & Time of Transaction
    Transaction Note / Purpose
    Does this transaction seem suspicious?

Usage:
    python manage.py import_google_form_csv --file responses.csv
    python manage.py import_google_form_csv --file responses.csv --dry-run
    python manage.py import_google_form_csv --file responses.csv --prefix FRD
"""

import csv
import hashlib
import re
import math
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.utils.timezone import make_aware, is_naive

from dashboard.models import Account, Transaction


# --- Column name aliases ------------------------------------------------------
# Maps lowercase/stripped column headers -> internal keys.
# Add aliases here if your Google Form uses slightly different casing.

COLUMN_MAP = {
    # submitter
    "your name":                            "submitter_name",
    "name":                                 "submitter_name",

    # sender
    "sender name":                          "sender_name",
    "sender account / upi id":              "sender_account",
    "sender account/upi id":                "sender_account",
    "sender account":                       "sender_account",
    "sender upi":                           "sender_account",
    "sender bank":                          "sender_bank",
    "sender's bank":                        "sender_bank",
    "sender city":                          "sender_city",
    "sender's city":                        "sender_city",

    # receiver
    "receiver name":                        "receiver_name",
    "receiver account / upi id":            "receiver_account",
    "receiver account/upi id":              "receiver_account",
    "receiver account":                     "receiver_account",
    "receiver upi":                         "receiver_account",
    "receiver bank":                        "receiver_bank",
    "receiver's bank":                      "receiver_bank",
    "receiver city":                        "receiver_city",
    "receiver's city":                      "receiver_city",

    # transaction
    "amount (inr inr)":                     "amount",
    "amount (rs inr)":                      "amount",
    "amount (inr)":                         "amount",
    "amount (rs)":                          "amount",
    "amount":                               "amount",
    "transaction mode":                     "mode",
    "mode":                                 "mode",
    "category":                             "category",
    "date & time of transaction":           "timestamp",
    "date and time of transaction":         "timestamp",
    "date/time":                            "timestamp",
    "transaction note / purpose":           "note",
    "transaction note/purpose":             "note",
    "note":                                 "note",
    "purpose":                              "note",
    "does this transaction seem suspicious?": "is_suspicious",
    "suspicious":                           "is_suspicious",
}

# --- Value normalisers --------------------------------------------------------

MODE_NORMALIZE = {
    "upi": "UPI", "neft": "NEFT", "rtgs": "RTGS", "imps": "IMPS",
    "cash": "Cash", "cheque": "Cheque", "check": "Cheque",
    "card": "Card", "card / pos": "Card", "pos": "Card",
    "wallet": "Wallet", "mobile wallet": "Wallet",
    "other": "Other",
}

CATEGORY_NORMALIZE = {
    "personal transfer": "personal", "personal": "personal",
    "rent": "rent", "rent / housing": "rent", "rent/housing": "rent",
    "salary": "salary", "salary / payroll": "salary", "payroll": "salary",
    "business": "business", "business payment": "business",
    "investment": "investment",
    "loan": "loan", "loan repayment": "loan",
    "shopping": "shopping", "shopping / retail": "shopping", "retail": "shopping",
    "bill": "bill", "bill / utility": "bill", "utility": "bill",
    "travel": "travel", "travel / transport": "travel", "transport": "travel",
    "medical": "medical", "healthcare": "medical", "medical / healthcare": "medical",
    "education": "education",
    "charity": "charity", "charity / donation": "charity", "donation": "charity",
    "other": "other",
}

BANK_NORMALIZE = {
    "state bank of india": "SBI", "sbi": "SBI",
    "hdfc": "HDFC", "hdfc bank": "HDFC",
    "icici": "ICICI", "icici bank": "ICICI",
    "axis": "Axis", "axis bank": "Axis",
    "kotak": "Kotak", "kotak mahindra": "Kotak", "kotak mahindra bank": "Kotak",
    "pnb": "PNB", "punjab national bank": "PNB",
    "bob": "BOB", "bank of baroda": "BOB",
    "canara": "Canara", "canara bank": "Canara",
    "union": "Union", "union bank": "Union", "union bank of india": "Union",
    "idfc": "IDFC", "idfc first": "IDFC", "idfc first bank": "IDFC",
    "indusind": "IndusInd", "indusind bank": "IndusInd",
    "yes": "Yes", "yes bank": "Yes",
    "paytm": "Paytm", "paytm payments bank": "Paytm",
    "airtel": "Airtel", "airtel payments bank": "Airtel",
    "other": "Other", "other / not listed": "Other",
}

TIMESTAMP_FORMATS = [
    "%Y-%m-%d %H:%M:%S",
    "%d/%m/%Y %H:%M:%S",
    "%m/%d/%Y %H:%M:%S",      # Google Forms Timestamp column: 4/22/2026 12:34:56
    "%Y-%m-%dT%H:%M:%S",
    "%d-%m-%Y %H:%M",
    "%d/%m/%Y %H:%M",
    "%m/%d/%Y %H:%M",         # Google Forms with time
    "%Y-%m-%d %H:%M",
    "%m/%d/%Y",               # Google Forms Date field: 4/22/2026
    "%d/%m/%Y",
    "%Y-%m-%d",
    "%-m/%-d/%Y",             # Google Forms (Linux): 4/22/2026
]


# --- Helpers ------------------------------------------------------------------

def _slug(name: str) -> str:
    """Stable 8-char hex ID derived from a person/entity name."""
    return hashlib.md5(name.strip().lower().encode()).hexdigest()[:8].upper()


def _make_account_id(prefix: str, name: str) -> str:
    return f"{prefix}-{_slug(name)}"


def _normalise_col(col: str) -> str:
    return col.strip().lower().rstrip("*").strip()


def _parse_timestamp(raw: str) -> datetime | None:
    raw = raw.strip()
    for fmt in TIMESTAMP_FORMATS:
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    return None


def _parse_amount(raw: str) -> float | None:
    # Strip currency prefixes (INR, Rs, Re), commas, spaces, and the rupee sign placeholder
    cleaned = re.sub(r'(?i)^\s*(inr|rs\.?|re\.?)?\s*', '', raw.strip())  # leading currency word
    cleaned = re.sub(r'[,\s]', '', cleaned)  # commas and spaces
    try:
        val = float(cleaned)
        return val if val > 0 else None
    except ValueError:
        return None


def _normalise_mode(raw: str) -> str:
    return MODE_NORMALIZE.get(raw.strip().lower(), raw.strip() or "Other")


def _normalise_category(raw: str) -> str:
    return CATEGORY_NORMALIZE.get(raw.strip().lower(), "other")


def _normalise_bank(raw: str) -> str:
    return BANK_NORMALIZE.get(raw.strip().lower(), raw.strip() or "Other")


def _is_suspicious(raw: str) -> bool:
    return raw.strip().lower() in ("yes", "yes - seems suspicious", "yes - seems suspicious",
                                   "true", "1", "yes, seems suspicious")


# --- Risk Scoring -------------------------------------------------------------

def _compute_risk_score(
    amount: float,
    mode: str,
    category: str,
    is_suspicious: bool,
    sender_bank: str,
    receiver_bank: str,
) -> float:
    """
    Heuristic risk score in [0, 1] modelled after the synthetic generator logic.
    Higher = more suspicious.
    """
    score = 0.05  # base

    # Amount-based risk
    if amount >= 5_00_000:      score += 0.30
    elif amount >= 1_00_000:    score += 0.18
    elif amount >= 50_000:      score += 0.10
    elif amount >= 10_000:      score += 0.04

    # Round number suspicion (hawala signature)
    if amount > 0 and amount % 50_000 == 0:   score += 0.12
    elif amount > 0 and amount % 10_000 == 0: score += 0.06

    # Mode risk
    mode_risk = {
        "Cash": 0.18, "Wallet": 0.08, "IMPS": 0.04,
        "UPI": 0.02, "NEFT": 0.02, "RTGS": 0.05,
        "Cheque": 0.03, "Card": 0.01, "Other": 0.10,
    }
    score += mode_risk.get(mode, 0.05)

    # Category risk
    category_risk = {
        "personal": 0.06, "loan": 0.10, "investment": 0.08,
        "business": 0.05, "other": 0.08,
        "salary": 0.02, "rent": 0.03, "bill": 0.01,
        "shopping": 0.02, "travel": 0.03, "medical": 0.02,
        "education": 0.01, "charity": 0.04,
    }
    score += category_risk.get(category, 0.05)

    # Cross-bank: different banks on sender/receiver (layering signal)
    if sender_bank and receiver_bank and sender_bank != receiver_bank:
        score += 0.05

    # Self-reported suspicion
    if is_suspicious:
        score += 0.25

    return round(min(score, 1.0), 3)


# --- PageRank (same as generate_india_data.py) --------------------------------

def _simulate_pagerank(acc_ids, edges, iterations=20, damping=0.85):
    n = len(acc_ids)
    if n == 0:
        return {}
    ranks = {k: 1.0 / n for k in acc_ids}
    out_edges = defaultdict(list)
    for src, dst in edges:
        out_edges[src].append(dst)

    for _ in range(iterations):
        new_ranks = {}
        for acc in acc_ids:
            incoming = sum(
                ranks[src] / len(out_edges[src])
                for src in acc_ids
                if acc in out_edges[src] and out_edges[src]
            )
            new_ranks[acc] = (1 - damping) / n + damping * incoming
        ranks = new_ranks

    max_r = max(ranks.values()) or 1
    return {k: round(v / max_r, 6) for k, v in ranks.items()}


def _find_communities(acc_ids, edges):
    parent = {k: k for k in acc_ids}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x, y):
        px, py = find(x), find(y)
        if px != py:
            parent[px] = py

    for src, dst in edges:
        if src in parent and dst in parent:
            union(src, dst)

    comms = defaultdict(list)
    for k in acc_ids:
        comms[find(k)].append(k)
    return list(comms.values())


# --- Main Command -------------------------------------------------------------

class Command(BaseCommand):
    help = (
        "Import a Google Form CSV export of transaction data into the AML Shield database. "
        "Accounts are auto-generated from sender/receiver names. "
        "Risk scores, PageRank, and communities are computed automatically."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--file", "-f",
            required=True,
            help="Path to the Google Form CSV file (e.g. responses.csv).",
        )
        parser.add_argument(
            "--prefix",
            default="FRD",
            help="3-letter prefix for auto-generated transaction IDs (default: FRD).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Parse and score the CSV but do NOT write anything to the database.",
        )
        parser.add_argument(
            "--skip-errors",
            action="store_true",
            help="Skip rows with missing required fields instead of aborting.",
        )

    # -- handle -------------------------------------------------------------

    def handle(self, *args, **options):
        csv_path = Path(options["file"])
        if not csv_path.is_absolute():
            csv_path = Path.cwd() / csv_path

        if not csv_path.exists():
            raise CommandError(f"File not found: {csv_path}")

        prefix = options["prefix"].upper()[:6]
        dry_run = options["dry_run"]
        skip_errors = options["skip_errors"]

        self.stdout.write(self.style.MIGRATE_HEADING(
            f"\n{'[DRY RUN] ' if dry_run else ''}>> Importing Google Form CSV: {csv_path.name}\n"
        ))

        # -- 1. Read CSV --------------------------------------------------
        with open(csv_path, newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh)
            raw_headers = reader.fieldnames or []
            col_index = {_normalise_col(h): h for h in raw_headers}
            rows = list(reader)

        self.stdout.write(f"  Columns detected  : {len(raw_headers)}")
        self.stdout.write(f"  Response rows     : {len(rows)}")

        # Map detected headers to internal keys
        detected = {}
        for norm_col, original_col in col_index.items():
            internal = COLUMN_MAP.get(norm_col)
            if internal:
                detected[internal] = original_col

        self.stdout.write(f"  Mapped fields     : {sorted(detected.keys())}\n")

        required = {"sender_name", "receiver_name", "amount", "mode", "category", "timestamp"}
        missing_required = required - detected.keys()
        if missing_required and not skip_errors:
            raise CommandError(
                f"Required columns not found in CSV: {missing_required}\n"
                f"Check your Google Form question titles match the guide exactly."
            )

        # -- 2. Parse rows ------------------------------------------------
        parsed_rows = []
        skipped = 0

        for i, row in enumerate(rows, start=2):   # row 1 = header

            def get(key, default=""):
                col = detected.get(key)
                return row[col].strip() if col and col in row else default

            # Required fields
            sender_name   = get("sender_name")
            receiver_name = get("receiver_name")
            amount_raw    = get("amount")
            mode_raw      = get("mode")
            category_raw  = get("category")
            timestamp_raw = get("timestamp")

            errors = []
            if not sender_name:   errors.append("sender_name")
            if not receiver_name: errors.append("receiver_name")

            amount = _parse_amount(amount_raw)
            if amount is None:
                errors.append(f"amount (got '{amount_raw}')")

            ts = _parse_timestamp(timestamp_raw)
            if ts is None:
                errors.append(f"timestamp (got '{timestamp_raw}')")

            if errors:
                msg = f"  WARN  Row {i}: missing/invalid - {errors}"
                if skip_errors:
                    self.stdout.write(self.style.WARNING(msg + " [skipped]"))
                    skipped += 1
                    continue
                else:
                    raise CommandError(msg + "\n  Use --skip-errors to skip bad rows.")

            mode      = _normalise_mode(mode_raw)
            category  = _normalise_category(category_raw)
            note      = get("note", "")
            susp      = _is_suspicious(get("is_suspicious", "no"))
            s_bank    = _normalise_bank(get("sender_bank", ""))
            r_bank    = _normalise_bank(get("receiver_bank", ""))
            s_city    = get("sender_city", "")
            r_city    = get("receiver_city", "")
            s_account = get("sender_account", "")
            r_account = get("receiver_account", "")

            risk = _compute_risk_score(amount, mode, category, susp, s_bank, r_bank)

            parsed_rows.append({
                "sender_name":    sender_name,
                "sender_account": s_account,
                "sender_bank":    s_bank,
                "sender_city":    s_city,
                "receiver_name":  receiver_name,
                "receiver_account": r_account,
                "receiver_bank":  r_bank,
                "receiver_city":  r_city,
                "amount":         amount,
                "mode":           mode,
                "category":       category,
                "timestamp":      ts,
                "note":           note,
                "is_suspicious":  susp,
                "risk":           risk,
                "row_num":        i,
            })

        self.stdout.write(f"  Parsed OK   : {len(parsed_rows)}")
        self.stdout.write(f"  Skipped     : {skipped}\n")

        if not parsed_rows:
            self.stdout.write(self.style.WARNING("No valid rows to import. Exiting."))
            return

        # -- 3. Build account registry ------------------------------------
        # One Account per unique name. Risk score = max across all their txns.
        account_risk: dict[str, list[float]] = defaultdict(list)
        account_meta: dict[str, dict]        = {}

        for r in parsed_rows:
            for role in ("sender", "receiver"):
                name  = r[f"{role}_name"]
                acc_id = _make_account_id(prefix, name)
                account_risk[acc_id].append(r["risk"])
                if acc_id not in account_meta:
                    account_meta[acc_id] = {
                        "name":    name,
                        "bank":    r[f"{role}_bank"],
                        "city":    r[f"{role}_city"],
                        "account": r[f"{role}_account"],
                    }
                else:
                    # Enrich with any extra info from later rows
                    m = account_meta[acc_id]
                    if not m["bank"]    and r[f"{role}_bank"]:    m["bank"]    = r[f"{role}_bank"]
                    if not m["city"]    and r[f"{role}_city"]:    m["city"]    = r[f"{role}_city"]
                    if not m["account"] and r[f"{role}_account"]: m["account"] = r[f"{role}_account"]

        # Assign final risk = max of all txn risks for that account
        account_final_risk = {k: round(max(v), 3) for k, v in account_risk.items()}

        # -- 4. PageRank + communities -------------------------------------
        acc_ids = list(account_meta.keys())
        edges = [
            (_make_account_id(prefix, r["sender_name"]),
             _make_account_id(prefix, r["receiver_name"]))
            for r in parsed_rows
        ]

        pageranks   = _simulate_pagerank(acc_ids, edges)
        communities = _find_communities(acc_ids, edges)
        comm_map    = {a: i for i, c in enumerate(communities) for a in c}

        # -- 5. Preview table ---------------------------------------------
        self.stdout.write(self.style.MIGRATE_HEADING("  Accounts to create / update:"))
        self.stdout.write(f"  {'ID':<20} {'Name':<28} {'Risk':>6}  {'PR':>8}  {'Comm':>5}")
        self.stdout.write("  " + "-" * 72)
        for aid in acc_ids:
            meta = account_meta[aid]
            self.stdout.write(
                f"  {aid:<20} {meta['name']:<28} "
                f"{account_final_risk[aid]:>6.3f}  "
                f"{pageranks.get(aid, 0):>8.6f}  "
                f"{comm_map.get(aid, 0):>5}"
            )

        self.stdout.write("")
        self.stdout.write(self.style.MIGRATE_HEADING("  Transactions to import:"))
        self.stdout.write(
            f"  {'Row':>4}  {'Sender':<22} {'Receiver':<22} "
            f"{'Amount':>12}  {'Mode':<8} {'Risk':>6}  {'Susp'}"
        )
        self.stdout.write("  " + "-" * 85)
        for r in parsed_rows:
            susp_flag = "[YES]" if r["is_suspicious"] else "[no] "
            self.stdout.write(
                f"  {r['row_num']:>4}  {r['sender_name']:<22} {r['receiver_name']:<22} "
                f"INR{r['amount']:>11,.2f}  {r['mode']:<8} {r['risk']:>6.3f}  {susp_flag}"
            )

        flagged_count = sum(1 for r in parsed_rows if r["is_suspicious"] or r["risk"] >= 0.6)
        self.stdout.write(f"\n  Total transactions : {len(parsed_rows)}")
        self.stdout.write(f"  High-risk / flagged: {flagged_count}")
        self.stdout.write(f"  Unique accounts    : {len(acc_ids)}")

        if dry_run:
            self.stdout.write(self.style.SUCCESS("\n  [DRY RUN] No data written to database.\n"))
            return

        # -- 6. Write to DB -----------------------------------------------
        self.stdout.write(self.style.MIGRATE_HEADING("\n  Writing to database..."))

        accounts_created = accounts_updated = 0
        for aid in acc_ids:
            meta = account_meta[aid]
            obj, created = Account.objects.update_or_create(
                account_id=aid,
                defaults={
                    "name":         meta["name"],
                    "profile":      "real_submission",
                    "account_type": "individual",
                    "city":         meta["city"],
                    "bank":         meta["bank"],
                    "risk_score":   account_final_risk[aid],
                    "balance":      0,
                    "pagerank":     pageranks.get(aid, 0),
                    "community":    comm_map.get(aid, 0),
                    "metadata": {
                        "account_upi": meta["account"],
                        "source":      "google_form_import",
                    },
                },
            )
            if created:
                accounts_created += 1
            else:
                accounts_updated += 1

        txns_created = txns_updated = 0
        for idx, r in enumerate(parsed_rows, start=1):
            tx_id = f"{prefix}-{idx:05d}-{_slug(r['sender_name'] + r['receiver_name'] + str(r['amount']))}"

            # Make timestamp timezone-aware
            ts_aware = r["timestamp"]
            if is_naive(ts_aware):
                ts_aware = make_aware(ts_aware)

            flagged = r["is_suspicious"] or r["risk"] >= 0.6

            try:
                source = Account.objects.get(account_id=_make_account_id(prefix, r["sender_name"]))
                target = Account.objects.get(account_id=_make_account_id(prefix, r["receiver_name"]))
            except Account.DoesNotExist as e:
                self.stdout.write(self.style.ERROR(f"  Account lookup failed for row {r['row_num']}: {e}"))
                continue

            obj, created = Transaction.objects.update_or_create(
                transaction_id=tx_id,
                defaults={
                    "source":    source,
                    "target":    target,
                    "amount":    r["amount"],
                    "currency":  "INR",
                    "mode":      r["mode"],
                    "note":      r["note"],
                    "category":  r["category"],
                    "timestamp": ts_aware,
                    "flagged":   flagged,
                    "status":    (
                        Transaction.STATUS_REVIEW if flagged
                        else Transaction.STATUS_CLEARED
                    ),
                    "reviewer_note": (
                        "Self-reported as suspicious by submitter."
                        if r["is_suspicious"] else ""
                    ),
                },
            )
            if created:
                txns_created += 1
            else:
                txns_updated += 1

        # -- 7. Summary ---------------------------------------------------
        self.stdout.write(self.style.SUCCESS(
            f"\n  Done!\n"
            f"      Accounts     : {accounts_created} created, {accounts_updated} updated\n"
            f"      Transactions : {txns_created} created, {txns_updated} updated\n"
            f"      Flagged      : {flagged_count} transactions marked for review\n"
        ))
        self.stdout.write(
            "  -> Open your dashboard at http://127.0.0.1:8000/ to see the new data.\n"
            "  -> Check flagged transactions at http://127.0.0.1:8000/alerts/\n"
        )
