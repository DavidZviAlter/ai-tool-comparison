# Manual updates

Run from the repository root:

```sh
python -m pip install -r requirements.txt
python update_data.py
```

Review `release/data.js`, then replace `docs/data.js` with that complete file and commit it. GitHub Pages deploys from main, /docs. No API key is required. Failed collection preserves the previous release.

For a complete local rebuild, run `python build_web.py`. This reads saved snapshots and does not refresh their retrieval dates. Commit the updated source snapshots and docs together.

Product-plan access, subscription prices and usage limits remain manually reviewed. The original portfolio is a separate repository; this release does not change it.
