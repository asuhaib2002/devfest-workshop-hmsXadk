import os
import json
from pathlib import Path
from typing import Dict, Any
from google.adk.agents.llm_agent import Agent
from google import genai

# Load environment variables from .env file
env_path = Path(__file__).parent / '.env'
if env_path.exists():
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ.setdefault(key.strip(), value.strip())

# Configure Gemini API
client = genai.Client(api_key=os.getenv('GOOGLE_API_KEY'))


def process_invoice_file(file_path: str) -> Dict[str, Any]:
    """
    Processes an invoice file (PDF or image) using Gemini vision API to extract structured data.

    Args:
        file_path: Absolute path to the invoice file

    Returns:
        Dictionary containing extracted invoice data in JSON format
    """
    try:
        # Check if file exists
        if not os.path.exists(file_path):
            return {
                "status": "error",
                "message": f"File not found: {file_path}",
                "data": {}
            }

        # Read the file content
        with open(file_path, 'rb') as f:
            file_content = f.read()

        # Determine MIME type based on file extension
        file_ext = os.path.splitext(file_path)[1].lower()
        mime_type_map = {
            '.pdf': 'application/pdf',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
        }
        mime_type = mime_type_map.get(file_ext, 'application/octet-stream')

        # Prompt for extracting invoice data
        prompt = """
        Analyze this invoice and extract all relevant information in a structured JSON format.

        Extract the following information if available:
        - invoice_number: The invoice number or ID
        - invoice_date: The date the invoice was issued
        - due_date: Payment due date
        - customer_name: Name of the customer/patient
        - customer_address: Customer's address
        - customer_phone: Customer's phone number
        - customer_email: Customer's email
        - hospital_name: Name of the hospital/clinic
        - hospital_address: Hospital's address
        - hospital_phone: Hospital's phone number
        - line_items: Array of items/services with:
          - description: Service or item description
          - quantity: Quantity
          - unit_price: Price per unit
          - total: Total price for this line item
        - subtotal: Subtotal amount
        - tax: Tax amount
        - tax_rate: Tax rate percentage
        - discount: Discount amount
        - grand_total: Final total amount
        - amount_currency: Currency code (e.g., USD, EUR)
        - payment_method: Payment method if specified
        - notes: Any additional notes or terms

        Return ONLY a valid JSON object with the extracted data. If a field is not found, use null.
        Ensure all monetary values are numbers (not strings).
        """

        # Generate content with the vision model using google-genai client
        response = client.models.generate_content(
            model='gemini-2.0-flash-exp',
            contents=[
                prompt,
                {
                    'inline_data': {
                        'mime_type': mime_type,
                        'data': file_content
                    }
                }
            ]
        )

        # Parse the response to extract JSON
        response_text = response.text.strip()

        # Try to extract JSON from the response
        # Sometimes the model wraps it in markdown code blocks
        if response_text.startswith('```json'):
            response_text = response_text[7:]  # Remove ```json
        if response_text.startswith('```'):
            response_text = response_text[3:]  # Remove ```
        if response_text.endswith('```'):
            response_text = response_text[:-3]  # Remove closing ```

        response_text = response_text.strip()

        # Parse JSON
        extracted_data = json.loads(response_text)

        return {
            "status": "success",
            "message": "Invoice processed successfully",
            "data": extracted_data
        }

    except json.JSONDecodeError as e:
        return {
            "status": "error",
            "message": f"Failed to parse JSON from model response: {str(e)}",
            "raw_response": response_text if 'response_text' in locals() else None,
            "data": {}
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Error processing invoice: {str(e)}",
            "data": {}
        }


# Create the invoice processing agent
root_agent = Agent(
    model='gemini-2.0-flash-exp',
    name='invoice_processor_agent',
    description="Processes invoice files (PDF or images) and extracts structured data using OCR and AI.",
    instruction="""You are an intelligent invoice processing assistant. Your task is to:
    1. Accept invoice files (PDF or image formats)
    2. Extract all relevant information from the invoice using OCR
    3. Return structured JSON data with extracted fields

    Use the 'process_invoice_file' tool to process invoices. The tool will handle OCR and data extraction automatically.
    Always return complete and accurate information from the invoice.""",
    tools=[process_invoice_file],
)
