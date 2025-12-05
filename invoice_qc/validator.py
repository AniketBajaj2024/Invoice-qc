from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional, List, Dict
import datetime

# --- 1. Define the Schema using Pydantic ---
class InvoiceSchema(BaseModel):
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None 
    seller_name: Optional[str] = None
    buyer_name: Optional[str] = None
    currency: str = "EUR"
    total_net_amount: float = 0.0
    total_tax_amount: float = 0.0
    total_gross_amount: float = 0.0
    
    # --- 2. Validation Rules ---

    # R1: Completeness - Invoice Number is mandatory
    @field_validator('invoice_number')
    @classmethod
    def check_invoice_number(cls, v):
        if not v or not v.strip():
            raise ValueError("missing_field: invoice_number")
        return v

    # R2: Completeness - Invoice Date is mandatory
    @field_validator('invoice_date')
    @classmethod
    def check_date_format(cls, v):
        if not v:
            raise ValueError("missing_field: invoice_date")
        try:
            datetime.datetime.strptime(v, '%Y-%m-%d')
        except ValueError:
            raise ValueError("format_error: invoice_date must be YYYY-MM-DD")
        return v

    # R5 & R7: Business Rules - Math Checks
    @model_validator(mode='after')
    def check_totals(self):
        # R7: Anomaly - No negative totals
        if self.total_gross_amount < 0:
            raise ValueError("anomaly: total_gross_amount is negative")

        # R5: Math - Net + Tax should approx equal Gross
        calculated_gross = self.total_net_amount + self.total_tax_amount
        diff = abs(calculated_gross - self.total_gross_amount)
        
        if diff > 0.05:
            raise ValueError(
                f"business_rule_failed: totals_mismatch "
                f"(Net {self.total_net_amount} + Tax {self.total_tax_amount} != Gross {self.total_gross_amount})"
            )
        return self

def validate_invoice(invoice_data: Dict) -> Dict:
    """
    Runs the validation and returns a structured result.
    """
    result = {
        "invoice_id": invoice_data.get("invoice_number", "UNKNOWN"),
        "is_valid": True,
        "errors": []
    }

    try:
        # This runs all the Pydantic checks defined above
        InvoiceSchema(**invoice_data)
    except Exception as e:
        result["is_valid"] = False
        # Pydantic errors come in a specific format, we extract them nicely
        if hasattr(e, 'errors'):
            for err in e.errors():
                msg = err.get('msg', 'Invalid value')
                if "Value error, " in msg:
                    msg = msg.replace("Value error, ", "")
                result["errors"].append(msg)
        else:
            result["errors"].append(str(e))
            
    return result