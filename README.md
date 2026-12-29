# Multi-Region LLM Privacy Gateway (`US-HIPAA` · `UK/EU-GDPR` · `IN-DPDP`)

A FastAPI reverse proxy for OpenAI-compatible, non-streaming text chat. The gateway replaces detected personal data with reversible tokens before forwarding a prompt. It restores only tokens issued for that request.

[Run locally](#quickstart) or [deploy to Vercel](#one-click-vercel-demo) to compare the original prompt, masked provider input and restored reply.

- **Fail-closed routing.** Detection errors, timeouts and pre-forwarding vault failures return `HTTP 503` without calling the provider.
- **Zero-PII audit logs.** The gateway logs policy, entity type, action, latency and timestamp. Tests check for raw entity values in application and audit logs.
- **One-call erasure.** A single DELETE removes the subject’s mappings, consent record and local history together.

For supported requests, use the gateway as a drop-in proxy by changing the base URL and adding the required headers. OpenAI, Claude and Gemini require an OpenAI-compatible Chat Completions endpoint or adapter. Live interoperability is unverified. The UK/EU heading refers to the shared `EU-GDPR` header value. There is no separate UK pack.

## Held-out results on 1,000 documents

**Micro F1 for supported entity categories** compares the hybrid gateway and default Microsoft Presidio on the same labels and documents. IndicPIIDetX supplied 500 documents. Both European and US policies used the same 500 Nemotron-PII documents.

| Policy | Test source | Gateway F1 | Presidio F1 |
|---|---|---:|---:|
| IN-DPDP | IndicPIIDetX | **77.83%** | 48.59% |
| EU-GDPR | Nemotron-PII | **71.37%** | 70.01% |
| US-HIPAA | Nemotron-PII | 56.27% | **63.57%** |

For each detector, sum true positives, predictions and gold counts over the policy’s supported labels. Micro F1 equals twice the true positives divided by the sum of predictions and gold counts. Matches require exact offsets and normalized labels. The European slice contains no labeled IBAN or VAT examples.

The [full held-out report](eval/REAL_BENCHMARK.md) also counts unsupported categories. Its all-label gateway F1 scores are 27.79% for India, 8.01% for Europe and 15.72% for the US. The [separate synthetic evaluation](eval/RESULTS.md) uses development fixtures.

## Architecture

~~~mermaid
flowchart TD
  A[Trusted application] --> B[Validate headers and chat schema]
  B --> C[Regional YAML rules and detector]
  C --> D[Tokenize every message]
  D --> E[(Redis or local memory)]
  E --> F[Regional provider or mock echo]
  F --> G[Check erasure generation and restore]
  G --> A
  C -->|Failure or deadline| H[503 without forwarding]
  D -.-> I[Metadata audit]
  J[DELETE user data] --> E
~~~

## Quickstart

Use Python 3.12. The default mock echoes the last message and needs no provider credentials.

~~~sh
uv venv --python 3.12
source .venv/bin/activate
uv pip install -r requirements.txt
uvicorn app.main:app --no-access-log
~~~

Open [the demo](http://127.0.0.1:8000/) or run these requests in another terminal.

~~~sh
curl -s localhost:8000/health
curl -s localhost:8000/v1/chat/completions \
  -H 'Content-Type: application/json' -H 'X-Region-Policy: IN-DPDP' \
  -H 'X-User-Id: demo' -H 'X-Consent-Purpose: support' \
  -d '{"model":"mock","messages":[{"role":"user","content":"mail demo@example.test pls"}]}'
curl -s localhost:8000/v1/audit/summary
curl -s -X DELETE localhost:8000/v1/users/demo/data
~~~

The echo returns the original email. The upstream receives <code>&lt;EMAIL_1&gt;</code>. Tests inspect that boundary. Text messages, temperature, max_tokens and stream=false are supported. Unknown fields, tools, other models and reserved input tokens are rejected.

## One-click Vercel demo

1. Publish the extracted project root (the folder containing vercel.json) to a public GitHub repository. The button assumes **Vivek-120604/llm-privacy-gateway**. If you use a different owner or name, change the repository URL in the button before publishing.
2. Select **Deploy with Vercel**, choose the account and confirm deployment. Alternatively, [import your Git repository](https://vercel.com/new) with the project root unchanged. Leave the build settings at defaults. No secrets are needed for the demo.
3. Open the deployment root and select **IN-DPDP Hinglish**, **EU-GDPR IBAN** or **US-HIPAA Medical**. Check the three stages and the exact-match indicator. The health endpoint should show regex and mock.

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https%3A%2F%2Fgithub.com%2FVivek-120604%2Fllm-privacy-gateway)

All routes use `app/main.py`. The demo runs fixed synthetic prompts through the detector and a mock echo. Memory and counters are ephemeral and instance-local. Keep live credentials and real personal data off the public demo.

## Held-out evaluation

Use a fresh Python 3.12 environment with network access. Run from the project root.

~~~sh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-eval.txt
python -m spacy download en_core_web_sm
python eval/eval_real_datasets.py --dataset all --limit 500
~~~

The script streams the test split in source order. Use **--dataset indic** or **--dataset nemotron** for one source. The limit applies separately to each source. These are external benchmarks with synthetic content. Preserve them as held-out data. Do not adjust recognizers, policies or thresholds based on these results.

| Source | Gateway policies | Evaluation |
|---|---|---|
| [IndicPIIDetX](https://huggingface.co/datasets/CobuildX-AI/IndicPIIDetX) | IN-DPDP | data/test.jsonl, 27 source labels |
| [Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII) | EU-GDPR and US-HIPAA | Same documents for both policies, 55+ source categories |

Each row goes to the gateway detector and the stock Presidio recognizer registry before the stream advances. The English spaCy model is en_core_web_sm. No custom gateway rules are registered with the baseline. With Presidio absent, the gateway falls back to regex and the report records baseline unavailability.

[REAL_BENCHMARK.md](eval/REAL_BENCHMARK.md) is replaced only after a complete run. It reports observed labels, exact typed character spans, micro totals, and detector-only p50/p95 milliseconds. Equivalent label names are normalized in the evaluator. Unsupported gold labels still count as misses. The false-positive rate is the share of PII-free documents with any prediction, including look-alikes. Empty denominators display N/A. Raw examples are never exported. The synthetic evaluation below measures full mock requests, so its latency is not directly comparable.

## Known Limitations & v2 Roadmap

- **Detection coverage.** A missed entity can reach the provider. A lightweight inline named entity recognition model is planned for v2 to detect person names and street addresses and improve US medical record number detection. Current MRN rules matched 4 of 50 labeled examples.
- **Agent tool-call resolver.** Planned for v2. The current request schema rejects tools and streaming.
- **Serverless demo.** Live Redis and real upstream keys are optional and unverified in demo mode. Vercel uses the lean regex runtime in `requirements.txt`. Full local Presidio and Hugging Face evaluation adds `requirements-eval.txt`. Live mode requires Redis and provider credentials.

## Operational controls

- YAML packs select custom Presidio PatternRecognizers. Regex matching on normalized punctuation supplements them. In mock mode only, a missing Presidio package selects regex at startup. Detection exceptions and timeouts block forwarding. A missed pattern can still reach the provider. Coverage is format-specific, including selected European IBAN, VAT and phone formats and IPv4. These policy names do not establish legal compliance.
- Use opaque user IDs. Each subject has one record holding the latest reversible mapping, declared purpose and bounded history of policy labels and counts. No prompts are retained. Redis writes use WATCH/MULTI and expire after an hour of inactivity. Local memory is single-process and lasts until deletion or restart. A single DEL or locked removal purges all three fields. Pending saves and restoration check the subject generation. Later requests with a new consent assertion start fresh. Provider copies, backups and other deployments are outside this operation.
- Audit events contain policy, entity type, action, timestamp and elapsed milliseconds. Summary counters are process-local. Disable access logs, request capture and body tracing throughout the ingress stack. A timeout stops forwarding but a detector thread may finish in the background.
- Live mode requires GATEWAY_MODE=live, GATEWAY_MODEL, a GATEWAY_KEY of at least 32 characters, REDIS_URL using rediss:// and Presidio. Send the gateway key as a bearer token. Set IN_DPDP_URL, EU_GDPR_URL and US_HIPAA_URL to full HTTPS chat endpoints and supply the corresponding IN_DPDP_KEY, EU_GDPR_KEY and US_HIPAA_KEY. Missing routes fail without provider fallback. Use a trusted service to authenticate users, enforce region and purpose, verify consent and authorize deletion. A shared service key alone cannot enforce those decisions.
- Regional provider selection is implemented. Physical deployment, residency, Redis encryption at rest, rate and request-size limits, provider retention and independent evaluation on representative held-out data remain deployment responsibilities. Restrict public mock usage to synthetic examples. The held-out evaluation exercised Presidio locally. It did not use live Redis or external providers.

## Reproduce the synthetic evaluation

~~~sh
uv pip install -r requirements.txt -r requirements-eval.txt -r requirements-redis.txt
ruff check .
pytest -v
python eval/generate_dataset.py
python eval/benchmark.py
~~~

With a disposable Redis service on localhost, run **python -m tests.integration** to exercise hybrid detection and erasure. CI includes this separate check. The benchmark rewrites the section below and [the detailed report](eval/RESULTS.md). Labels are inserted independently of detection. Tuning used this same synthetic corpus. Ambiguous order numbers, build versions and release dates illustrate overmasking. Scores do not predict real-world leakage.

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
