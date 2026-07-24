# Document PII Redactor - Assignment Submission

A Python-based PII Redaction and Anonymization tool built to automatically identify and redact personally identifiable information (PII) from Word documents (`.docx`), replacing detected values with consistent fake alternatives while preserving document formatting, tables, headers, and footers.

The project includes a command-line interface, a local evaluation framework, and a clean web-based dashboard for interactive file processing and metric audits.

---

## Quick Start

```bash
pip install -r requirements.txt

python app.py
```

Open:

http://localhost:8000

---

## 1. Project Overview

In data management and document sharing, preserving privacy is a critical compliance requirement. Redacting Personally Identifiable Information (PII) prevents accidental leaks of sensitive details such as residential addresses, national identification numbers, credit card details, and personal contact info. This is especially vital in financial filings, legal proceedings, and corporate prospectuses (like a Red Herring Prospectus).

The objective of this assignment is to develop an automated utility that parses unstructured text and structured tables within Word documents, identifies diverse categories of PII, and replaces them with realistic, localized fake data. A key requirement is maintaining **referential integrity**—ensuring that a specific original name or address consistently maps to the same anonymized value throughout the entire document—without corrupting the original typography, text styles, or layout hierarchy.

---

## 2. Features

* **DOCX Document Processing**: Reads and writes Word documents (`.docx`) using `python-docx`, covering paragraphs, table cells, headers, and footers.
* **PII Detection Pipeline**:
  * **Rule-based Regex Engines**: High-precision detection of structured formats: Emails, IP addresses, Credit Cards (validated via Luhn Checksum), Social Security Numbers (SSNs), Indian Permanent Account Numbers (PANs), Aadhaar Numbers, Director Identification Numbers (DINs), and Phone Numbers (including Indian landlines and split area codes).
  * **Named Entity Recognition (NER)**: Integrated `spaCy` pipelines to detect Name (`PERSON`), Organization (`ORG`), and Location (`GPE`/`LOC`) entities.
  * **Dynamic Table Seeding**: Pre-scans structural columns (e.g. Table 70) for headers matching "Name", "DIN", or "Address" to automatically build a seed list of key personnel, guaranteeing high recall on critical directory tables.
* **Consistent Fake Data Generation (`Faker`)**:
  * Substitutes original PII with realistic alternatives using `en_IN` (Indian) and `en_US` locales.
  * Preserves referential mapping: mapping a full name (e.g. `Kushal Hegde` -> `Aarav Sharma`) automatically maps its constituents (first/last names) and corresponding emails consistently across the document.
* **Format-Preserving Text Replacement**:
  * Substitutes text at the individual `Run` level inside Word documents to preserve bold, italic, font, and size formatting, including strings spanning across multiple run boundaries.
  * Utilizes a reverse-sorted span replacement algorithm to prevent character offset drift during redaction.
  * Groups adjacent address fragments into a single merged span, replacing the block with exactly one fake address.
* **Evaluation Framework**: Audits detection performance against labeled document benchmarks and synthetic test paragraphs, computing Precision, Recall, Accuracy, and F1-Score.
* **Web UI Dashboard**: FastAPI web server serving a clean light-mode dashboard supporting file upload, timeline processing animation, statistics grid, search bar for mappings, download routes, and interactive evaluation runner.

---

## 3. Project Architecture

```
Input DOCX
    ↓
PII Detection (Regex + spaCy NER + Table Seeding)
    ↓
Clean Mapping & Label Stripping (Prevents label leakage)
    ↓
Fake Data Generation (Faker Locale Mapping)
    ↓
Run-Level Replacement (Preserves text runs, fonts, and styles)
    ↓
Redacted DOCX
    ↓
Evaluation Report (Accuracy, Precision, Recall, F1 Audit)
```

---

## 4. Screenshots

### Dashboard

![Dashboard](screenshots/dashboard.png)

### Output

![Output](screenshots/output.png)

---

## 5. Technologies Used

* **Python 3.8+**
* **python-docx**: Office OpenXML document reading and run manipulation.
* **spaCy (en_core_web_sm)**: Natural language processing and named entity recognition.
* **Faker**: Synthetic data generation.
* **FastAPI & Uvicorn**: Lightweight backend api web server.
* **HTML5 / Vanilla CSS / Vanilla JavaScript**: Light-themed metrics dashboard.
* **Chart.js**: Client-side visualization of redaction stats.

---

## 6. Installation

### Prerequisites
* Python 3.8 or higher installed on your system.

### Steps
1. Clone the project repository:
   ```bash
   git clone https://github.com/<username>/pii-redaction-tool.git
   cd pii-redaction-tool
   ```
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   *Note: On the first run, the system will check for the spaCy model `en_core_web_sm` and automatically download it if it is missing.*

---

## 7. Running the Project

### Command-Line Redactor
To redact a Word document directly via the command line:
```bash
python redactor.py <input_docx_path> <output_docx_path>
```
Example:
```bash
python redactor.py "Red Herring Prospectus.docx" "Red Herring Prospectus_redacted.docx"
```

