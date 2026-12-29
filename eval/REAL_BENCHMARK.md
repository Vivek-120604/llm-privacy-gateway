# Held-out Hugging Face evaluation

First up to 500 test rows per dataset, in stream order. Gateway mode — hybrid.
Baseline uses unmodified Presidio recognizers and thresholds with English en_core_web_sm.
Both Nemotron policies use the same rows and share one baseline. Exact Unicode offsets and canonical label must match. All gold labels count, including unsupported types. N/A indicates an empty denominator.
PII-free flag rate counts negative documents with any prediction, including look-alikes. Uses pii_free when available, otherwise empty annotations. Detector-only wall time uses nearest ranks and excludes loading, network, tokenization and scoring.

## [CobuildX-AI/IndicPIIDetX](https://huggingface.co/datasets/CobuildX-AI/IndicPIIDetX)

### Gateway · IN-DPDP

500 documents · p50 0.378 ms · p95 0.842 ms · PII-free flag rate 13.64% (9/66)

| Entity | Gold | Predicted | TP | Recall | Precision | F1 |
|---|---:|---:|---:|---:|---:|---:|
| AADHAAR | 46 | 93 | 34 | 73.91% | 36.56% | 48.92% |
| ADDRESS | 62 | 0 | 0 | 0.00% | N/A | 0.00% |
| AMOUNT | 190 | 0 | 0 | 0.00% | N/A | 0.00% |
| BANK_ACCOUNT | 116 | 14 | 10 | 8.62% | 71.43% | 15.38% |
| CUSTOMER_ID | 111 | 0 | 0 | 0.00% | N/A | 0.00% |
| DATE | 126 | 0 | 0 | 0.00% | N/A | 0.00% |
| DOB | 38 | 0 | 0 | 0.00% | N/A | 0.00% |
| DRIVERS_LICENSE | 4 | 0 | 0 | 0.00% | N/A | 0.00% |
| EMAIL | 34 | 34 | 31 | 91.18% | 91.18% | 91.18% |
| EMPLOYEE_ID | 14 | 0 | 0 | 0.00% | N/A | 0.00% |
| IFSC | 66 | 69 | 66 | 100.00% | 95.65% | 97.78% |
| IP | 31 | 0 | 0 | 0.00% | N/A | 0.00% |
| NATIONAL_ID | 7 | 0 | 0 | 0.00% | N/A | 0.00% |
| PAN | 59 | 59 | 59 | 100.00% | 100.00% | 100.00% |
| PASSPORT | 3 | 0 | 0 | 0.00% | N/A | 0.00% |
| PATIENT_ID | 6 | 0 | 0 | 0.00% | N/A | 0.00% |
| PAYMENT_CARD | 50 | 0 | 0 | 0.00% | N/A | 0.00% |
| PERSON | 1065 | 0 | 0 | 0.00% | N/A | 0.00% |
| PHONE | 139 | 131 | 119 | 85.61% | 90.84% | 88.15% |
| PII | 0 | 2 | 0 | N/A | 0.00% | 0.00% |
| RATION_CARD | 3 | 0 | 0 | 0.00% | N/A | 0.00% |
| SECRET | 54 | 0 | 0 | 0.00% | N/A | 0.00% |
| TAX_ID | 8 | 0 | 0 | 0.00% | N/A | 0.00% |
| UPI_ID | 77 | 78 | 76 | 98.70% | 97.44% | 98.06% |
| URL | 21 | 0 | 0 | 0.00% | N/A | 0.00% |
| USERNAME | 24 | 0 | 0 | 0.00% | N/A | 0.00% |
| VEHICLE_REG | 6 | 0 | 0 | 0.00% | N/A | 0.00% |
| VOTER_ID | 3 | 0 | 0 | 0.00% | N/A | 0.00% |
| Micro | 2363 | 480 | 395 | 16.72% | 82.29% | 27.79% |

### Presidio · default recognizers

500 documents · p50 15.676 ms · p95 38.976 ms · PII-free flag rate 93.94% (62/66)

