# DARWIN

**Would you ship a model that fixes ten calls and breaks one?**

DARWIN helps engineering teams catch regressions before replacing a working agent. It changes a policy, runs paired checks and shows which previously correct behaviors were lost. In our internal Python study the candidate rose from 6 to 15 correct answers out of 18. It still failed the release gate.

[Open DARWIN](https://darwin-agent-lab.amplify.app/) · [See the evidence](https://darwin-agent-lab.amplify.app/#/lab/models) · [Run the public lab](https://darwin-agent-lab.amplify.app/#/lab/experiments) · [Study and ablations](BENCHMARK.md) · [Download source](https://github.com/debjit02-rgb/DARWIN/archive/refs/heads/main.zip)

Future AGI Hacks · PS02 Engineering at enterprise scale · Track 03 Beat Our Agent · Debjit Modak

**Competition status** — Internal evaluation only. We still need the organizer's starter, practice cases and scoring contract to compare against its agent. [Requirements and gaps](COMPLIANCE.md)

## Try it in 30 seconds

1. Open **Model runs** without a key. Qwen2.5 scored 3/7 on reserved functions after starting at zero.
2. Inspect the failed twin. The revised signature requires another keyword, yet the answer stays the same. Switch to Development to see the regression.
3. Expand **Which change helped?** to compare the two single-removal runs. Open **Evaluation record** to save the study.
4. For a live run without inference costs, open **Experiments**, select synthetic approvals and run exact match. Inspect the lineage and champion. This demonstration uses a separate deterministic policy search.

Amplify serves the recordings. Vercel runs the two public tasks. Only the separate private workspace depends on Render, which may sleep. [Check the public deployment](SPLIT-HOSTING.md#live-check).

[Later V7 screening](https://github.com/debjit02-rgb/DARWIN/blob/36231d44a62b6112679862ddf046325804cb940b/docs/evaluation-v7/SCREEN.md) used a separate dataset. V7 fixed three development cases and lost two against V5. On validation it fixed none and lost one. We rejected V7 before opening the private set. [Track 03 intake](integration/track03/README.md) covers the organizer materials.

Opening the packaged DARWIN.html locally gives access to recordings without a service. A private key is needed for the hosted model queue and encrypted recovery downloads.

## Architecture

```mermaid
flowchart TD
  UI[Amplify React laboratory] --> Demo[Vercel bounded public search]
  UI --> Replay[Recorded evidence]
  UI -->|Separate private link| Gate[Render authentication and CSRF]
  Gate --> Queue[(PostgreSQL)]
  Queue --> Worker[Django worker]
  Worker --> Provider[Gemini or local Ollama]
  Provider --> Audit[Regression and twin audit]
  Audit --> Queue
  Study[Paired Qwen study] --> Eval[Future AGI Equals and local trace]
  Eval --> Replay
```

## Quick start on an Apple Silicon Mac

Install Python 3.12 with Homebrew if needed. Extract the source and run these commands from its root.

    brew install python@3.12
    python3.12 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python workbench.py

Open [localhost](http://127.0.0.1:8765/). For the persisted model workspace, start PostgreSQL and open Ollama with an installed supported Qwen model. If you already have a PostgreSQL role and database, use those details instead of creating a new database.

    brew install postgresql@16
    brew services start postgresql@16
    export PATH="$(brew --prefix postgresql@16)/bin:$PATH"
    export PGUSER="$(whoami)" PGDATABASE=darwin PGHOST=127.0.0.1
    createdb darwin
    python manage.py migrate
    python manage.py runserver 127.0.0.1:8000

In a second terminal activate the same environment, export the same PG variables and run **python manage.py worker**. Open [the local workspace](http://127.0.0.1:8000/#/lab/models) and select Connect. Do not expose local development servers to the internet. Node 22.18+ is needed only to rebuild or test the interface.

    python -m unittest darwin evolve workbench test_lab test_hosted
    python manage.py test tests
    (cd ui && npm ci && npm test)
    python build.py

## Engineering notes

- React, TypeScript and Vite compile to a self-contained HTML bundle. Gunicorn serves the public application, same-origin deterministic runs and Django API. No frontend build contains provider credentials.
- Live worker proposals accept only guidance and a boolean verification setting. PostgreSQL stores runs and per-case outcomes. Previously ineffective proposals inform later runs on the same suite, scorer, deployment type and model. The separate research runner explores a small set of instructions and structured output settings.
- **Hallucination handling.** DARWIN compares model output with trusted labels, tracks extra and missing arguments, tests controlled edits and flags regressions. The model never supplies its own answer key. A failed release check prevents runnable agent export. Checks cover only tested cases. A policy JSON is an inspection artifact and does not certify safety.
- [Operations and recovery](DEPLOY.md) · [Technical limitations and method](BENCHMARK.md) · [Demo script, pitch and questions](JUDGES.md) · [Release tracker](HANDOFF.md)

## Application screenshots

Earlier captures of the original interface. Current study results are available in the interactive replay.

[Desktop](screenshots/DARWIN-Desktop.jpg) · [Mobile](screenshots/DARWIN-Mobile.jpg) · [Laboratory](screenshots/DARWIN-Laboratory.jpg) · [Orbit](screenshots/DARWIN-Orbit.jpg)

## Inspect a breaking change

Open **Model runs → Can a Python checker catch the mistake?** to explore the internal model-versus-tool experiment and the direct calls affected by a proposed signature change. Run the static check locally with `python3 -m backend.contracts SYMBOL before.py after.py callers.py`. It does not import the target. Verify the results before relying on them, particularly where local names can be shadowed. [Evidence and reproduction](BENCHMARK.md) · [Recovery and intake](DEPLOY.md) · [Recording and questions](JUDGES.md)

[Open the contract checker screenshot](screenshots/Contract-study.jpg). Three local Qwen3 seeds exposed a concrete limit. The checker alone matched every corrected output. The original 7B candidate remains blocked.
