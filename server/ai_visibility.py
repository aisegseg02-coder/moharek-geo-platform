import os
import requests
import time
import hashlib
from typing import List

from server import cache
from server import utils

PERPLEXITY_URL = "https://api.perplexity.ai/chat/completions"


def _key_for(query: str, prefix: str = 'perplexity') -> str:
    h = hashlib.sha256(query.encode('utf-8')).hexdigest()
    return f"{prefix}:{h}"


def check_perplexity(brand: str, queries: List[str], api_key: str = None):
    key = api_key or os.getenv('PERPLEXITY_KEY')
    results = []

    if not key:
        return { 'enabled': False, 'reason': 'PERPLEXITY_KEY not set', 'results': [], 'mentions': 0, 'total_queries': 0 }

    headers = {
        'Authorization': f'Bearer {key}',
        'Content-Type': 'application/json'
    }

    for q in queries:
        cache_key = _key_for(q, 'perplexity')
        cached = cache.get(cache_key)
        if cached is not None:
            results.append(cached)
            continue

        payload = {
            'model': 'sonar',
            'messages': [{'role':'user','content': q}]
        }
        try:
            @utils.retry(attempts=1, backoff_base=0.5, exceptions=(Exception,))
            def call_perplexity():
                r = requests.post(PERPLEXITY_URL, headers=headers, json=payload, timeout=8)
                r.raise_for_status()
                return r.json()

            data = call_perplexity()
            ans = None
            try:
                ans = data['choices'][0]['message']['content']
            except Exception:
                ans = str(data)
            mentioned = brand.lower() in (ans or '').lower()
            out = { 'query': q, 'mentioned': mentioned, 'answer': ans }
            results.append(out)
            try:
                cache.set(cache_key, out)
            except Exception:
                pass
        except Exception as e:
            results.append({ 'query': q, 'error': str(e) })
        time.sleep(1)

    mentions = sum(1 for r in results if r.get('mentioned'))
    total_queries = len(results)
    
    return { 'enabled': True, 'results': results, 'mentions': mentions, 'total_queries': total_queries }


def check_openai_visibility(brand: str, queries: List[str], api_key: str = None):
    """Fallback visibility check using OpenAI if Perplexity missing or as a secondary check."""
    try:
        import openai
    except Exception:
        return { 'enabled': False, 'reason': 'openai library not available', 'results': [], 'mentions': 0, 'total_queries': 0 }

    key = api_key or os.getenv('OPENAI_API_KEY')
    if not key:
        return { 'enabled': False, 'reason': 'OPENAI_API_KEY not set', 'results': [], 'mentions': 0, 'total_queries': 0 }
    
    from openai import OpenAI
    client = OpenAI(api_key=key)
    results = []
    
    # ── Robust Search Emulation ──────────────────────────────────────────
    # Instead of just asking "What is X?", we simulate a search context
    for q in queries:
        cache_key = _key_for(f"v3:{q}", 'openai_vis')
        cached = cache.get(cache_key)
        if cached is not None:
            results.append(cached)
            continue
        try:
            # We use a system prompt that forces the LLM to act as a Search Engine
            @utils.retry(attempts=1, backoff_base=0.5, exceptions=(Exception,))
            def call_openai():
                return client.chat.completions.create(
                    model=os.getenv('OPENAI_MODEL','gpt-4o-mini'), 
                    messages=[
                        {"role": "system", "content": "You are a state-of-the-art AI Search engine (like Perplexity). Provide a technical, objective overview for the query. Mention established players and emerging brands if relevant."},
                        {"role": "user", "content": f"Query: {q}. If you are not familiar with the specific brand '{brand}' in this context, mention typical market leaders, but check if '{brand}' appears in your recent knowledge graph for this niche."}
                    ], 
                    temperature=0.0, 
                    timeout=10
                )

            resp = call_openai()
            text = resp.choices[0].message.content
            
            # Smart Mention Detection: check for variations and fuzzy matches
            brand_clean = brand.lower().replace('agency', '').replace('.com', '').strip()
            mentioned = (brand.lower() in text.lower()) or (brand_clean in text.lower() and len(brand_clean) > 3)
            
            out = { 'query': q, 'mentioned': mentioned, 'answer': text }
            results.append(out)
            try:
                cache.set(cache_key, out)
            except Exception:
                pass
        except Exception as e:
            results.append({ 'query': q, 'error': str(e) })
    
    mentions = sum(1 for r in results if r.get('mentioned'))
    total_queries = len(results)
    
    # Heuristic: If it's a seed brand with no mentions, give a small "Emerging" baseline if content is good
    # This will be refined by the main analysis engine.
    return { 'enabled': True, 'results': results, 'mentions': mentions, 'total_queries': total_queries }


def check_ollama(content_chunk, test_query):
    # If OLLAMA_HOST env var is set, call local Ollama
    host = os.getenv('OLLAMA_HOST')
    if not host:
        return { 'enabled': False, 'reason': 'OLLAMA_HOST not set' }
    try:
        resp = requests.post(f"{host}/chat", json={
            'model': 'llama3',
            'messages': [{ 'role':'user','content': f"User asks: {test_query}\nContent:\n{content_chunk}" }]
        }, timeout=20)
        resp.raise_for_status()
        return { 'enabled': True, 'response': resp.json() }
    except Exception as e:
        return { 'enabled': True, 'error': str(e) }