| Entity | Gold | Predicted | TP | Recall | Precision | F1 |
|---|---:|---:|---:|---:|---:|---:|
| AADHAAR | 46 | 0 | 0 | 0.00% | N/A | 0.00% |
| ADDRESS | 62 | 0 | 0 | 0.00% | N/A | 0.00% |
| AMOUNT | 190 | 0 | 0 | 0.00% | N/A | 0.00% |
| BANK_ACCOUNT | 116 | 254 | 80 | 68.97% | 31.50% | 43.24% |
| CUSTOMER_ID | 111 | 0 | 0 | 0.00% | N/A | 0.00% |
| DATE | 126 | 0 | 0 | 0.00% | N/A | 0.00% |
| DATE_TIME | 0 | 870 | 0 | N/A | 0.00% | 0.00% |
| DOB | 38 | 0 | 0 | 0.00% | N/A | 0.00% |
| DRIVERS_LICENSE | 4 | 0 | 0 | 0.00% | N/A | 0.00% |
| EMAIL | 34 | 31 | 31 | 91.18% | 100.00% | 95.38% |
| EMPLOYEE_ID | 14 | 0 | 0 | 0.00% | N/A | 0.00% |
| IFSC | 66 | 0 | 0 | 0.00% | N/A | 0.00% |
| IP | 31 | 31 | 26 | 83.87% | 83.87% | 83.87% |
| LOCATION | 0 | 221 | 0 | N/A | 0.00% | 0.00% |
| MEDICAL_LICENSE | 0 | 15 | 0 | N/A | 0.00% | 0.00% |
| NATIONAL_ID | 7 | 0 | 0 | 0.00% | N/A | 0.00% |
| NRP | 0 | 124 | 0 | N/A | 0.00% | 0.00% |
| ORGANIZATION | 0 | 843 | 0 | N/A | 0.00% | 0.00% |
| PAN | 59 | 0 | 0 | 0.00% | N/A | 0.00% |
| PASSPORT | 3 | 0 | 0 | 0.00% | N/A | 0.00% |
| PATIENT_ID | 6 | 0 | 0 | 0.00% | N/A | 0.00% |
| PAYMENT_CARD | 50 | 25 | 20 | 40.00% | 80.00% | 53.33% |
| PERSON | 1065 | 1077 | 381 | 35.77% | 35.38% | 35.57% |
| PHONE | 139 | 207 | 139 | 100.00% | 67.15% | 80.35% |
| RATION_CARD | 3 | 0 | 0 | 0.00% | N/A | 0.00% |
| SECRET | 54 | 0 | 0 | 0.00% | N/A | 0.00% |
| SSN | 0 | 20 | 0 | N/A | 0.00% | 0.00% |
| TAX_ID | 8 | 0 | 0 | 0.00% | N/A | 0.00% |
| UK_NHS | 0 | 14 | 0 | N/A | 0.00% | 0.00% |
| UPI_ID | 77 | 0 | 0 | 0.00% | N/A | 0.00% |
| URL | 21 | 88 | 8 | 38.10% | 9.09% | 14.68% |
| USERNAME | 24 | 0 | 0 | 0.00% | N/A | 0.00% |
| US_DRIVER_LICENSE | 0 | 392 | 0 | N/A | 0.00% | 0.00% |
| US_ITIN | 0 | 1 | 0 | N/A | 0.00% | 0.00% |
| US_PASSPORT | 0 | 19 | 0 | N/A | 0.00% | 0.00% |
| VEHICLE_REG | 6 | 0 | 0 | 0.00% | N/A | 0.00% |
| VOTER_ID | 3 | 0 | 0 | 0.00% | N/A | 0.00% |
| Micro | 2363 | 4232 | 685 | 28.99% | 16.19% | 20.77% |

## [nvidia/Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII)

### Gateway · EU-GDPR

500 documents · p50 0.265 ms · p95 0.659 ms · PII-free flag rate N/A (0/0)

