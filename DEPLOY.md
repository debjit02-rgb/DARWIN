# DARWIN · local and private deployment

Open the [public demo](https://darwin-agent-lab.amplify.app/). For deployment instructions see [Amplify and Vercel](SPLIT-HOSTING.md). Keep private keys and database credentials off both public services.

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
- For hosted inference use a Google AI Studio project with billing disabled. Set GEMINI_API_KEY in Render and DARWIN_GEMINI_FREE_TIER=confirmed only after checking the project is on the free tier. The app cannot check billing status itself. The only hosted model is gemini-3.1-flash-lite. A trial sends bundled signatures and model outputs to Google. Free tier data may be used for product improvement. A seven-case trial with one proposal and one twin pair needs 19 calls, spaced at least 13 seconds apart. Quotas can interrupt runs. Local inference uses Ollama and the 25-case suite.
- The private queue uses one worker. Avoid scaling or restarting during an experiment. Render sleep or a restart can interrupt jobs. Hosted trials with no progress for three minutes are marked failed on the next worker check. They are never automatically retried. Public access to the shared workspace key is inappropriate. Use per-user authentication before a multi-user release.
- The recorded Qwen result is a development example. Official Track 03 starter and hosted Future AGI trace integration remain separate work.

## Tests

    python3 -m unittest darwin evolve workbench test_lab test_hosted
    python3 manage.py test tests
    cd ui && npm test

Django tests require a database role with permission to create a test database. They use stand-ins for inference. No tests send real model requests.

## Backup and recovery

The current free database has a reported expiry of January 30, 2027. Verify this in Render and save a private copy well before expiry. No scheduled backup is assumed. Stop new submissions, wait for the queue to drain and use a trusted local machine with the database connection supplied privately in the environment. Never put a connection URL in the repo, a browser build or a command history.

    umask 077
    python manage.py snapshot save ../darwin-private.snapshot

The command locks both application tables briefly and refuses active jobs and existing output paths. It saves exact timestamps, histories, run IDs and results, with a SHA-256 checksum for accidental damage. It is not encrypted or authenticated. Keep it on encrypted storage, off Render, outside Git. Infrastructure settings and credentials require separate owner-managed recovery. This is an application backup only.

To rehearse, point the environment at a new, empty PostgreSQL database, check the destination, keep workers stopped, and use only a trusted owner archive.

    python manage.py migrate --noinput
    python manage.py snapshot load ../darwin-private.snapshot
    python manage.py check

Verify printed counts and the newest completed run in history. Loading refuses populated tables or pending jobs. Restore is atomic. Only after verification point the app at the restored database and start the worker. The recovery test runs with disposable data, never production credentials.

## Production review

Gunicorn serves one instance with four threads. Private requests require the bearer secret on Render, unsafe requests also require Django CSRF, and validation bounds model names, rounds, twin count, body size and budgets. Hosted submissions take a PostgreSQL advisory transaction lock, reject overlapping jobs and limit starts to four per ten minutes. The provider has a 90-second timeout, fixed destination, disabled redirects and a 13-second minimum interval. A 429 fails that job without an automatic retry. Retry progress reads safely before creating any new run. Worker crashes trigger delayed restart. Interrupted hosted rows expire after three minutes without progress. A sleeping service can only run this cleanup on waking. Connections close between iterations. /healthz covers public HTTP only. /api/health checks PostgreSQL after authentication. A shared workspace key is appropriate only for a private demo. There is no per-user identity, guaranteed uptime, or provider-side billing verification.

## External results

After checking data-use rights, normalize externally scored outputs into one JSON object per line with exactly four fields. Use strings for id and family, and booleans for passed and critical. Run python -m backend.benchmark reference.jsonl candidate.jsonl. This local interchange format rejects invalid, duplicate and mismatched records and reports losses, critical outcomes and source hashes. It does not implement an unknown organizer protocol. No model or submitted agent is executed by the importer.

## Owner recovery on the free service

Render confirmed that managed exports are disabled on the free plan. In **Model runs**, unlock the private workspace, open **Private backup** and choose **Download encrypted backup**. The export contains all experiment rows and case history. It requires the workspace bearer key and CSRF token, refuses active jobs and has no corresponding online import. Restore from trusted copies only. This is an application snapshot, not a complete PostgreSQL server backup.

Keep the random workspace key used at export in private credential storage, separate from the archive. A replacement key cannot decrypt a previous export. Never put a key on a command line. The snapshot uses authenticated Fernet encryption with a separate key derived via HKDF from the generated high-entropy workspace credential. Anyone with workspace access can export the workspace. Do not give that credential to judges.

Create an empty disposable PostgreSQL database and use a clean checkout. Unset DATABASE_URL and Render variables before pointing Django at it. For a local installation using peer authentication, run the following after activating the Python environment.

    createdb darwin_restore
    export PGDATABASE=darwin_restore PGHOST=/tmp
    python3 manage.py migrate
    python3 manage.py restore_private ~/Downloads/darwin.snapshot.fernet
    python3 manage.py check

Change PGHOST to your PostgreSQL socket directory or configured test server. The restore command prompts privately for the original workspace key. Check counts and timestamps before considering a migration. Never restore into production.

## External intake preflight

Keep all inputs outside the checkout. Run `python3 -m backend.intake /private/path`. The directory needs manifest.json with source and revision strings, an allowed list of top-level configuration keys taken from the rules and an artifacts object. Its entries are starter, practice, harness, rules, baseline_config, candidate_config, baseline_results and candidate_results. Each entry holds a relative file name in file and the SHA-256 hex digest in sha256. Archive directories first. Configs are JSON objects. Reports follow the normalized format above. See tests/test_intake.py for a small example.

This checks consistency against a supplied manifest. It cannot verify organizer authorship, inspect nested permissions or establish which agent produced the scores. Review provenance and permissions before running any external agent. Keep an untouched reference archive. This utility executes nothing and never marks a run official.
