from django import forms

from .models import TransactionSubmission


class TransactionSubmissionForm(forms.ModelForm):
    """Form for collecting transaction data from external users (friends)."""

    is_suspicious = forms.ChoiceField(
        choices=[('False', 'No, looks normal'), ('True', 'Yes, seems suspicious')],
        widget=forms.RadioSelect,
        initial='False',
        required=False,
    )

    class Meta:
        model = TransactionSubmission
        fields = [
            'submitter_name', 'submitter_email',
            'sender_name', 'sender_account', 'sender_bank', 'sender_city',
            'receiver_name', 'receiver_account', 'receiver_bank', 'receiver_city',
            'amount', 'mode', 'category', 'timestamp', 'note', 'is_suspicious',
        ]
        widgets = {
            'timestamp': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'mode': forms.RadioSelect,
        }

    def clean_amount(self):
        amount = self.cleaned_data.get('amount')
        if amount is not None and amount <= 0:
            raise forms.ValidationError('Amount must be greater than zero.')
        return amount

    def clean_is_suspicious(self):
        val = self.cleaned_data.get('is_suspicious')
        return val == 'True'
