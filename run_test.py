import os
import json
from invoice_qc.extractor import extract_invoice_data

# 1. Define the path specifically
pdf_path = "pdfs/sample_pdf_1.pdf"

print(f"--- Debugging ---")
print(f"Looking for file at: {os.path.abspath(pdf_path)}")

# 2. Check if file exists
if not os.path.exists(pdf_path):
    print("❌ Error: File not found! Check the folder name and file name.")
else:
    print("✅ File found. Extracting...")
    
    # 3. Run extraction
    try:
        data = extract_invoice_data(pdf_path)
        print("\n--- Extraction Result ---")
        print(json.dumps(data, indent=2))
    except Exception as e:
        print(f"❌ Crash during extraction: {e}")