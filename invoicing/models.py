from django.db import models
from django.contrib.auth.models import User

# Create your models here.

class Invoice(models.Model):
    invoice_number = models.CharField(max_length=20, unique=True)
    customer_name = models.CharField(max_length=100)
    generated_by = models.ForeignKey(User, on_delete=models.CASCADE)
    hospital = models.ForeignKey("hospital.Hospital", on_delete=models.CASCADE)
    invoice_file = models.FileField(upload_to='invoices/%Y/%m/', blank=True, null=True, help_text="Upload invoice PDF or image file")
    ocr_dump = models.JSONField(default=dict, blank=True)
    

    def __str__(self):
        return f"Invoice {self.invoice_number} - {self.customer_name}"
    
    @property
    def customer_name(self):
        return self.ocr_dump.get('customer_name', None)
    
    @property
    def invoice_date(self):
        return self.ocr_dump.get('invoice_date', None)
    
    @property
    def total_amount(self):
        return self.ocr_dump.get('grand_total', None)