| Entity | Gold | Predicted | TP | Recall | Precision | F1 |
|---|---:|---:|---:|---:|---:|---:|
| ACCOUNT_NUMBER | 96 | 0 | 0 | 0.00% | N/A | 0.00% |
| AGE | 55 | 0 | 0 | 0.00% | N/A | 0.00% |
| API_KEY | 9 | 0 | 0 | 0.00% | N/A | 0.00% |
| BANK_ROUTING_NUMBER | 61 | 0 | 0 | 0.00% | N/A | 0.00% |
| BIOMETRIC_IDENTIFIER | 47 | 0 | 0 | 0.00% | N/A | 0.00% |
| BLOOD_TYPE | 20 | 0 | 0 | 0.00% | N/A | 0.00% |
| CERTIFICATE_LICENSE_NUMBER | 40 | 0 | 0 | 0.00% | N/A | 0.00% |
| CITY | 82 | 0 | 0 | 0.00% | N/A | 0.00% |
| COMPANY_NAME | 253 | 0 | 0 | 0.00% | N/A | 0.00% |
| COORDINATE | 44 | 0 | 0 | 0.00% | N/A | 0.00% |
| COUNTRY | 105 | 0 | 0 | 0.00% | N/A | 0.00% |
| COUNTY | 82 | 0 | 0 | 0.00% | N/A | 0.00% |
| CREDIT_DEBIT_CARD | 76 | 0 | 0 | 0.00% | N/A | 0.00% |
| CUSTOMER_ID | 79 | 0 | 0 | 0.00% | N/A | 0.00% |
| CVV | 31 | 0 | 0 | 0.00% | N/A | 0.00% |
| DATE | 382 | 0 | 0 | 0.00% | N/A | 0.00% |
| DATE_TIME | 46 | 0 | 0 | 0.00% | N/A | 0.00% |
| DEVICE_IDENTIFIER | 9 | 0 | 0 | 0.00% | N/A | 0.00% |
| DOB | 65 | 0 | 0 | 0.00% | N/A | 0.00% |
| EDUCATION_LEVEL | 69 | 0 | 0 | 0.00% | N/A | 0.00% |
| EMAIL | 174 | 172 | 172 | 98.85% | 100.00% | 99.42% |
| EMPLOYEE_ID | 30 | 0 | 0 | 0.00% | N/A | 0.00% |
| EMPLOYMENT_STATUS | 44 | 0 | 0 | 0.00% | N/A | 0.00% |
| FAX_NUMBER | 30 | 0 | 0 | 0.00% | N/A | 0.00% |
| FIRST_NAME | 410 | 0 | 0 | 0.00% | N/A | 0.00% |
| GENDER | 45 | 0 | 0 | 0.00% | N/A | 0.00% |
| HEALTH_PLAN_BENEFICIARY_NUMBER | 45 | 0 | 0 | 0.00% | N/A | 0.00% |
| HTTP_COOKIE | 25 | 0 | 0 | 0.00% | N/A | 0.00% |
| IP | 0 | 35 | 0 | N/A | 0.00% | 0.00% |
| IPV4 | 17 | 0 | 0 | 0.00% | N/A | 0.00% |
| IPV6 | 12 | 0 | 0 | 0.00% | N/A | 0.00% |
| LANGUAGE | 31 | 0 | 0 | 0.00% | N/A | 0.00% |
| LAST_NAME | 249 | 0 | 0 | 0.00% | N/A | 0.00% |
| LICENSE_PLATE | 19 | 0 | 0 | 0.00% | N/A | 0.00% |
| MAC_ADDRESS | 24 | 0 | 0 | 0.00% | N/A | 0.00% |
| MRN | 50 | 0 | 0 | 0.00% | N/A | 0.00% |
| OCCUPATION | 220 | 0 | 0 | 0.00% | N/A | 0.00% |
| PASSWORD | 37 | 0 | 0 | 0.00% | N/A | 0.00% |
| PHONE | 101 | 0 | 0 | 0.00% | N/A | 0.00% |
| PIN | 34 | 0 | 0 | 0.00% | N/A | 0.00% |
| POLITICAL_VIEW | 31 | 0 | 0 | 0.00% | N/A | 0.00% |
| POSTCODE | 29 | 0 | 0 | 0.00% | N/A | 0.00% |
| RACE_ETHNICITY | 64 | 0 | 0 | 0.00% | N/A | 0.00% |
| RELIGIOUS_BELIEF | 35 | 0 | 0 | 0.00% | N/A | 0.00% |
| SEXUALITY | 17 | 0 | 0 | 0.00% | N/A | 0.00% |
| SSN | 56 | 0 | 0 | 0.00% | N/A | 0.00% |
| STATE | 91 | 0 | 0 | 0.00% | N/A | 0.00% |
| STREET_ADDRESS | 95 | 0 | 0 | 0.00% | N/A | 0.00% |
| SWIFT_BIC | 25 | 0 | 0 | 0.00% | N/A | 0.00% |
| TAX_ID | 5 | 0 | 0 | 0.00% | N/A | 0.00% |
| TIME | 124 | 0 | 0 | 0.00% | N/A | 0.00% |
| UNIQUE_ID | 6 | 0 | 0 | 0.00% | N/A | 0.00% |
| URL | 165 | 0 | 0 | 0.00% | N/A | 0.00% |
| USER_NAME | 72 | 0 | 0 | 0.00% | N/A | 0.00% |
| VEHICLE_IDENTIFIER | 23 | 0 | 0 | 0.00% | N/A | 0.00% |
| Micro | 4086 | 207 | 172 | 4.21% | 83.09% | 8.01% |