### Launch Web Dashboard UI
To start the FastAPI web dashboard locally:
```bash
python app.py
```
Open your browser and navigate to `http://localhost:8000`. You can upload the prospectus, process it, search the mapping data, run the evaluation audit, and download the redacted result.

### Execute Evaluation Framework
To run the automated precision/recall evaluation against labeled ground truth data:
```bash
python evaluate.py
```
This runs the audit and generates `evaluation_report.md` in the root workspace.

---

## 8. Evaluation Strategy

Performance is evaluated against **37 ground truth PII instances** compiled from the document (covering names, addresses, emails, phones, and DINs in paragraphs and Table 70) and a synthetic test paragraph representing SSNs, IPs, Credit Cards, and Dates of Birth.

### Formulas Used

* **Recall**: Out of all PII present in the ground truth, how many did the system redact?
  $$\text{Recall} = \frac{TP}{TP + FN}$$
* **Precision**: Out of all items redacted, how many were actually PII?
  $$\text{Precision} = \frac{TP}{TP + FP}$$
* **Accuracy**: The proportion of correct predictions among all evaluated items:
  $$\text{Accuracy} = \frac{TP}{TP + FP + FN}$$
* **F1-Score**: The harmonic mean of Precision and Recall:
  $$\text{F1-Score} = 2 \times \frac{\text{Precision} \times \text{Recall}}{\text{Precision} + \text{Recall}}$$

*Where:*
- **True Positives (TP)**: Actual PII correctly redacted.
- **False Positives (FP)**: Non-PII elements incorrectly redacted.
- **False Negatives (FN)**: Actual PII missed.

---

## 9. Technical Design Decisions

* **Deterministic Regex vs. ML NER**: Structured values like emails, credit cards, IPs, SSNs, and Aadhaar numbers follow rigid patterns. Regex is used because it provides deterministic, 100% precision and recall for these formats, outperforming ML models at a fraction of the compute cost.
* **spaCy for Contextual Entities**: Names, organizations, and location boundaries vary widely depending on surrounding text. spaCy's NLP models are used to identify these named entities.
* **Label-Stripping Parser**: The mappings engine checks and strips common prefix labels (e.g. `Registered Office:`, `Email:`) from candidate keys. This guarantees that labels remain untouched in the document runs while the pure PII substring is redacted.
* **Faker Locale Mapping**: Using `Faker` with `en_IN` and `en_US` locales ensures that redacted text reads naturally and preserves document readability, compared to block tags like `[REDACTED]`.
* **Reverse Span-based Replacement**: Modifying runs from back to front (reverse index order) prevents character index shifting during redaction, keeping alignments correct for preceding matches.
* **Adjacent Address Merging**: Rather than replacing parts of an address with separate fake addresses (which results in concatenated addresses), the engine groups address matches within 15 characters of each other into a single span and replaces it with exactly one fake address.

---

## 10. Known Limitations

* **Complex Address Boundaries**: If residential address fragments are separated by non-address sentences, they may be treated as independent addresses, resulting in multiple placeholders or partial original text retention.
* **spaCy NER Recognition Limits**: Generic company names without corporate suffixes (e.g. `Ltd.`, `LLP`) may be missed if they lack strong capitalized context.
* **Unusual Layout Hierarchies**: Highly complex Word objects, such as canvas drawings, non-inline shapes, or charts, are not manipulated by the run-level XML parser.

---

## 11. Future Improvements

* **PDF Document Support**: Extend the ingestion pipeline to parse, redact, and export PDF documents using libraries like PyMuPDF or pdfplumber.
* **OCR Integration**: Incorporate optical character recognition (e.g., Tesseract) to identify PII within scanned document images.
* **Transformer-based NER**: Add optional pipelines for HuggingFace transformer models (e.g., RoBERTa/DeBERTa) to handle complex entity boundaries in narrative text.
* **Multi-Language Support**: Extend tokenization and regex patterns to support multilingual document redaction.
* **Parallel Processing**: Utilize multi-threading or processing pools to speed up redaction on very large documents (1000+ pages).

---

## 12. Repository Structure

```
pii-redaction-tool/
│
├── app.py                     # FastAPI Web server
├── redactor.py                # Core PIIRedactor Engine
├── evaluate.py                # Evaluation & metric auditing framework
├── requirements.txt           # Python dependency specifications
├── README.md                  # Project documentation
├── evaluation_report.md       # Audit report output
├── .gitignore                 # Git ignore configuration
│
├── sample/                    # Sample documents
│   ├── sample_pii_test_document.docx          # Original test document with PII
│   └── redacted_sample_pii_test_document.docx # Output redacted document
│
├── screenshots/               # Repository screenshots
│   ├── dashboard.png          # Dashboard UI screenshot
│   └── output.png             # Redaction output screenshot
│
├── static/                    # Frontend static assets
│   ├── style.css              # Corporate blue/grey stylesheet
│   └── script.js              # Timeline handlers & Chart.js integration
│
└── templates/                 # UI HTML templates
    └── index.html             # Light-mode dashboard HTML
```

---

## 13. License

This project is submitted for assignment evaluation purposes only. All rights reserved.
