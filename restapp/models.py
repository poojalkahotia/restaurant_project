from django.db import models
from django.contrib.auth.hashers import make_password, check_password
# Create your models here.
class HeadItem(models.Model):
    item = models.CharField(max_length=100, primary_key=True)
    rate = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return self.item

class HeadWaiter(models.Model):
    waiter = models.CharField(max_length=100, primary_key=True)

    def __str__(self):
        return self.waiter

class KOT(models.Model):
    entry_no = models.IntegerField(primary_key=True, editable=False)  # Manual integer
    table_no = models.CharField(max_length=10)
    item = models.ForeignKey(HeadItem, on_delete=models.CASCADE)
    qty = models.PositiveIntegerField()
    billmade = models.BooleanField(default=False)  # True/False field

    def save(self, *args, **kwargs):
        if not self.entry_no:
            self.entry_no = self.get_next_entry_no()
        super().save(*args, **kwargs)

    @staticmethod
    def get_next_entry_no():
        last = KOT.objects.order_by('-entry_no').first()
        if last:
            return last.entry_no + 1
        return 1  # First entry
    
class SaleMaster(models.Model):
    billno = models.IntegerField(primary_key=True)   # BillNo as PK
    billdate = models.DateField()
    billtime = models.TimeField(null=True, blank=True)
    party = models.CharField(max_length=255, blank=True, null=True)
    tableno = models.IntegerField()
    waiter = models.ForeignKey(HeadWaiter, on_delete=models.SET_NULL, null=True)
    billamt = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discountper = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    discountamt = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    adjustment = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    netamt = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    remark = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return f"Bill {self.billno} - Table {self.tableno}"


class SaleDetails(models.Model):
    billno = models.ForeignKey(SaleMaster, on_delete=models.CASCADE)
    entryno = models.AutoField(primary_key=True)
    item = models.CharField(max_length=100)   # dropdown se aayega
    qty = models.IntegerField()
    rate = models.DecimalField(max_digits=10, decimal_places=2)
    itemamt = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.item} ({self.qty})"

class AdminAccess(models.Model):
    """Store single admin password (hashed). Create one row via admin or shell."""
    password_hash = models.CharField(max_length=255, help_text="Hashed admin password")

    def set_password(self, raw_password):
        self.password_hash = make_password(raw_password)

    def check_password(self, raw_password):
        return check_password(raw_password, self.password_hash)

    def __str__(self):
        return "Admin access"

    class Meta:
        verbose_name = "Admin access"
        verbose_name_plural = "Admin access"
    