from django.contrib import admin

from .models import Account, Transaction, TransactionSubmission


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ("account_id", "name", "profile", "account_type", "city", "bank", "risk_score", "balance")
    list_filter = ("profile", "account_type", "city", "bank")
    search_fields = ("account_id", "name", "city", "bank")
    readonly_fields = ("account_id",)


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("transaction_id", "source", "target", "amount", "mode", "category", "flagged", "status", "timestamp")
    list_filter = ("flagged", "status", "category", "mode")
    search_fields = ("transaction_id", "source__account_id", "source__name", "target__account_id", "target__name", "note")
    list_editable = ("status",)
    readonly_fields = ("transaction_id", "updated_at")


@admin.register(TransactionSubmission)
class TransactionSubmissionAdmin(admin.ModelAdmin):
    list_display = (
        "reference_id", "submitter_name", "sender_name", "receiver_name",
        "amount", "mode", "category", "is_suspicious", "submitted_at"
    )
    list_filter = ("mode", "category", "is_suspicious", "sender_bank", "receiver_bank")
    search_fields = (
        "reference_id", "submitter_name", "submitter_email",
        "sender_name", "receiver_name", "note"
    )
    readonly_fields = ("reference_id", "submitted_at")
    date_hierarchy = "submitted_at"
