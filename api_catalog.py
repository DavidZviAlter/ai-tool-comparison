"""OpenRouter API metadata; never infer consumer-plan entitlements or quality."""
import json
import math
import os
import time
from urllib.error import HTTPError, URLError
from datetime import datetime, timezone
from urllib.request import Request, urlopen

URL = 'https://openrouter.ai/api/v1/models'

def number(value, multiplier=1):
    if value is None or isinstance(value, bool):
        return None
    try:
        value = float(value) * multiplier
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) and value >= 0 else None

def normalize(raw):
    if not isinstance(raw, dict) or not isinstance(raw.get('data'), list):
        raise ValueError('OpenRouter schema changed')
    models, seen = [], set()
    for item in raw['data']:
        if not isinstance(item, dict):
            raise ValueError('Invalid OpenRouter model record')
        ident = item.get('id')
        if not isinstance(ident, str) or '/' not in ident or ident in seen:
            raise ValueError('Invalid or duplicate OpenRouter model ID')
        seen.add(ident)
        price = item.get('pricing') or {}
        architecture = item.get('architecture') or {}
        def modalities(key):
            value = architecture.get(key, [])
            if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
                raise ValueError('Invalid modalities')
            return value
        models.append(dict(id=ident, name=item.get('name') or ident,
            context_tokens=number(item.get('context_length')),
            output_tokens=number((item.get('top_provider') or {}).get('max_completion_tokens')),
            input_usd_per_million=number(price.get('prompt'), 1000000),
            output_usd_per_million=number(price.get('completion'), 1000000),
            input_modalities=modalities('input_modalities'), output_modalities=modalities('output_modalities')))
    if not models:
        raise ValueError('Empty OpenRouter catalog')
    return dict(source='OpenRouter', url=URL, retrieved_at=datetime.now(timezone.utc).isoformat(), models=models)

def validate_snapshot(snapshot):
    """Validate saved normalized data too, including offline rebuilds."""
    if not isinstance(snapshot, dict) or snapshot.get('source') != 'OpenRouter' or snapshot.get('url') != URL:
        raise ValueError('Invalid API snapshot source')
    try:
        retrieved = datetime.fromisoformat(snapshot['retrieved_at'])
        if retrieved.tzinfo is None or retrieved > datetime.now(timezone.utc):
            raise ValueError('Invalid API retrieval date')
    except (KeyError, TypeError):
        raise ValueError('Missing API retrieval date') from None
    models = snapshot.get('models')
    if not isinstance(models, list) or not models:
        raise ValueError('Empty API snapshot')
    seen = set()
    for model in models:
        if not isinstance(model, dict):
            raise ValueError('Invalid API model')
        ident = model.get('id')
        if not isinstance(ident, str) or '/' not in ident or ident in seen:
            raise ValueError('Invalid or duplicate API model ID')
        seen.add(ident)
        if not isinstance(model.get('name'), str) or not model['name'].strip():
            raise ValueError('Invalid API model name')
        for key in ('context_tokens', 'output_tokens', 'input_usd_per_million', 'output_usd_per_million'):
            value = model.get(key)
            if key not in model or (value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0)):
                raise ValueError('Invalid API numeric field: ' + key)
        for key in ('input_modalities', 'output_modalities'):
            value = model.get(key)
            if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
                raise ValueError('Invalid API modalities')
    return snapshot


def collect():
    headers = {'Accept':'application/json', 'User-Agent':'AIComp/1.0'}
    for attempt in range(3):
        try:
            with urlopen(Request(URL, headers=headers), timeout=30) as response:
                content = response.read(10*1024*1024+1)
            break
        except (URLError, TimeoutError, ConnectionError) as error:
            if isinstance(error, HTTPError) and error.code not in (408, 429, 500, 502, 503, 504):
                raise
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    if len(content)>10*1024*1024:
        raise ValueError('OpenRouter response exceeds limit')
    return validate_snapshot(normalize(json.loads(content)))
