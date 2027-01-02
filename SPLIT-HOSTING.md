# DARWIN public deployment

This branch separates the public site from the private worker. Keep the Render
service on main. No model policy, benchmark or production records are changed.

## Public API

Use the repository root on Vercel Hobby with the Django preset. Set the
production Git branch to deploy/darwin-public. Expose Vercel system variables
or set DARWIN_API_HOST to the exact production hostname without a scheme.
Do not attach a database, inference key, workspace key or worker. The Django
entry point loads only backend.public_settings and backend.public_urls.

GET /healthz returns the service and, when available, the Git commit.
POST /run accepts release or source with limits 64, 128 or 256. The per-process
throttle is local to each instance. Each call scores bundled examples without
third-party inference. The private /api routes are absent.

## Frontend

Use Amplify Gen 3 Basic, static hosting only, on the same branch. Set the
public build variable DARWIN_PUBLIC_API to the exact HTTPS production origin
from Vercel (no trailing slash). The build reads amplify.jsonc. The only
published directory is ui/dist. Do not add any secrets to this build.

After Amplify assigns its stable URL, set DARWIN_UI_ORIGIN on the Vercel
production project to that exact HTTPS origin, with no path or trailing slash.
Redeploy the same API revision. Until configured, experiments return 403.
Previews have no access. The browser never forwards cookies or keys to /run.

Check the site in a clean browser. Open Model runs and inspect recorded data
without a login. Run both tasks from Experiments and check each adds a fresh
result to history. Confirm that an unrelated origin cannot submit a run and
that /api/health returns 404. Verify the recordings still load if the API is
unavailable. Do not switch the submission link until these checks pass.

## Private workspace and rollback

The separate private link opens the existing Render workspace. Persistent
Gemini jobs still depend on its worker and PostgreSQL. No jobs are launched
by the static site. A serverless request cannot replace the polling worker.
The previous public demo remains available at https://darwin-agent-lab.onrender.com/.
If the new service is unavailable, use that deployment without changing its data.

## Local verification

Run the public tests separately from the normal private Django suite.

    python -m pip install -r requirements.txt
    python manage.py check --settings=backend.public_settings
    python -B -m unittest test_public_api test_hosted darwin evolve workbench test_lab
    npm ci --prefix ui --include=dev
    npm test --prefix ui
    npm run build --prefix ui
    DARWIN_PUBLIC_API=https://example.vercel.app node tools/amplify.mjs

The example origin is for local build tests only.

## Live check

From the repository root, run Python 3.12 with no keys. The optional revision
check below pins the API to the January 2 build. Replace the SHA after a new
deployment or omit the flag to inspect the current build.

    python3 -B tools/check_public.py --revision b308b54a06433e396ba27852b70e557e43f625ad

This downloads the public page and its bundles, checks the six recordings,
verifies the API identity, tests browser preflight and rejects unexpected
access from another origin. It expects the private health route to be absent
and runs release and source once each with a budget of 64. Counts in the JSON
are deterministic evaluations. No Qwen or Gemini inference is requested.
A failure exits nonzero. If it fails, check the affected service before
retrying. The command does not test browser rendering or guarantee uptime.

## Evidence API release check

Keep Judge Mode on its bundled report during rollout. Before promotion, verify the preview revision at /healthz and compare GET /evidence/v1 with the bundled JSON. Check HEAD and verify that only the configured Amplify origin gets the CORS header. Run both public tasks and confirm all recordings remain available. Record first and subsequent request timings separately.

If verification fails, retain the current public deployment. After a rollout, restore the previous Vercel deployment and repeat the public task checks. The bundled UI can continue independently.
