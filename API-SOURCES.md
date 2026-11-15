# Current publication decision — 2026-11-11

Artificial Analysis manual measurements and plan records have been removed from catalog.json and generated website data pending explicit redistribution permission. Historical notes below describe earlier work, not the current release. OpenRouter uses its documented model-list endpoint; a public endpoint is not a blanket redistribution license. Confirm catalog redistribution rights before public launch. Arena is distributed under CC BY 4.0 with source, license, revision and transformation attribution.

# API sources and verification

The default `python update_data.py` collects Arena benchmarks and OpenRouter metadata, then generates the complete `release/data.js`. Replace `docs/ai-tools/data.js` after deploying this version of the site once. No further HTML edits are needed.

OpenRouter: https://openrouter.ai/docs/api/api-reference/models/list-all-models-and-their-properties

The connector stores exact model IDs, context/output limits, modalities and input/output token prices. Prices are converted from USD/token to USD/million tokens. They are API prices, not consumer subscriptions. Missing or invalid values remain unknown. Metadata is not joined to Arena configurations by fuzzy matching and does not influence quality scores. Set `OPENROUTER_API_KEY` in the owner's environment if authentication is required; keys never enter the generated file.

Any API failure aborts publication and leaves the previous output intact. `--offline` rebuilds from saved snapshots without changing retrieval dates. `--benchmarks-only` explicitly skips API collection and keeps any existing metadata snapshot. Live full collection succeeded on 2026-11-06: five Arena subsets and 453 OpenRouter model records were published into the local release/data.js. Source retrieval timestamps are retained in the output. Saved API snapshots are validated on offline rebuilds too. Transient failures retry up to three times; authentication errors stop immediately. Tests cover the complete updater output, conversions, invalid snapshots and preservation of previous published output. This verifies local collection and generation, not deployment to the public website.

Additional sources researched, not integrated:

- Models.dev: https://models.dev/ exposes public model/provider catalogs, including context limits, modalities and prices. A live fetch also failed here; its schema and attribution requirements need validation before adding a second connector.
- Artificial Analysis: https://artificialanalysis.ai/data-api/docs offers model evaluation/performance data via an API key. No key was available, so no live collection or redistribution validation was performed. It could add independent performance evidence; deprecated or null indexes must not become zero scores.

The API panel filters image generation to models with image output. For text tasks it is a searchable specifications catalog, not a task-quality recommendation. Existing consumer-plan capability gaps remain explicitly unknown.

## Speed data (2026-11-09)
A compact, separately labeled table contains three manually reviewed Artificial Analysis API measurements. It preserves the full tested configuration, output tokens/second, time to first **answer** token in seconds, and source/review date. First-answer time is not time to first token and can include substantial reasoning. These measurements do not represent chat subscription speed, and are not joined to Arena by fuzzy names or included in quality scores. Gemini 3.6 Flash is marked Legacy because the source marks it deprecated.

The normal and offline updaters preserve performance_review from catalog.json, including its original review dates; they do not refresh these measurements. Live OpenRouter endpoint checks for GPT-6 Astra, Sonnet 5.5, Gemini 3.6 Flash and Sonar returned null speed/latency fields. Artificial Analysis documents median performance in its free API tier, but requires an API key: https://artificialanalysis.ai/data-api/docs . A speed API connector is not yet implemented. Consumer usage allowances remain in the sourced Usage limits row; API request limits are not used as substitutes.

Owner preference: no API-key dependency for speed data. Retain publicly reviewed measurements; do not request a key or enable the authenticated speed API.
