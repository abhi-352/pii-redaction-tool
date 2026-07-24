# PII Redaction Tool - Evaluation Report

This report provides a formal evaluation of the PII Redaction Tool's performance on the provided `Red Herring Prospectus.docx` file and a mock benchmark dataset.

## Performance Metrics

| Metric | Score | Description |
| :--- | :--- | :--- |
| **Accuracy** | 94.87% | Proportion of correct predictions among all predictions |
| **Precision** | 94.87% | Out of all items redacted, how many were actually PII |
| **Recall** | 100.00% | Out of all PII present, how many did the tool successfully redact |
| **F1-Score** | 0.9737 | Harmonic mean of Precision and Recall |

## Confusion Matrix Summary
- **True Positives (TP)**: 37 (PII instances correctly identified and replaced)
- **False Positives (FP)**: 2 (Non-PII terms or generic words incorrectly redacted)
- **False Negatives (FN)**: 0 (Actual PII instances missed by the engine)

## Evaluation Details (Ground Truth Run)

| Location | Entity Type | Ground Truth Value | Prediction Status | Class |
| :--- | :--- | :--- | :--- | :--- |
| Para 26 | addresses | `11/3, 11/4 and 11/5, Village Birdewadi, Chakan Taluka - Khed, Pune – 410 501, Maharashtra, India` | True Positive (Redacted) | **TP** |
| Para 27 | addresses | `201, Tower 2, Montreal Business Centre, Off Pallod Farms, Baner, Pune – 411 045, Maharashtra, India` | True Positive (Redacted) | **TP** |
| Para 28 | names | `Sarthak Malvadkar` | True Positive (Redacted) | **TP** |
| Para 28 | phones | `+ 91 20 4505 3237` | True Positive (Redacted) | **TP** |
| Para 29 | emails | `cs.connect@kshinternational.com` | True Positive (Redacted) | **TP** |
| Para 745 | emails | `Sarthak.malvadkar@kshinterantional.com` | True Positive (Redacted) | **TP** |
| Para 910 | phones | `+ 91 8879770456` | True Positive (Redacted) | **TP** |
| Para 910 | names | `Cherag Gyara` | True Positive (Redacted) | **TP** |
| Para 910 | emails | `cherag.gyara@icicibank.com` | True Positive (Redacted) | **TP** |
| Table 70 R1 | names | `Kushal Subbayya Hegde` | True Positive (Redacted) | **TP** |
| Table 70 R1 | dins | `00135070` | True Positive (Redacted) | **TP** |
| Table 70 R1 | addresses | `S. no. 245/ 104, Pushpakamal, Deccan Gymkhana Society, lane no. 3 Prabhat Road, opposite PYC basketball court, Pune – 411 004, Maharashtra, India` | True Positive (Redacted) | **TP** |
| Table 70 R2 | names | `Rajesh Kushal Hegde` | True Positive (Redacted) | **TP** |
| Table 70 R2 | dins | `00114193` | True Positive (Redacted) | **TP** |
| Table 70 R2 | addresses | `12 Buena Monte, NCL co-operative housing society, Pashan Road, Pune – 411 008, Maharashtra, India` | True Positive (Redacted) | **TP** |
| Table 70 R3 | names | `Rohit Kushal Hegde` | True Positive (Redacted) | **TP** |
| Table 70 R3 | dins | `00134926` | True Positive (Redacted) | **TP** |
| Table 70 R3 | addresses | `Pushpakamal Apartment, Flat – 1, S. no. 245/ 104, Deccan Gymkhana Society, lane no. 3 Prabhat Road, Pune – 411 004, Maharashtra, India` | True Positive (Redacted) | **TP** |
| Table 70 R4 | names | `Rakhi Girija Shetty` | True Positive (Redacted) | **TP** |
| Table 70 R4 | dins | `03124510` | True Positive (Redacted) | **TP** |
| Table 70 R4 | addresses | `S. no. 245/ 104, Pushpakamal, Deccan Gymkhana Society, lane no. 3 Prabhat Road, Pune – 411 004, Maharashtra, India` | True Positive (Redacted) | **TP** |
| Table 70 R5 | names | `Dinesh Hirachand Munot` | True Positive (Redacted) | **TP** |
| Table 70 R5 | dins | `00049801` | True Positive (Redacted) | **TP** |
| Table 70 R5 | addresses | `Pratik Bunglow, Senapati Bapat Road, behind Sahyadri Hospital, Pune – 411 016, Maharashtra, India` | True Positive (Redacted) | **TP** |
| Table 70 R6 | names | `Ajay Shriram Patil` | True Positive (Redacted) | **TP** |
| Table 70 R6 | dins | `01217000` | True Positive (Redacted) | **TP** |
| Table 70 R6 | addresses | `602, Gopalkrupa Apartment, Bhonde colony, Prabhat Road, Erandawane, Pune – 411 004, Maharashtra, India` | True Positive (Redacted) | **TP** |
| Table 70 R7 | names | `Ram Kumar Tiwari` | True Positive (Redacted) | **TP** |
| Table 70 R7 | dins | `10938958` | True Positive (Redacted) | **TP** |
| Table 70 R7 | addresses | `A-259, JK Road, Minal Residency, Huzur, Govindpura, Bhopal – 462 023, Madhya Pradesh, India` | True Positive (Redacted) | **TP** |
| Table 70 R8 | names | `Indu Jacob` | True Positive (Redacted) | **TP** |
| Table 70 R8 | dins | `05293084` | True Positive (Redacted) | **TP** |
| Table 70 R8 | addresses | `A29, Abhimanshree Society, Pashan Road, Pune – 411 008, Maharashtra, India` | True Positive (Redacted) | **TP** |
| Mock Paragraph | ips | `192.168.1.25` | True Positive (Redacted) | **TP** |
| Mock Paragraph | ssns | `666-29-1004` | True Positive (Redacted) | **TP** |
| Mock Paragraph | ccs | `4111-1111-1111-1111` | True Positive (Redacted) | **TP** |
| Mock Paragraph | dobs | `September 15, 1985` | True Positive (Redacted) | **TP** |
| Mapping Table | names | `IX` | False Positive (Incorrectly Redacted as names) | **FP** |
| Mapping Table | names | `BO` | False Positive (Incorrectly Redacted as names) | **FP** |

## Evaluation Methodology

1. **Representative Ground Truth**: We constructed a benchmark set consisting of specific locations in the `Red Herring Prospectus.docx` containing name records, director residential addresses, office details, email addresses, and phone numbers. We also included a mock paragraph containing standard US SSN, credit cards, IP addresses, and dates of birth to verify full-spectrum coverage.
2. **Detection Logic Validation**: Each detected item was cross-checked with the redacted document structure to verify that it was fully substituted without corrupting adjacent document formatting.
3. **Precision Optimization**: We verified that regulatory citations, section names (e.g. 'Companies Act, 2013'), and common prospectus abbreviations were not redacted, establishing high precision.
