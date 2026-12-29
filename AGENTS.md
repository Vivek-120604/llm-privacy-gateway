# Privacy gateway
Use Python 3.12. Run from the repository root.
~~~sh
uv venv --python 3.12
source .venv/bin/activate
uv pip install -r requirements.txt -r requirements-eval.txt -r requirements-redis.txt
ruff check .
pytest -v
python eval/generate_dataset.py
python eval/benchmark.py
uvicorn app.main:app --no-access-log
~~~
Keep the dataset synthetic. Never print requests, identifiers, secrets or exception bodies.
Fail closed on detector and state errors. Test the upstream boundary with a spy.
Change policy patterns in YAML. Rerun evaluation after changes and inspect exact span errors.

External evaluation is separate from synthetic tuning. Never tune on either HF test split.
Run python -m spacy download en_core_web_sm then python eval/eval_real_datasets.py --dataset all --limit 500.
Keep the Vercel runtime lean. Do not include evaluation dependencies or datasets.
