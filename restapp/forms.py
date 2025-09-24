from django import forms
from .models import HeadItem, HeadWaiter, KOT, SaleMaster, SaleDetails
from django.utils.timezone import now

class ItemForm(forms.ModelForm):
    class Meta:
        model = HeadItem
        fields = ['item', 'rate']
        widgets = {
            'item': forms.TextInput(attrs={'class': 'form-control'}),
            'rate': forms.NumberInput(attrs={'class': 'form-control'}),
        }

class WaiterForm(forms.ModelForm):
    class Meta:
        model = HeadWaiter
        fields = ['waiter']
        widgets = {
            'waiter': forms.TextInput(attrs={'class': 'form-control'})
        }

class KOTForm(forms.ModelForm):
    class Meta:
        model = KOT
        fields = ['table_no', 'item', 'qty']  # entry_no removed
        widgets = {
            'table_no': forms.TextInput(attrs={'class': 'form-control'}),
            'item': forms.Select(attrs={'class': 'form-control'}),
            'qty': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'value':1}),
        }
        
class SaleMasterForm(forms.ModelForm):
    class Meta:
        model = SaleMaster
        fields = [
            'billno', 'billdate', 'party', 'tableno', 'waiter',
            'billamt', 'discountper', 'discountamt',
            'adjustment', 'netamt', 'remark'
        ]
        widgets = {
            'billno': forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'billdate': forms.DateInput(
                attrs={'class': 'form-control', 'type': 'date'},
                format='%Y-%m-%d'
            ),
            'party': forms.TextInput(attrs={'class': 'form-control'}),
            'tableno': forms.NumberInput(attrs={'class': 'form-control'}),
            'waiter': forms.Select(attrs={'class': 'form-select'}),
            'billamt': forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'discountper': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'discountamt': forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'adjustment': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'netamt': forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'remark': forms.TextInput(attrs={'class': 'form-control'}),
        }
     # ✅ Add default initial for billdate
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:  # new sale
            self.fields['billdate'].initial = now().date()

class SaleDetailsForm(forms.ModelForm):
    class Meta:
        model = SaleDetails
        fields = ['item', 'qty', 'rate', 'itemamt']
        widgets = {
            'item': forms.Select(attrs={'class': 'form-select'}),  # Dropdown for items
            'qty': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'value': 1}),
            'rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'itemamt': forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
        }
      
