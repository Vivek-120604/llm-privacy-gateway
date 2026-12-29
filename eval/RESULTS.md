## Verified synthetic evaluation

Python 3.12.13 · arm64 · regex detector · memory vault · mock echo.
Exact type and start/end offsets. Serial TestClient round trips include ASGI, validation, detection, vault, audit formatting, mock and restoration. Nearest-rank latency excludes network, provider inference and log I/O. No warm-up discarded.

| Policy | Entity | TP | FP | FN | Recall | Precision | F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| EU-GDPR | EMAIL | 20 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| EU-GDPR | IBAN | 20 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| EU-GDPR | IP | 20 | 3 | 0 | 100.00% | 86.96% | 93.02% |
| EU-GDPR | PHONE | 20 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| EU-GDPR | VAT | 20 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| IN-DPDP | AADHAAR | 59 | 10 | 0 | 100.00% | 85.51% | 92.19% |
| IN-DPDP | BANK | 57 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| IN-DPDP | EMAIL | 56 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| IN-DPDP | IFSC | 56 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| IN-DPDP | PAN | 57 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| IN-DPDP | PHONE | 57 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| IN-DPDP | UPI | 58 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| US-HIPAA | DOB | 20 | 3 | 0 | 100.00% | 86.96% | 93.02% |
| US-HIPAA | EMAIL | 20 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| US-HIPAA | MRN | 20 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| US-HIPAA | PHONE | 20 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| US-HIPAA | SSN | 20 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| All | Micro | 600 | 16 | 0 | 100.00% | 97.40% | 98.68% |

| Policy | Messages | p50 ms | p95 ms |
|---|---:|---:|---:|
| IN-DPDP | 300 | 2.203 | 4.645 |
| US-HIPAA | 75 | 2.237 | 3.654 |
| EU-GDPR | 75 | 2.157 | 3.843 |
| All | 450 | 2.211 | 4.295 |

### Resume bullet

- Built a FastAPI privacy gateway for 3 regional policies and measured 100.00% micro recall, 97.40% precision and 98.68% F1 across 450 synthetic messages, with 4.295 ms p95 local latency using regex detection and a mock upstream.

### False positives

- Row 6, IN-DPDP / AADHAAR · 543212346789
- Row 44, IN-DPDP / AADHAAR · 543212346789
- Row 60, IN-DPDP / AADHAAR · 543212346789
- Row 77, IN-DPDP / AADHAAR · 543212346789
- Row 92, IN-DPDP / AADHAAR · 543212346789
- Row 159, US-HIPAA / DOB · 2024-06-01
- Row 185, IN-DPDP / AADHAAR · 543212346789
- Row 260, IN-DPDP / AADHAAR · 543212346789
- Row 270, EU-GDPR / IP · 1.2.3.4
- Row 285, US-HIPAA / DOB · 2024-06-01
- Row 287, IN-DPDP / AADHAAR · 543212346789
- Row 312, IN-DPDP / AADHAAR · 543212346789
- Row 333, EU-GDPR / IP · 1.2.3.4
- Row 396, IN-DPDP / AADHAAR · 543212346789
- Row 419, EU-GDPR / IP · 1.2.3.4
- Row 446, US-HIPAA / DOB · 2024-06-01

### False negatives

None observed.
