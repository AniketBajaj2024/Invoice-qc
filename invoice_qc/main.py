import shutil
import os
from fastapi import FastAPI, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from typing import List, Dict, Any
from invoice_qc.extractor import extract_invoice_data
from invoice_qc.validator import validate_invoice

app = FastAPI(title="Invoice QC Service")

# 1. API Endpoints
@app.get("/health")
def health_check():
    return {"status": "ok", "service": "invoice-qc"}

@app.post("/process-pdf")
async def process_pdf_endpoint(file: UploadFile = File(...)):
    """
    Receives a PDF file, saves it temporarily, extracts data,
    validates it, and cleans up.
    """
    temp_filename = f"temp_{file.filename}"
    
    try:
        # Save uploaded file to disk temporarily
        with open(temp_filename, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Run Extraction
        extracted_data = extract_invoice_data(temp_filename)
        
        # Run Validation
        validation_result = validate_invoice(extracted_data)
        
        return {
            "filename": file.filename,
            "extracted": extracted_data,
            "validation": validation_result
        }
        
    except Exception as e:
        return {"error": str(e), "is_valid": False}
        
    finally:
        # Cleanup: Delete the temp file
        if os.path.exists(temp_filename):
            os.remove(temp_filename)

# 2. Serve the Frontend (Static Files)
# We will create this 'static' folder in the next step
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def read_index():
    return FileResponse('static/index.html')