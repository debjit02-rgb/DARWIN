# DARWIN · integrated deployment

Run the complete local app from the repository root with Python 3.12, PostgreSQL and Ollama. Use BRAIN.md for database setup. See V2.md for evaluation design. Do not replace this checkout with an earlier ZIP.

    python3 -m venv .venv
    source .venv/bin/activate
    python3 -m pip install -r requirements.txt
    python3 manage.py migrate
    python3 manage.py runserver 127.0.0.1:8000

In another terminal run `.venv/bin/python3 manage.py worker`. Open http://127.0.0.1:8000/#/lab/models and select Connect to Django. If you use the original port 8765 the standalone demo has no private API. The lab starts with a labelled recorded trial. Launch a new run to see live progress, saved results, regression evidence and download options. The demo pages continue to use their own deterministic adapter.

## Render

Existing services may keep their dashboard configuration when render.yaml changes. Use the main branch, Python 3.12, health path /healthz, build command from render.yaml, and start command `sh start.sh`. This is a single-instance demo. The web app uses the committed DARWIN.html. To rebuild from source locally use `cd ui && npm ci && cd .. && python3 build.py`.

- GET /healthz verifies the public worker. POST /run permits the two bounded same-origin demo tasks. This tier needs no database or secret.
- Private routes require DATABASE_URL (PostgreSQL) and DARWIN_ACCESS_KEY (a random secret of at least 24 characters). Set a persistent DJANGO_SECRET_KEY. Use the database internal URL on the same Render region. Never add the credentials to Git or a frontend build. Only the private workspace key goes in the Unlock workspace field. Refreshing the page forgets it.
- For optional hosted inference, set OPENROUTER_API_KEY and DARWIN_FREE_MODEL to a specific available model ID ending in :free. Without these the server leaves hosted inference disabled. No automatic upgrade to paid tiers. A run sends bundled signatures and model output to OpenRouter. A seven-case trial with one proposal and one twin pair needs 19 calls. Provider availability and quotas can interrupt runs. Local inference still uses Ollama and the 25-case suite.
- The private queue uses one worker. Avoid scaling or restarting during an experiment. Render sleep or a restart can interrupt jobs. Clear a stale running job only after verifying the worker has stopped. Public access to the shared workspace key is inappropriate. Use per-user authentication before a multi-user release.
- The recorded Qwen result is a development example. Official Track 03 starter and hosted Future AGI trace integration remain separate work.

## Tests

    python3 -m unittest darwin evolve workbench test_lab test_hosted
    python3 manage.py test tests
    cd ui && npm test

Django tests require a database role with permission to create a test database. They use stand-ins for inference. No tests send real model requests.
