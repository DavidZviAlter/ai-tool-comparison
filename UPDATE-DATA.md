# Manual updates

Run from the repository root:

```sh
python -m pip install -r requirements.txt
python update_data.py
```

Review `release/data.js`, then replace `docs/data.js` with that complete file and commit it. GitHub Pages deploys from main, /docs. No API key is required. Failed collection preserves the previous release.

For a complete local rebuild, run `python build_web.py`. This reads saved snapshots and does not refresh their retrieval dates. Commit the updated source snapshots and docs together.

Product-plan access, subscription prices and usage limits remain manually reviewed. The original portfolio is a separate repository; this release does not change it.

## One-click update (Windows)

Double-click `update-data.bat`. It collects the latest Arena benchmarks and OpenRouter model data, builds `release/data.js`, and runs the update gate (`check_update.py`). When new models appear, it stops and lists them in `update-review.json` for review.

If a machine cannot reach Hugging Face or OpenRouter, save the data from a browser and run:

```sh
python import_snapshot.py --arena arena-rows.json --openrouter openrouter-models.json
python check_update.py data/arena-staging.prev.json data/arena-staging.json
python build_web.py
```

`import_snapshot.py` keeps the previous files as `data/*.prev.json` (not committed). After `build_web.py`, commit and push `docs/`. The portfolio reads the live data from this site, so it updates too.
