# Invoice Extraction & Quality Control Service

**Author:** Aniket Bajaj

## 1\. Overview

This project is a modular **Invoice Quality Control (QC) System** designed to automate the processing of B2B invoices. It reads unstructured PDF invoices (specifically German formats), extracts structured financial data, and applies strict validation rules to ensure data integrity.

The logic is exposed via three interfaces:

1.  **Web Console:** A user-friendly frontend for manual upload and immediate visual feedback.
2.  **REST API:** A FastAPI service for integration with external systems.
3.  **CLI Tool:** A command-line interface for batch processing folders of documents.

## 2\. Schema & Validation Design

I designed a schema to capture critical financial data and validation rules to catch common OCR or billing errors.

### 2.1. Data Fields

  * **Header Info:** `invoice_number`, `invoice_date`, `seller_name`, `buyer_name`, `currency`.
  * **Totals:** `total_net_amount`, `total_tax_amount`, `total_gross_amount`.
  * **Line Items:** A list of items containing `description`, `quantity`, `unit_price`, and `line_total`.

### 2.2. Validation Rules (Quality Control)

The system enforces the following rules using **Pydantic**:

  * **Completeness:** Critical fields (`invoice_number`, `invoice_date`) must not be empty.
  * **Business Logic (Math Check):**
      * `Net Amount + Tax Amount` must equal `Gross Amount` (tolerance: ±0.05).
      * `Unit Price × Quantity` must equal `Line Total` (verified dynamically during extraction).
  * **Anomaly Detection:** Totals cannot be negative.

## 3\. Architecture

The project follows a modular microservice structure:

```text
invoice-qc-service/
├── invoice_qc/
│   ├── extractor.py    # Logic: PDF parsing, Regex, Table extraction (pdfplumber)
│   ├── validator.py    # Logic: Pydantic models & business rules
│   ├── cli.py          # Interface: Command-line entry point
│   └── main.py         # Interface: FastAPI backend & file upload handling
├── static/
│   └── index.html      # Frontend: Simple JS/HTML UI
├── pdfs/               # Sample PDF inputs
├── requirements.txt    # Python dependencies
└── README.md           # Documentation
```

### Key Technical Decisions

  * **Hybrid Extraction Strategy:** The system first attempts to identify structured tables. If that fails (or for messy layouts), it falls back to a text-based line scanning algorithm to identify prices and descriptions.
  * **German Localization:** Custom parsing logic was written to handle German number formats (e.g., `1.234,56`) and date formats (`DD.MM.YYYY`).
  * **Math-Guided Parsing:** To solve issues where unit prices were missing or ambiguous, the extractor uses the known Total and Quantity to mathematically verify and locate the correct Unit Price in the text.

## 4\. Setup & Installation

### Prerequisites

  * Python 3.8+

### Installation Steps

1.  **Clone the repository:**

    ```bash
    git clone https://github.com/[your-username]/invoice-qc-service-[your-name].git
    cd invoice-qc-service
    ```

2.  **Create and activate virtual environment:**

    ```bash
    # Windows
    python -m venv venv
    .\venv\Scripts\activate
3.  **Install dependencies:**

    ```bash
    pip install pdfplumber pydantic fastapi uvicorn python-multipart
    ```

## 5\. Usage

### A. Web Console (Recommended Demo)

This launches the fullstack application.

1.  Start the server:
    ```bash
    python -m uvicorn invoice_qc.main:app --reload
    ```
2.  Open your browser to: **[http://127.0.0.1:8000](http://127.0.0.1:8000)**
3.  Upload a PDF (e.g., `sample_pdf_5.pdf`) to see the extraction and validation results.

### B. Command Line Interface (CLI)

Useful for batch processing a folder of PDFs.

```bash
# Extract and Validate all PDFs in the 'pdfs' folder
python -m invoice_qc.cli full-run --pdf-dir pdfs --report validation_report.json
```

### C. API Documentation

The API documentation (Swagger UI) is automatically generated.

1.  Start the server (same as above).
2.  Visit: **[http://127.0.0.1:8000/docs](https://www.google.com/search?q=http://127.0.0.1:8000/docs)**

