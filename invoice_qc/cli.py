import argparse
import json
import os
from pathlib import Path
from invoice_qc.extractor import extract_invoice_data
from invoice_qc.validator import validate_invoice

def run_extraction(pdf_dir, output_file):
    results = []
    pdf_path = Path(pdf_dir)
    print(f"📂 Scanning folder: {pdf_path.resolve()}")
    
    # Check if folder exists
    if not pdf_path.exists():
        print(f"❌ Error: Folder '{pdf_dir}' not found.")
        return

    files = list(pdf_path.glob("*.pdf"))
    if not files:
        print("⚠️ No PDF files found in this folder.")
        return

    for file in files:
        print(f"   -> Extracting {file.name}...")
        try:
            data = extract_invoice_data(str(file))
            results.append(data)
        except Exception as e:
            print(f"   ❌ Failed to extract {file.name}: {e}")

    with open(output_file, "w") as f:
        json.dump(results, f, indent=2)
    print(f"✅ Extraction complete. Saved {len(results)} invoices to {output_file}")

def run_validation(input_file, report_file):
    print(f"🔍 Validating data from {input_file}...")
    
    if not os.path.exists(input_file):
        print(f"❌ Error: Input file '{input_file}' not found.")
        return

    with open(input_file, "r") as f:
        invoices = json.load(f)

    report = {
        "summary": {"total_invoices": 0, "valid_invoices": 0, "invalid_invoices": 0},
        "details": []
    }

    for inv in invoices:
        # Run the validator logic
        res = validate_invoice(inv)
        report["details"].append(res)
        
        report["summary"]["total_invoices"] += 1
        if res["is_valid"]:
            report["summary"]["valid_invoices"] += 1
        else:
            report["summary"]["invalid_invoices"] += 1

    with open(report_file, "w") as f:
        json.dump(report, f, indent=2)
    
    # Print a nice summary to the console
    s = report["summary"]
    print("\n📊 --- Validation Summary ---")
    print(f"   Total:   {s['total_invoices']}")
    print(f"   Valid:   {s['valid_invoices']} ✅")
    print(f"   Invalid: {s['invalid_invoices']} ❌")
    print(f"✅ Detailed report saved to {report_file}")

def main():
    parser = argparse.ArgumentParser(description="Invoice QC Tool")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # 1. Command: extract
    # Usage: python -m invoice_qc.cli extract --pdf-dir pdfs --output data.json
    extract_parser = subparsers.add_parser("extract", help="Extract data from PDFs")
    extract_parser.add_argument("--pdf-dir", required=True, help="Folder containing PDFs")
    extract_parser.add_argument("--output", required=True, help="Output JSON file")

    # 2. Command: validate
    # Usage: python -m invoice_qc.cli validate --input data.json --report report.json
    validate_parser = subparsers.add_parser("validate", help="Validate extracted JSON")
    validate_parser.add_argument("--input", required=True, help="Input JSON file")
    validate_parser.add_argument("--report", required=True, help="Validation report file")

    # 3. Command: full-run
    # Usage: python -m invoice_qc.cli full-run --pdf-dir pdfs --report report.json
    full_parser = subparsers.add_parser("full-run", help="Extract and Validate in one go")
    full_parser.add_argument("--pdf-dir", required=True, help="Folder containing PDFs")
    full_parser.add_argument("--report", required=True, help="Final report file")

    args = parser.parse_args()

    if args.command == "extract":
        run_extraction(args.pdf_dir, args.output)
    elif args.command == "validate":
        run_validation(args.input, args.report)
    elif args.command == "full-run":
        temp_json = "temp_extracted.json"
        run_extraction(args.pdf_dir, temp_json)
        run_validation(temp_json, args.report)
        # Cleanup temp file
        if os.path.exists(temp_json):
            os.remove(temp_json)

if __name__ == "__main__":
    main()