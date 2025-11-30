import os
import threading
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings
from .models import Invoice


def process_invoice_in_background(invoice_id, file_path):
    """
    Background task to process invoice OCR using the ADK agent.

    Args:
        invoice_id: ID of the Invoice instance
        file_path: Path to the uploaded invoice file
    """
    try:
        # Import here to avoid circular imports and ensure Django is ready
        from invoicing_agent.agent import process_invoice_file

        # Get absolute path to the file
        abs_file_path = os.path.join(settings.MEDIA_ROOT, file_path)

        # Process the invoice using the ADK agent
        result = process_invoice_file(abs_file_path)

        # Update the invoice with the OCR result
        from .models import Invoice
        invoice = Invoice.objects.get(id=invoice_id)
        invoice.ocr_dump = result.get('data')
        invoice.save(update_fields=['ocr_dump'])

        print(f"Successfully processed invoice {invoice_id}: {result.get('status')}")

    except Exception as e:
        print(f"Error processing invoice {invoice_id}: {str(e)}")
        # Update with error status
        try:
            from .models import Invoice
            invoice = Invoice.objects.get(id=invoice_id)
            invoice.ocr_dump = {
                "status": "error",
                "message": f"Background processing failed: {str(e)}",
                "data": {}
            }
            invoice.save(update_fields=['ocr_dump'])
        except Exception as save_error:
            print(f"Failed to save error status: {str(save_error)}")


@receiver(post_save, sender=Invoice)
def invoice_post_save(sender, instance, created, **kwargs):
    """
    Signal handler triggered after an Invoice is saved.
    If an invoice file is uploaded, process it in the background.

    Args:
        sender: The Invoice model class
        instance: The actual Invoice instance being saved
        created: Boolean indicating if this is a new instance
        **kwargs: Additional keyword arguments
    """
    # Only process if there's an invoice file and it hasn't been processed yet
    if instance.invoice_file and (not instance.ocr_dump or instance.ocr_dump == {}):
        print(f"Starting background OCR processing for invoice {instance.id}")

        # Start processing in a background thread
        thread = threading.Thread(
            target=process_invoice_in_background,
            args=(instance.id, instance.invoice_file.name)
        )
        thread.daemon = True
        thread.start()