### Gateway · US-HIPAA

500 documents · p50 0.328 ms · p95 0.930 ms · PII-free flag rate N/A (0/0)

| Entity | Gold | Predicted | TP | Recall | Precision | F1 |
|---|---:|---:|---:|---:|---:|---:|
| ACCOUNT_NUMBER | 96 | 0 | 0 | 0.00% | N/A | 0.00% |
| AGE | 55 | 0 | 0 | 0.00% | N/A | 0.00% |
| API_KEY | 9 | 0 | 0 | 0.00% | N/A | 0.00% |
| BANK_ROUTING_NUMBER | 61 | 0 | 0 | 0.00% | N/A | 0.00% |
| BIOMETRIC_IDENTIFIER | 47 | 0 | 0 | 0.00% | N/A | 0.00% |
| BLOOD_TYPE | 20 | 0 | 0 | 0.00% | N/A | 0.00% |
| CERTIFICATE_LICENSE_NUMBER | 40 | 0 | 0 | 0.00% | N/A | 0.00% |
| CITY | 82 | 0 | 0 | 0.00% | N/A | 0.00% |
| COMPANY_NAME | 253 | 0 | 0 | 0.00% | N/A | 0.00% |
| COORDINATE | 44 | 0 | 0 | 0.00% | N/A | 0.00% |
| COUNTRY | 105 | 0 | 0 | 0.00% | N/A | 0.00% |
| COUNTY | 82 | 0 | 0 | 0.00% | N/A | 0.00% |
| CREDIT_DEBIT_CARD | 76 | 0 | 0 | 0.00% | N/A | 0.00% |
| CUSTOMER_ID | 79 | 0 | 0 | 0.00% | N/A | 0.00% |
| CVV | 31 | 0 | 0 | 0.00% | N/A | 0.00% |
| DATE | 382 | 0 | 0 | 0.00% | N/A | 0.00% |
| DATE_TIME | 46 | 0 | 0 | 0.00% | N/A | 0.00% |
| DEVICE_IDENTIFIER | 9 | 0 | 0 | 0.00% | N/A | 0.00% |
| DOB | 65 | 416 | 65 | 100.00% | 15.62% | 27.03% |
| EDUCATION_LEVEL | 69 | 0 | 0 | 0.00% | N/A | 0.00% |
| EMAIL | 174 | 172 | 172 | 98.85% | 100.00% | 99.42% |
| EMPLOYEE_ID | 30 | 0 | 0 | 0.00% | N/A | 0.00% |
| EMPLOYMENT_STATUS | 44 | 0 | 0 | 0.00% | N/A | 0.00% |
| FAX_NUMBER | 30 | 0 | 0 | 0.00% | N/A | 0.00% |
| FIRST_NAME | 410 | 0 | 0 | 0.00% | N/A | 0.00% |
| GENDER | 45 | 0 | 0 | 0.00% | N/A | 0.00% |
| HEALTH_PLAN_BENEFICIARY_NUMBER | 45 | 0 | 0 | 0.00% | N/A | 0.00% |
| HTTP_COOKIE | 25 | 0 | 0 | 0.00% | N/A | 0.00% |
| IPV4 | 17 | 0 | 0 | 0.00% | N/A | 0.00% |
| IPV6 | 12 | 0 | 0 | 0.00% | N/A | 0.00% |
| LANGUAGE | 31 | 0 | 0 | 0.00% | N/A | 0.00% |
| LAST_NAME | 249 | 0 | 0 | 0.00% | N/A | 0.00% |
| LICENSE_PLATE | 19 | 0 | 0 | 0.00% | N/A | 0.00% |
| MAC_ADDRESS | 24 | 0 | 0 | 0.00% | N/A | 0.00% |
| MRN | 50 | 4 | 4 | 8.00% | 100.00% | 14.81% |
| OCCUPATION | 220 | 0 | 0 | 0.00% | N/A | 0.00% |
| PASSWORD | 37 | 0 | 0 | 0.00% | N/A | 0.00% |
| PHONE | 101 | 210 | 100 | 99.01% | 47.62% | 64.31% |
| PIN | 34 | 0 | 0 | 0.00% | N/A | 0.00% |
| POLITICAL_VIEW | 31 | 0 | 0 | 0.00% | N/A | 0.00% |
| POSTCODE | 29 | 0 | 0 | 0.00% | N/A | 0.00% |
| RACE_ETHNICITY | 64 | 0 | 0 | 0.00% | N/A | 0.00% |
| RELIGIOUS_BELIEF | 35 | 0 | 0 | 0.00% | N/A | 0.00% |
| SEXUALITY | 17 | 0 | 0 | 0.00% | N/A | 0.00% |
| SSN | 56 | 163 | 56 | 100.00% | 34.36% | 51.14% |
| STATE | 91 | 0 | 0 | 0.00% | N/A | 0.00% |
| STREET_ADDRESS | 95 | 0 | 0 | 0.00% | N/A | 0.00% |
| SWIFT_BIC | 25 | 0 | 0 | 0.00% | N/A | 0.00% |
| TAX_ID | 5 | 0 | 0 | 0.00% | N/A | 0.00% |
| TIME | 124 | 0 | 0 | 0.00% | N/A | 0.00% |
| UNIQUE_ID | 6 | 0 | 0 | 0.00% | N/A | 0.00% |
| URL | 165 | 0 | 0 | 0.00% | N/A | 0.00% |
| USER_NAME | 72 | 0 | 0 | 0.00% | N/A | 0.00% |
| VEHICLE_IDENTIFIER | 23 | 0 | 0 | 0.00% | N/A | 0.00% |
| Micro | 4086 | 965 | 397 | 9.72% | 41.14% | 15.72% |

