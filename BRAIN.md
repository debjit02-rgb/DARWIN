**Read V2.md first.** This file documents the v1 setup. Current status and test results are in V2.md.

# DARWIN · Django and PostgreSQL checkpoint · 31 December 2026

Read this before the previous handoff. The original workbench and earlier CLI remain available. This checkpoint adds the LLM experiment engine, API, database, worker, test suite and a frontend integration kit. The ZIP is the source for this update. Do not assume that GitHub contains these additions.

## First live run on macOS

Use Python 3.12. Unzip, enter the DARWIN folder and open the Ollama app. Run the following from that folder.

```sh
ollama list
python3 -m backend.local --out ../darwin-first.json
```

No API key, Django or database is needed for this direct path. It chooses qwen3:8b if installed, then qwen2.5:7b-instruct. If neither is installed, use `ollama pull qwen3:8b`. For an explicit model use `--model qwen2.5:7b-instruct`. The trial allows 51 local calls. Use `--rounds 3 --budget 96` for a longer search with two-parent proposals. Always choose a new report filename. Direct reports are not inserted into PostgreSQL.

## Django service

Use a running local PostgreSQL 17 instance and your own local development role with permission to create a database. On a Mac with Homebrew and no existing PostgreSQL installation, one option is:

```sh
brew install postgresql@17
brew services start postgresql@17
export PATH="$(brew --prefix postgresql@17)/bin:$PATH"
createdb darwin
```

Skip database creation if it already exists. Django reads PGHOST (default 127.0.0.1), PGPORT (5432), PGUSER (current OS user), PGPASSWORD and PGDATABASE (darwin). For a custom installation, set the same values for server, migrations and worker. Keep database secrets outside the repo.

```sh
python3 -m venv ../darwin-django
source ../darwin-django/bin/activate
python3 -m pip install -r requirements-backend.txt
python3 manage.py migrate
python3 manage.py test tests
python3 -m unittest darwin evolve workbench
python3 manage.py runserver 127.0.0.1:8000
```

Tests create and drop an isolated test database and need CREATEDB. Open a second terminal in the DARWIN folder.

```sh
source ../darwin-django/bin/activate
python3 manage.py worker
```

Open http://127.0.0.1:8000/api/health to check installed models. The web frontend will be developed separately. Use integration/FRONTEND.md and integration/darwin-client.mjs. The existing python3 workbench.py at port 8765 remains a separate deterministic demonstration. It does not use the new Django endpoints.

For the optional Future AGI local Equals scorer install agent-learning-kit==0.3.9 in the worker environment. Use exact for the first trial. No hosted tracing is enabled. This development server is local-only and unauthenticated. Do not deploy it publicly as is.

## Current boundaries and tests

- Actual local Ollama client with model allowlist. Input consists of Python signatures, no credentials or repository upload. Generation is limited to guidance and a boolean silent verification instruction. No generated code is executed. The model proposes prompts, an exact scorer compares answers, and the core checks regressions.
- The 18 development and 7 reserved signatures are a public engineering exercise. This is not the official competition starter. Invalid and duplicate proposals consume a call and are logged. A baseline can legitimately win. Selection is frozen before reserved evaluation. A reserved regression should block manual release. Repeated inspection makes this a diagnostic suite.
- The worker uses PostgreSQL row locking. Progress is polled. A killed worker can leave a running row unfinished. No hosted authentication, automatic retry or independent champion binary yet. The download is a prompt policy only.
- Tested Python 3.12, PostgreSQL 17.12, Django 5.2.20. 15 older and 9 new tests passed. The browser client completed a run against Django, a local PostgreSQL server and a simulated HTTP Ollama service. Real Qwen inference remains unverified. Do not present fixtures as model performance.
- The frontend account owns frontend/ only. Keep its changes separate from backend/, tests/, manage.py and integration/. The approved database is PostgreSQL. The approved framework is Django. Do not expose credentials in any frontend environment variables.

## Resume in the next account

Continue from this ZIP and first read BRAIN.md, integration/FRONTEND.md and START-HERE.md. Compare with GitHub before merging. Preserve parallel frontend edits. Run the tests and obtain the first local Qwen report. Confirm the official Track 03 starter and practice suite separately from workspace access. Reproduce its unmodified baseline, adapt its allowed contract, add redacted tracing and repeat comparisons, then package a standalone improved agent. Do not resubmit registration or the access form. Do not claim official scores without official evaluation.
