import json
from pathlib import Path

from django.core.management.base import BaseCommand
from django.utils.dateparse import parse_datetime
from django.utils.timezone import make_aware, is_naive

from dashboard.models import Account, Transaction


class Command(BaseCommand):
    help = "Import AML Shield India JSON data into the Django database."

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            default="backend/dataset_master.json",
            help="Path to the AML JSON dataset, relative to the project root by default.",
        )
        parser.add_argument(
            "--flush",
            action="store_true",
            help="Delete existing accounts and transactions before importing.",
        )

    def handle(self, *args, **options):
        dataset_path = Path(options["file"])
        if not dataset_path.is_absolute():
            dataset_path = Path.cwd() / dataset_path

        if options["flush"]:
            Transaction.objects.all().delete()
            Account.objects.all().delete()

        payload = json.loads(dataset_path.read_text(encoding="utf-8"))

        for raw_account in payload.get("accounts", []):
            known = {
                "id",
                "name",
                "profile",
                "type",
                "city",
                "bank",
                "risk_score",
                "balance",
                "pagerank",
                "community",
            }
            metadata = {key: value for key, value in raw_account.items() if key not in known}
            Account.objects.update_or_create(
                account_id=raw_account["id"],
                defaults={
                    "name": raw_account.get("name", raw_account["id"]),
                    "profile": raw_account.get("profile", ""),
                    "account_type": raw_account.get("type", ""),
                    "city": raw_account.get("city", ""),
                    "bank": raw_account.get("bank", ""),
                    "risk_score": raw_account.get("risk_score", 0),
                    "balance": raw_account.get("balance", 0),
                    "pagerank": raw_account.get("pagerank", 0),
                    "community": raw_account.get("community", 0),
                    "metadata": metadata,
                },
            )

        missing = set()
        imported_transactions = 0
        for raw_tx in payload.get("transactions", []):
            try:
                source = Account.objects.get(account_id=raw_tx["source"])
                target = Account.objects.get(account_id=raw_tx["target"])
            except Account.DoesNotExist:
                missing.add(raw_tx["id"])
                continue

            timestamp = parse_datetime(raw_tx["timestamp"])
            if timestamp and is_naive(timestamp):
                timestamp = make_aware(timestamp)

            flagged = raw_tx.get("flagged", False)
            Transaction.objects.update_or_create(
                transaction_id=raw_tx["id"],
                defaults={
                    "source": source,
                    "target": target,
                    "amount": raw_tx.get("amount", 0),
                    "currency": raw_tx.get("currency", "INR"),
                    "mode": raw_tx.get("mode", ""),
                    "note": raw_tx.get("note", ""),
                    "category": raw_tx.get("category", ""),
                    "timestamp": timestamp,
                    "flagged": flagged,
                    "status": Transaction.STATUS_REVIEW if flagged else Transaction.STATUS_CLEARED,
                },
            )
            imported_transactions += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Imported {Account.objects.count()} accounts and {imported_transactions} transactions from {dataset_path}."
            )
        )
        if missing:
            self.stdout.write(self.style.WARNING(f"Skipped {len(missing)} transactions with missing accounts."))