### Presidio · default recognizers

500 documents · p50 24.697 ms · p95 62.858 ms · PII-free flag rate N/A (0/0)

| Entity | Gold | Predicted | TP | Recall | Precision | F1 |
|---|---:|---:|---:|---:|---:|---:|
| ACCOUNT_NUMBER | 96 | 0 | 0 | 0.00% | N/A | 0.00% |
| AGE | 55 | 0 | 0 | 0.00% | N/A | 0.00% |
| API_KEY | 9 | 0 | 0 | 0.00% | N/A | 0.00% |
| BANK_ACCOUNT | 0 | 242 | 0 | N/A | 0.00% | 0.00% |
| BANK_ROUTING_NUMBER | 61 | 0 | 0 | 0.00% | N/A | 0.00% |
| BIOMETRIC_IDENTIFIER | 47 | 0 | 0 | 0.00% | N/A | 0.00% |
| BLOOD_TYPE | 20 | 0 | 0 | 0.00% | N/A | 0.00% |
| CERTIFICATE_LICENSE_NUMBER | 40 | 0 | 0 | 0.00% | N/A | 0.00% |
| CITY | 82 | 0 | 0 | 0.00% | N/A | 0.00% |
| COMPANY_NAME | 253 | 0 | 0 | 0.00% | N/A | 0.00% |
| COORDINATE | 44 | 0 | 0 | 0.00% | N/A | 0.00% |
| COUNTRY | 105 | 0 | 0 | 0.00% | N/A | 0.00% |
| COUNTY | 82 | 0 | 0 | 0.00% | N/A | 0.00% |
| CREDIT_DEBIT_CARD | 76 | 0 | 0 | 0.00% | N/A | 0.00% |
| CUSTOMER_ID | 79 | 0 | 0 | 0.00% | N/A | 0.00% |
| CVV | 31 | 0 | 0 | 0.00% | N/A | 0.00% |
| DATE | 382 | 0 | 0 | 0.00% | N/A | 0.00% |
| DATE_TIME | 46 | 1178 | 42 | 91.30% | 3.57% | 6.86% |
| DEVICE_IDENTIFIER | 9 | 0 | 0 | 0.00% | N/A | 0.00% |
| DOB | 65 | 0 | 0 | 0.00% | N/A | 0.00% |
| EDUCATION_LEVEL | 69 | 0 | 0 | 0.00% | N/A | 0.00% |
| EMAIL | 174 | 172 | 172 | 98.85% | 100.00% | 99.42% |
| EMPLOYEE_ID | 30 | 0 | 0 | 0.00% | N/A | 0.00% |
| EMPLOYMENT_STATUS | 44 | 0 | 0 | 0.00% | N/A | 0.00% |
| FAX_NUMBER | 30 | 0 | 0 | 0.00% | N/A | 0.00% |
| FIRST_NAME | 410 | 0 | 0 | 0.00% | N/A | 0.00% |
| GENDER | 45 | 0 | 0 | 0.00% | N/A | 0.00% |
| HEALTH_PLAN_BENEFICIARY_NUMBER | 45 | 0 | 0 | 0.00% | N/A | 0.00% |
| HTTP_COOKIE | 25 | 0 | 0 | 0.00% | N/A | 0.00% |
| IP | 0 | 47 | 0 | N/A | 0.00% | 0.00% |
| IPV4 | 17 | 0 | 0 | 0.00% | N/A | 0.00% |
| IPV6 | 12 | 0 | 0 | 0.00% | N/A | 0.00% |
| LANGUAGE | 31 | 0 | 0 | 0.00% | N/A | 0.00% |
| LAST_NAME | 249 | 0 | 0 | 0.00% | N/A | 0.00% |
| LICENSE_PLATE | 19 | 0 | 0 | 0.00% | N/A | 0.00% |
| LOCATION | 0 | 329 | 0 | N/A | 0.00% | 0.00% |
| MAC_ADDRESS | 24 | 0 | 0 | 0.00% | N/A | 0.00% |
| MEDICAL_LICENSE | 0 | 1 | 0 | N/A | 0.00% | 0.00% |
| MRN | 50 | 0 | 0 | 0.00% | N/A | 0.00% |
| NRP | 0 | 73 | 0 | N/A | 0.00% | 0.00% |
| OCCUPATION | 220 | 0 | 0 | 0.00% | N/A | 0.00% |
| ORGANIZATION | 0 | 778 | 0 | N/A | 0.00% | 0.00% |
| PASSWORD | 37 | 0 | 0 | 0.00% | N/A | 0.00% |
| PAYMENT_CARD | 0 | 11 | 0 | N/A | 0.00% | 0.00% |
| PERSON | 0 | 590 | 0 | N/A | 0.00% | 0.00% |
| PHONE | 101 | 283 | 100 | 99.01% | 35.34% | 52.08% |
| PIN | 34 | 0 | 0 | 0.00% | N/A | 0.00% |
| POLITICAL_VIEW | 31 | 0 | 0 | 0.00% | N/A | 0.00% |
| POSTCODE | 29 | 0 | 0 | 0.00% | N/A | 0.00% |
| RACE_ETHNICITY | 64 | 0 | 0 | 0.00% | N/A | 0.00% |
| RELIGIOUS_BELIEF | 35 | 0 | 0 | 0.00% | N/A | 0.00% |
| SEXUALITY | 17 | 0 | 0 | 0.00% | N/A | 0.00% |
| SSN | 56 | 131 | 56 | 100.00% | 42.75% | 59.89% |
| STATE | 91 | 0 | 0 | 0.00% | N/A | 0.00% |
| STREET_ADDRESS | 95 | 0 | 0 | 0.00% | N/A | 0.00% |
| SWIFT_BIC | 25 | 0 | 0 | 0.00% | N/A | 0.00% |
| TAX_ID | 5 | 0 | 0 | 0.00% | N/A | 0.00% |
| TIME | 124 | 0 | 0 | 0.00% | N/A | 0.00% |
| UK_NHS | 0 | 22 | 0 | N/A | 0.00% | 0.00% |
| UNIQUE_ID | 6 | 0 | 0 | 0.00% | N/A | 0.00% |
| URL | 165 | 373 | 54 | 32.73% | 14.48% | 20.07% |
| USER_NAME | 72 | 0 | 0 | 0.00% | N/A | 0.00% |
| US_DRIVER_LICENSE | 0 | 513 | 0 | N/A | 0.00% | 0.00% |
| US_ITIN | 0 | 2 | 0 | N/A | 0.00% | 0.00% |
| US_PASSPORT | 0 | 108 | 0 | N/A | 0.00% | 0.00% |
| VEHICLE_IDENTIFIER | 23 | 0 | 0 | 0.00% | N/A | 0.00% |
| Micro | 4086 | 4853 | 424 | 10.38% | 8.74% | 9.49% |
