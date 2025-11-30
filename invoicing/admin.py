from django.contrib import admin
from django.utils.html import format_html
import json
from .models import Invoice


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    """Admin interface for Invoice model with file upload and OCR display."""

    list_display = ('invoice_number', 'customer_name', 'hospital', 'generated_by', 'has_file', 'ocr_status')
    list_filter = ('hospital', 'generated_by')
    search_fields = ('invoice_number', 'customer_name')
    readonly_fields = ('extracted_customer_name', 'extracted_invoice_date', 'extracted_total_amount', 'formatted_ocr_dump')

    fieldsets = (
        ('Invoice Information', {
            'fields': ('invoice_number', 'customer_name', 'hospital', 'generated_by')
        }),
        ('File Upload', {
            'fields': ('invoice_file',),
            'description': 'Upload an invoice file (PDF or image). OCR processing will happen automatically in the background.'
        }),
        ('OCR Results', {
            'fields': ('extracted_customer_name', 'extracted_invoice_date', 'extracted_total_amount', 'formatted_ocr_dump'),
            'description': 'Extracted data from the uploaded invoice (populated automatically after upload)'
        }),
    )

    def has_file(self, obj):
        """Display whether the invoice has a file attached."""
        return bool(obj.invoice_file)
    has_file.boolean = True
    has_file.short_description = 'File Uploaded'

    def ocr_status(self, obj):
        """Display the OCR processing status."""
        if not obj.ocr_dump:
            return format_html('<span style="color: gray;">No data</span>')

        # Check for error status
        if obj.ocr_dump.get('status') == 'error':
            return format_html('<span style="color: red;">✗ Error</span>')

        # If we have extracted data, consider it successful
        if obj.ocr_dump.get('customer_name') or obj.ocr_dump.get('invoice_number'):
            return format_html('<span style="color: green;">✓ Processed</span>')

        return format_html('<span style="color: orange;">⚠ Processing</span>')
    ocr_status.short_description = 'OCR Status'

    def formatted_ocr_dump(self, obj):
        """Display formatted JSON of the OCR dump."""
        if not obj.ocr_dump:
            return "No OCR data yet. Upload a file to trigger processing."

        formatted_json = json.dumps(obj.ocr_dump, indent=2)
        return format_html('<pre style="background: #f5f5f5; padding: 10px; border-radius: 5px;">{}</pre>', formatted_json)
    formatted_ocr_dump.short_description = 'Extracted Data (JSON)'
