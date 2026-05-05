import uuid

from django.db import models


class Account(models.Model):
    account_id = models.CharField(max_length=32, primary_key=True)
    name = models.CharField(max_length=160)
    profile = models.CharField(max_length=40)
    account_type = models.CharField(max_length=40)
    city = models.CharField(max_length=80, blank=True)
    bank = models.CharField(max_length=80, blank=True)
    risk_score = models.DecimalField(max_digits=6, decimal_places=3, default=0)
    balance = models.DecimalField(max_digits=16, decimal_places=2, default=0)
    pagerank = models.DecimalField(max_digits=12, decimal_places=6, default=0)
    community = models.IntegerField(default=0)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-risk_score", "name"]

    def __str__(self):
        return f"{self.name} ({self.account_id})"


class Transaction(models.Model):
    STATUS_PENDING = "pending"
    STATUS_REVIEW = "review"
    STATUS_FRAUD = "fraud"
    STATUS_CLEARED = "cleared"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_REVIEW, "Under review"),
        (STATUS_FRAUD, "Fraud"),
        (STATUS_CLEARED, "Cleared"),
    ]

    transaction_id = models.CharField(max_length=32, primary_key=True)
    source = models.ForeignKey(Account, related_name="outgoing_transactions", on_delete=models.CASCADE)
    target = models.ForeignKey(Account, related_name="incoming_transactions", on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=16, decimal_places=2)
    currency = models.CharField(max_length=8, default="INR")
    mode = models.CharField(max_length=40)
    note = models.CharField(max_length=255, blank=True)
    category = models.CharField(max_length=60, blank=True)
    timestamp = models.DateTimeField()
    flagged = models.BooleanField(default=False)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING)
    reviewer_note = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-timestamp"]

    def __str__(self):
        return self.transaction_id


class TransactionSubmission(models.Model):
    """User-submitted transaction reports collected via the public form."""

    MODE_CHOICES = [
        ('UPI', 'UPI'),
        ('NEFT', 'NEFT'),
        ('RTGS', 'RTGS'),
        ('IMPS', 'IMPS'),
        ('Cash', 'Cash'),
        ('Cheque', 'Cheque'),
        ('Card', 'Card / POS'),
        ('Wallet', 'Mobile Wallet'),
        ('Other', 'Other'),
    ]

    CATEGORY_CHOICES = [
        ('personal', 'Personal Transfer'),
        ('rent', 'Rent / Housing'),
        ('salary', 'Salary / Payroll'),
        ('business', 'Business Payment'),
        ('investment', 'Investment'),
        ('loan', 'Loan Repayment'),
        ('shopping', 'Shopping / Retail'),
        ('bill', 'Bill / Utility'),
        ('travel', 'Travel / Transport'),
        ('medical', 'Medical / Healthcare'),
        ('education', 'Education'),
        ('charity', 'Charity / Donation'),
        ('other', 'Other'),
    ]

    BANK_CHOICES = [
        ('SBI', 'State Bank of India'),
        ('HDFC', 'HDFC Bank'),
        ('ICICI', 'ICICI Bank'),
        ('Axis', 'Axis Bank'),
        ('Kotak', 'Kotak Mahindra Bank'),
        ('PNB', 'Punjab National Bank'),
        ('BOB', 'Bank of Baroda'),
        ('Canara', 'Canara Bank'),
        ('Union', 'Union Bank of India'),
        ('IDFC', 'IDFC First Bank'),
        ('IndusInd', 'IndusInd Bank'),
        ('Yes', 'Yes Bank'),
        ('Paytm', 'Paytm Payments Bank'),
        ('Airtel', 'Airtel Payments Bank'),
        ('Other', 'Other / Not listed'),
    ]

    reference_id = models.CharField(max_length=16, unique=True, editable=False)

    # Who submitted
    submitter_name = models.CharField(max_length=120)
    submitter_email = models.CharField(max_length=160, verbose_name='Email / Phone')

    # Parties
    sender_name = models.CharField(max_length=160)
    sender_account = models.CharField(max_length=100, blank=True)
    sender_bank = models.CharField(max_length=20, blank=True, choices=BANK_CHOICES)
    sender_city = models.CharField(max_length=80, blank=True)

    receiver_name = models.CharField(max_length=160)
    receiver_account = models.CharField(max_length=100, blank=True)
    receiver_bank = models.CharField(max_length=20, blank=True, choices=BANK_CHOICES)
    receiver_city = models.CharField(max_length=80, blank=True)

    # Transaction
    amount = models.DecimalField(max_digits=16, decimal_places=2)
    currency = models.CharField(max_length=8, default='INR')
    mode = models.CharField(max_length=20, choices=MODE_CHOICES)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    timestamp = models.DateTimeField(verbose_name='Date & Time of Transaction')
    note = models.CharField(max_length=255, blank=True)
    is_suspicious = models.BooleanField(default=False, verbose_name='Marked suspicious by submitter')

    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-submitted_at']
        verbose_name = 'Transaction Submission'
        verbose_name_plural = 'Transaction Submissions'

    def save(self, *args, **kwargs):
        if not self.reference_id:
            self.reference_id = uuid.uuid4().hex[:12].upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference_id} — {self.sender_name} → {self.receiver_name} ({self.amount} INR)"
