# What is the best AI tool for the job?

An independent educational comparison of exact AI model configurations and free/paid plan access.

## Website

Static HTML, CSS and JavaScript, without npm runtime dependencies. Publish from `main` and `/docs` in GitHub Pages. All tool assets use relative URLs for project-site hosting. Portfolio links point to the separate original portfolio.

## Development

```sh
python -m pip install -r requirements.txt
python build_web.py
python -m unittest discover -q
node --test test_models.cjs test_fit.cjs test_summary.cjs
```

See UPDATE-DATA.md for manual refresh instructions. Sources and attribution are included in the website and THIRD-PARTY-NOTICES.md.
