import json
from decimal import Decimal

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import TransactionSubmissionForm
from .models import Account, Transaction, TransactionSubmission


def _decimal_default(obj):
    """JSON serializer for Decimal values."""
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


def _build_india_datasets():
    """Build INDIA_DATASETS dict grouped by profile type for the FraudScope dashboard."""
    profile_groups = {
        'salaried': ['salaried', 'employer', 'merchant'],
        'business': ['businessman', 'government', 'shell', 'hawala_agent'],
        'hawala': ['front_business', 'hawala_operator', 'benami'],
    }

    all_accounts = list(Account.objects.all().values(
        'account_id', 'name', 'profile', 'account_type', 'city', 'bank',
        'risk_score', 'balance', 'pagerank', 'community', 'metadata'
    ))
    all_transactions = list(Transaction.objects.all().values(
        'transaction_id', 'source_id', 'target_id', 'amount', 'currency',
        'mode', 'note', 'category', 'timestamp', 'flagged'
    ))

    # Build account id -> profile mapping
    acc_profile_map = {a['account_id']: a['profile'] for a in all_accounts}

    datasets = {}
    for ds_name, profiles in profile_groups.items():
        ds_accounts = [
            {
                'id': a['account_id'], 'name': a['name'], 'profile': a['profile'],
                'type': a['account_type'], 'city': a['city'], 'bank': a['bank'],
                'risk_score': float(a['risk_score']), 'balance': float(a['balance']),
                'pagerank': float(a['pagerank']), 'community': a['community'],
                **a['metadata'],
            }
            for a in all_accounts
            if a['profile'] in profiles
        ]
        ds_acc_ids = {a['id'] for a in ds_accounts}
        ds_txs = [
            {
                'id': t['transaction_id'],
                'source': t['source_id'], 'target': t['target_id'],
                'amount': float(t['amount']), 'mode': t['mode'],
                'note': t['note'], 'category': t['category'],
                'timestamp': t['timestamp'].strftime('%Y-%m-%dT%H:%M:%S'),
                'flagged': t['flagged'],
            }
            for t in all_transactions
            if t['source_id'] in ds_acc_ids or t['target_id'] in ds_acc_ids
        ]
        flagged = [t for t in ds_txs if t['flagged']]
        flagged_vol = int(sum(t['amount'] for t in flagged))
        high_risk = sum(1 for a in ds_accounts if a['risk_score'] > 0.6)
        communities = len(set(a['community'] for a in ds_accounts))
        datasets[ds_name] = {
            'accounts': ds_accounts,
            'transactions': ds_txs,
            'stats': {
                'total_accounts': len(ds_accounts),
                'total_transactions': len(ds_txs),
                'flagged_transactions': len(flagged),
                'flagged_volume_inr': flagged_vol,
                'communities': communities,
                'high_risk_accounts': high_risk,
            },
            'dataset_name': ds_name,
        }
    return datasets


def dashboard(request):
    query = request.GET.get("q", "").strip()
    accounts = Account.objects.all()
    if query:
        accounts = accounts.filter(
            Q(account_id__icontains=query)
            | Q(name__icontains=query)
            | Q(city__icontains=query)
            | Q(bank__icontains=query)
            | Q(profile__icontains=query)
        )

    stats = {
        "accounts": Account.objects.count(),
        "transactions": Transaction.objects.count(),
        "flagged": Transaction.objects.filter(flagged=True).count(),
        "flagged_volume": Transaction.objects.filter(flagged=True).aggregate(total=Sum("amount"))["total"] or 0,
    }

    india_datasets = _build_india_datasets()

    context = {
        "query": query,
        "stats": stats,
        "accounts": accounts[:60],
        "recent_transactions": Transaction.objects.select_related("source", "target")[:20],
        "alert_transactions": Transaction.objects.select_related("source", "target").filter(flagged=True).exclude(
            status=Transaction.STATUS_CLEARED
        )[:10],
        "india_datasets_json": json.dumps(india_datasets, default=_decimal_default),
    }
    return render(request, "dashboard/dashboard.html", context)


def account_detail(request, account_id):
    account = get_object_or_404(Account, account_id=account_id)
    transactions = Transaction.objects.select_related("source", "target").filter(Q(source=account) | Q(target=account))
    context = {
        "account": account,
        "transactions": transactions,
        "incoming_total": transactions.filter(target=account).aggregate(total=Sum("amount"))["total"] or 0,
        "outgoing_total": transactions.filter(source=account).aggregate(total=Sum("amount"))["total"] or 0,
        "flagged_count": transactions.filter(flagged=True).count(),
    }
    return render(request, "dashboard/account_detail.html", context)


@staff_member_required
def alert_queue(request):
    status = request.GET.get("status", Transaction.STATUS_REVIEW)
    transactions = Transaction.objects.select_related("source", "target").filter(flagged=True)
    if status != "all":
        transactions = transactions.filter(status=status)
    return render(
        request,
        "dashboard/alert_queue.html",
        {
            "transactions": transactions,
            "selected_status": status,
            "statuses": Transaction.STATUS_CHOICES,
        },
    )


@staff_member_required
@require_POST
def update_transaction_status(request, transaction_id):
    transaction = get_object_or_404(Transaction, transaction_id=transaction_id, flagged=True)
    status = request.POST.get("status")
    if status not in dict(Transaction.STATUS_CHOICES):
        messages.error(request, "Invalid transaction status.")
        return redirect("dashboard:alert_queue")

    transaction.status = status
    transaction.reviewer_note = request.POST.get("reviewer_note", "").strip()
    transaction.save(update_fields=["status", "reviewer_note", "updated_at"])
    messages.success(request, f"{transaction.transaction_id} marked as {transaction.get_status_display()}.")
    return redirect(request.POST.get("next") or "dashboard:alert_queue")


def submit_transaction(request):
    """Public form for friends to submit transaction data."""
    if request.method == "POST":
        form = TransactionSubmissionForm(request.POST)
        if form.is_valid():
            submission = form.save()
            return render(request, "dashboard/submit_transaction.html", {
                "submitted": True,
                "submission": submission,
            })
    else:
        form = TransactionSubmissionForm()

    return render(request, "dashboard/submit_transaction.html", {
        "submitted": False,
        "form": form,
    })
