"""
Tavily Research Engine — منصة محرك
Full integration of all Tavily API capabilities with smart API key rotation:
1. Deep Research      — async research agent (research endpoint)
2. Company Researcher — brand info, social, news, competitors
3. Chat / QnA         — direct answers via get_search_context
4. Crawl2RAG          — full site crawl → searchable knowledge base
5. Market Researcher  — market trends, stocks, industry intelligence
6. Data Enrichment    — enrich datasets with web data (Sheets-style)

Smart API Key Rotation: Automatically switches between multiple Tavily keys when limits are reached
"""
import os
import json
import time
from typing import List, Dict, Optional
from datetime import datetime, timedelta

# Multiple Tavily API Keys for rotation
TAVILY_KEYS = [
    os.getenv('TAVILY_API_KEY', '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'),
    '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',
    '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'
]

# Remove empty keys
TAVILY_KEYS = [key for key in TAVILY_KEYS if key and key.strip()]

# Key rotation state
class TavilyKeyManager:
    def __init__(self):
        self.current_key_index = 0
        self.key_failures = {}  # Track failures per key
        self.key_cooldowns = {}  # Track cooldown periods
        self.last_rotation = None
        
    def get_current_key(self) -> str:
        """Get the current active API key"""
        if not TAVILY_KEYS:
            return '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'  # fallback
        
        # Check if current key is in cooldown
        current_key = TAVILY_KEYS[self.current_key_index]
        if self._is_key_in_cooldown(current_key):
            self._rotate_to_next_available_key()
            current_key = TAVILY_KEYS[self.current_key_index]
            
        return current_key
    
    def _is_key_in_cooldown(self, key: str) -> bool:
        """Check if a key is in cooldown period"""
        if key not in self.key_cooldowns:
            return False
        return datetime.now() < self.key_cooldowns[key]
    
    def _rotate_to_next_available_key(self):
        """Rotate to the next available key not in cooldown"""
        original_index = self.current_key_index
        attempts = 0
        
        while attempts < len(TAVILY_KEYS):
            self.current_key_index = (self.current_key_index + 1) % len(TAVILY_KEYS)
            current_key = TAVILY_KEYS[self.current_key_index]
            
            if not self._is_key_in_cooldown(current_key):
                print(f"🔄 [Tavily] Rotated to key #{self.current_key_index + 1} (...{current_key[-8:]})")
                self.last_rotation = datetime.now()
                return
                
            attempts += 1
        
        # If all keys are in cooldown, use the original and hope for the best
        self.current_key_index = original_index
        print(f"⚠️ [Tavily] All keys in cooldown, using key #{self.current_key_index + 1}")
    
    def handle_api_error(self, error_msg: str, key: str = None):
        """Handle API errors and rotate keys if needed"""
        if not key:
            key = self.get_current_key()
            
        error_lower = error_msg.lower()
        
        # Check for rate limit or quota errors
        if any(term in error_lower for term in ['rate limit', 'quota', 'limit exceeded', '429', 'too many requests']):
            print(f"🚫 [Tavily] Rate limit hit for key #{self.current_key_index + 1} (...{key[-8:]}): {error_msg}")
            
            # Put current key in cooldown for 1 hour
            self.key_cooldowns[key] = datetime.now() + timedelta(hours=1)
            self.key_failures[key] = self.key_failures.get(key, 0) + 1
            
            # Rotate to next key
            self._rotate_to_next_available_key()
            return True  # Indicates we should retry with new key
            
        # Check for invalid key errors
        elif any(term in error_lower for term in ['invalid', 'unauthorized', '401', 'forbidden', '403']):
            print(f"❌ [Tavily] Invalid key #{self.current_key_index + 1} (...{key[-8:]}): {error_msg}")
            
            # Put key in long cooldown (24 hours)
            self.key_cooldowns[key] = datetime.now() + timedelta(hours=24)
            self.key_failures[key] = self.key_failures.get(key, 0) + 10  # Heavy penalty
            
            # Rotate to next key
            self._rotate_to_next_available_key()
            return True  # Indicates we should retry with new key
            
        return False  # Other errors, don't rotate
    
    def get_status(self) -> Dict:
        """Get current status of all keys"""
        status = {
            'total_keys': len(TAVILY_KEYS),
            'current_key_index': self.current_key_index,
            'current_key_suffix': TAVILY_KEYS[self.current_key_index][-8:] if TAVILY_KEYS else 'none',
            'keys_in_cooldown': len([k for k in TAVILY_KEYS if self._is_key_in_cooldown(k)]),
            'last_rotation': self.last_rotation.isoformat() if self.last_rotation else None,
            'key_failures': dict(self.key_failures),
        }
        return status

# Global key manager instance
key_manager = TavilyKeyManager()

# Translation function using Groq or OpenAI
def translate_to_arabic(text: str) -> str:
    """Translate English text to Arabic using available AI services"""
    if not text or len(text.strip()) < 3:
        return text
    
    # Check if already Arabic
    import re
    arabic_chars = len(re.findall(r'[\u0600-\u06FF]', text))
    if arabic_chars > len(text) * 0.3:  # If more than 30% Arabic, skip
        return text
    
    # Try Groq first
    try:
        groq_key = os.getenv('GROQ_API_KEY')
        if groq_key and groq_key != 'your_groq_api_key_here' and len(groq_key) > 20:
            from groq import Groq
            client = Groq(api_key=groq_key)
            
            completion = client.chat.completions.create(
                model='llama-3.1-8b-instant',
                messages=[
                    {'role': 'user', 'content': f'Translate to Arabic only, no explanations:\n{text[:800]}'}
                ],
                temperature=0.1,
                max_completion_tokens=1000
            )
            
            translated = completion.choices[0].message.content.strip()
            translated = re.sub(r'^(Translation:|الترجمة:|Here is the translation:)\s*', '', translated, flags=re.IGNORECASE)
            if translated and len(translated) > 5:
                print(f"[Translation] Groq success: {text[:30]}... -> {translated[:30]}...")
                return translated
    except Exception as e:
        print(f"[Translation] Groq error: {e}")
    
    # Try OpenAI as fallback
    try:
        openai_key = os.getenv('OPENAI_API_KEY')
        if openai_key and openai_key != 'your_openai_api_key_here' and len(openai_key) > 20:
            import openai
            client = openai.OpenAI(api_key=openai_key)
            
            response = client.chat.completions.create(
                model='gpt-4o-mini',
                messages=[
                    {'role': 'system', 'content': 'أنت مترجم محترف. ترجم النص إلى العربية فقط بدون شرح.'},
                    {'role': 'user', 'content': text[:800]}
                ],
                temperature=0.1,
                max_tokens=1000
            )
            
            translated = response.choices[0].message.content.strip()
            if translated and len(translated) > 5:
                print(f"[Translation] OpenAI success: {text[:30]}... -> {translated[:30]}...")
                return translated
    except Exception as e:
        print(f"[Translation] OpenAI error: {e}")
    
    # If both fail, return original
    print(f"[Translation] No translation available, returning original")
    return text

def _client_with_retry(max_retries: int = 2):
    """Get Tavily client with automatic key rotation on errors"""
    from tavily import TavilyClient
    
    for attempt in range(max_retries + 1):
        try:
            current_key = key_manager.get_current_key()
            client = TavilyClient(api_key=current_key)
            
            # Test the client with a simple call if this is a retry
            if attempt > 0:
                # Quick test search to verify key works
                test_result = client.search("test", max_results=1)
                if not test_result:
                    raise Exception("Test search failed")
                    
            return client
            
        except Exception as e:
            error_msg = str(e)
            should_retry = key_manager.handle_api_error(error_msg)
            
            if not should_retry or attempt >= max_retries:
                print(f"❌ [Tavily] Failed after {attempt + 1} attempts: {error_msg}")
                # Return client anyway as last resort
                return TavilyClient(api_key=key_manager.get_current_key())
                
            print(f"🔄 [Tavily] Retrying with new key (attempt {attempt + 2}/{max_retries + 1})")
            time.sleep(1)  # Brief delay before retry
    
    # Fallback
    return TavilyClient(api_key=key_manager.get_current_key())

def safe_tavily_call(func, *args, **kwargs):
    """Public wrapper for _safe_tavily_call - safely execute a Tavily API call with error handling and key rotation"""
    return _safe_tavily_call(func, *args, **kwargs)

def _safe_tavily_call(func, *args, **kwargs):
    """Safely execute a Tavily API call with error handling and key rotation"""
    max_retries = 2
    
    for attempt in range(max_retries + 1):
        try:
            client = _client_with_retry()
            result = func(client, *args, **kwargs)
            
            # Success - reset failure count for current key
            current_key = key_manager.get_current_key()
            if current_key in key_manager.key_failures:
                key_manager.key_failures[current_key] = max(0, key_manager.key_failures[current_key] - 1)
                
            return result
            
        except Exception as e:
            error_msg = str(e)
            should_retry = key_manager.handle_api_error(error_msg)
            
            if not should_retry or attempt >= max_retries:
                print(f"❌ [Tavily] Final failure after {attempt + 1} attempts: {error_msg}")
                return {'ok': False, 'error': error_msg, 'tavily_key_status': key_manager.get_status()}
                
            print(f"🔄 [Tavily] Retrying API call (attempt {attempt + 2}/{max_retries + 1})")
            time.sleep(2)  # Longer delay for API calls
    
    return {'ok': False, 'error': 'Max retries exceeded'}

def _client():
    """Legacy function for backward compatibility"""
    return _client_with_retry()


# ── 1. Deep Research (async research agent) ───────────────────────────────────

def deep_research(query: str, model: str = 'mini') -> Dict:
    """
    Tavily Deep Research — runs a full research agent on any topic.
    Returns structured report with citations.
    model: 'mini' | 'pro' | 'auto'
    """
    def _do_research(client, query, model):
        result = client.research(query, model=model, citation_format='numbered')
        return {
            'ok': True,
            'type': 'deep_research',
            'query': query,
            'model': model,
            'status': result.get('status', ''),
            'report': result.get('report', result.get('answer', '')),
            'sources': result.get('sources', []),
            'request_id': result.get('request_id', ''),
            'response_time': result.get('response_time', 0),
        }
    
    return _safe_tavily_call(_do_research, query, model)


def get_research_result(request_id: str) -> Dict:
    """Poll for async deep research result."""
    def _get_result(client, request_id):
        result = client.get_research(request_id)
        return {
            'ok': True,
            'status': result.get('status', ''),
            'report': result.get('report', result.get('answer', '')),
            'sources': result.get('sources', []),
            'request_id': request_id,
        }
    
    return _safe_tavily_call(_get_result, request_id)


# ── 2. Company Researcher ─────────────────────────────────────────────────────

def research_company(url: str, company_name: str = '', industry: str = '') -> Dict:
    """Full company research: extract + search brand mentions, news, AI knowledge."""
    def _do_company_research(client, url, company_name, industry):
        results = {}

        try:
            extract = client.extract(urls=[url])
            site = extract.get('results', [{}])[0]
            results['site_content'] = {
                'title': site.get('title', ''),
                'content': site.get('raw_content', '')[:3000],
                'url': url
            }
            if not company_name and site.get('title'):
                company_name = site['title'].split('–')[0].split('|')[0].strip()
        except Exception as e:
            results['site_content'] = {'error': str(e)}

        if not company_name:
            company_name = url.replace('https://', '').replace('http://', '').split('/')[0]

        try:
            brand = client.search(f'"{company_name}" site OR social OR review OR news', max_results=5, search_depth='basic')
            results['brand_mentions'] = [
                {'url': r['url'], 'title': r['title'], 'snippet': r['content'][:200], 'score': r['score']}
                for r in brand.get('results', [])
            ]
        except Exception:
            results['brand_mentions'] = []

        try:
            ai_q = client.search(f'what is {company_name} {industry}', max_results=3, search_depth='basic')
            results['ai_knowledge'] = {
                'answer': ai_q.get('answer', ''),
                'sources': [r['url'] for r in ai_q.get('results', [])[:3]],
                'known': bool(ai_q.get('answer') or ai_q.get('results'))
            }
        except Exception:
            results['ai_knowledge'] = {'known': False}

        try:
            news = client.search(f'{company_name} {industry} 2024 2025', max_results=4, search_depth='basic', topic='news')
            results['recent_news'] = [
                {'url': r['url'], 'title': r['title'], 'snippet': r['content'][:200]}
                for r in news.get('results', [])
            ]
        except Exception:
            results['recent_news'] = []

        results['company_name'] = company_name
        results['url'] = url
        results['industry'] = industry
        return results
    
    return _safe_tavily_call(_do_company_research, url, company_name, industry)


# ── 3. Chat / QnA ─────────────────────────────────────────────────────────────

def chat_answer(query: str, context_url: str = '', max_tokens: int = 4000) -> Dict:
    """
    Direct answer to any question using Tavily search context.
    Optionally scoped to a specific domain.
    """
    def _do_chat(client, query, context_url, max_tokens):
        include_domains = []
        if context_url:
            domain = context_url.replace('https://', '').replace('http://', '').split('/')[0]
            include_domains = [domain]

        context = client.get_search_context(
            query,
            search_depth='advanced',
            max_results=5,
            max_tokens=max_tokens,
            include_domains=include_domains or None
        )
        # Also get direct search results for sources
        search = client.search(query, max_results=5, search_depth='basic',
                               include_domains=include_domains or None)
        return {
            'ok': True,
            'type': 'chat',
            'query': query,
            'answer': context,
            'sources': [{'url': r['url'], 'title': r['title'], 'snippet': r['content'][:200]}
                        for r in search.get('results', [])],
        }
    
    return _safe_tavily_call(_do_chat, query, context_url, max_tokens)


# ── 4. Crawl2RAG ──────────────────────────────────────────────────────────────

def crawl_to_rag(url: str, max_depth: int = 2, limit: int = 20) -> Dict:
    """
    Crawl entire website and return structured content for RAG/knowledge base.
    """
    def _do_crawl(client, url, max_depth, limit):
        # First map the site structure
        try:
            site_map = client.map(url, max_depth=max_depth, limit=limit)
            urls_found = site_map.get('results', [])
        except Exception as e:
            urls_found = [url]

        # Crawl for full content
        crawl_result = client.crawl(
            url,
            max_depth=max_depth,
            limit=limit,
            format='markdown',
            extract_depth='basic'
        )
        pages = crawl_result.get('results', [])

        # Build knowledge base chunks
        chunks = []
        for page in pages:
            content = page.get('raw_content', '')
            if content and len(content) > 100:
                chunks.append({
                    'url': page.get('url', ''),
                    'content': content[:5000],
                    'word_count': len(content.split()),
                })

        total_words = sum(c['word_count'] for c in chunks)

        return {
            'ok': True,
            'type': 'crawl2rag',
            'base_url': url,
            'pages_crawled': len(chunks),
            'urls_mapped': len(urls_found),
            'total_words': total_words,
            'site_map': urls_found[:50],
            'chunks': chunks,
        }
    
    return _safe_tavily_call(_do_crawl, url, max_depth, limit)


# ── 5. Market Researcher ──────────────────────────────────────────────────────

def market_research(industry: str, region: str = 'Saudi Arabia', topic: str = 'general') -> Dict:
    """
    Comprehensive market intelligence: trends, players, opportunities, news.
    """
    def _do_market_research(client, industry, region, topic):
        results = {}

        try:
            trends = client.search(
                f'{industry} market trends {region} 2025',
                max_results=5, search_depth='advanced'
            )
            results['trends'] = [
                {'title': r['title'], 'snippet': r['content'][:300], 'url': r['url']}
                for r in trends.get('results', [])
            ]
            results['trends_summary'] = trends.get('answer', '')
        except Exception:
            results['trends'] = []

        try:
            players = client.search(
                f'top {industry} companies {region} market leaders 2025',
                max_results=5, search_depth='basic'
            )
            results['top_players'] = [
                {'title': r['title'], 'snippet': r['content'][:200], 'url': r['url']}
                for r in players.get('results', [])
            ]
        except Exception:
            results['top_players'] = []

        try:
            news = client.search(
                f'{industry} {region} latest news 2025',
                max_results=5, search_depth='basic', topic='news'
            )
            results['news'] = [
                {'title': r['title'], 'snippet': r['content'][:200], 'url': r['url']}
                for r in news.get('results', [])
            ]
        except Exception:
            results['news'] = []

        try:
            opps = client.search(
                f'{industry} {region} opportunities growth investment 2025',
                max_results=4, search_depth='basic'
            )
            results['opportunities'] = [
                {'title': r['title'], 'snippet': r['content'][:200], 'url': r['url']}
                for r in opps.get('results', [])
            ]
        except Exception:
            results['opportunities'] = []

        return {
            'ok': True,
            'type': 'market_research',
            'industry': industry,
            'region': region,
            **results
        }
    
    return _safe_tavily_call(_do_market_research, industry, region, topic)


# ── 6. Data Enrichment (Sheets-style) ────────────────────────────────────────

def enrich_dataset(items: List[Dict], enrich_field: str = 'company') -> Dict:
    """
    Enrich a list of items with web data (like Tavily Sheets).
    Each item should have a 'name' or 'url' field.
    Returns enriched items with description, website, industry, location.
    """
    client = _client()
    enriched = []

    for item in items[:10]:  # cap at 10 to manage API credits
        name = item.get('name') or item.get('company') or item.get('url', '')
        if not name:
            enriched.append({**item, 'enriched': False})
            continue

        try:
            r = client.search(f'{name} company website industry location', max_results=3, search_depth='basic')
            top = r.get('results', [{}])[0]
            answer = r.get('answer', '')

            enriched.append({
                **item,
                'enriched': True,
                'description': answer or top.get('content', '')[:300],
                'source_url': top.get('url', ''),
                'source_title': top.get('title', ''),
            })
        except Exception as e:
            enriched.append({**item, 'enriched': False, 'error': str(e)})

    return {
        'ok': True,
        'type': 'data_enrichment',
        'total': len(items),
        'enriched_count': sum(1 for i in enriched if i.get('enriched')),
        'items': enriched
    }


# ── 7. Competitor Intelligence ────────────────────────────────────────────────

def find_competitors(company_name: str, industry: str, region: str = 'Saudi Arabia') -> Dict:
    client = _client()
    all_competitors = []
    seen_domains = set()

    for query in [
        f'best {industry} companies in {region} alternatives to {company_name}',
        f'{industry} agencies {region} top competitors',
    ]:
        try:
            r = client.search(query, max_results=5, search_depth='basic')
            for result in r.get('results', []):
                url = result.get('url', '')
                domain = url.replace('https://', '').replace('http://', '').split('/')[0]
                if domain and domain not in seen_domains and company_name.lower() not in domain.lower():
                    seen_domains.add(domain)
                    all_competitors.append({
                        'domain': domain,
                        'name': result.get('title', domain).split('–')[0].split('|')[0].strip()[:40],
                        'snippet': result.get('content', '')[:200],
                        'url': url,
                        'relevance_score': round(result.get('score', 0) * 100)
                    })
        except Exception:
            pass

    all_competitors.sort(key=lambda x: x['relevance_score'], reverse=True)
    return {
        'company': company_name, 'industry': industry, 'region': region,
        'competitors': all_competitors[:8], 'total_found': len(all_competitors)
    }


# ── 8. Brand Monitoring ───────────────────────────────────────────────────────

def monitor_brand_mentions(company_name: str, days: int = 7) -> Dict:
    client = _client()
    mentions = []

    for query in [f'"{company_name}" review', f'"{company_name}" mentioned']:
        try:
            r = client.search(query, max_results=4, search_depth='basic')
            for result in r.get('results', []):
                content = result.get('content', '')
                sentiment = 'positive' if any(w in content.lower() for w in ['great', 'excellent', 'best', 'ممتاز', 'رائع', 'أفضل']) \
                    else 'negative' if any(w in content.lower() for w in ['bad', 'poor', 'worst', 'سيء', 'ضعيف']) \
                    else 'neutral'
                mentions.append({
                    'url': result['url'], 'title': result['title'],
                    'snippet': content[:300], 'sentiment': sentiment,
                    'score': result.get('score', 0)
                })
        except Exception:
            pass

    positive = sum(1 for m in mentions if m['sentiment'] == 'positive')
    negative = sum(1 for m in mentions if m['sentiment'] == 'negative')
    return {
        'company': company_name,
        'total_mentions': len(mentions),
        'sentiment_breakdown': {'positive': positive, 'negative': negative, 'neutral': len(mentions) - positive - negative},
        'sentiment_score': round((positive / max(len(mentions), 1)) * 100),
        'mentions': mentions[:10]
    }


# ── 9. Content Gap Analysis ───────────────────────────────────────────────────

def analyze_content_gaps(url: str, company_name: str, industry: str) -> Dict:
    client = _client()
    try:
        topic_search = client.search(f'{industry} important topics content strategy SEO 2025', max_results=5, search_depth='basic')
        topics = [r.get('title', '').split('–')[0].split('|')[0].strip()[:60] for r in topic_search.get('results', []) if r.get('title')]

        try:
            site_extract = client.extract(urls=[url])
            site_text = site_extract.get('results', [{}])[0].get('raw_content', '').lower()
        except Exception:
            site_text = ''

        gaps, covered = [], []
        for topic in topics[:8]:
            (covered if any(w.lower() in site_text for w in topic.split()[:3]) else gaps).append(topic)

        return {
            'url': url, 'company': company_name,
            'topics_analyzed': len(topics),
            'covered_topics': covered, 'content_gaps': gaps,
            'gap_score': round((len(gaps) / max(len(topics), 1)) * 100),
            'recommendation': f'أضف محتوى عن: {", ".join(gaps[:3])}' if gaps else 'المحتوى يغطي المواضيع الرئيسية'
        }
    except Exception as e:
        return {'error': str(e)}


# ── 10. Full Research Pipeline ────────────────────────────────────────────────

def run_full_research(url: str, company_name: str = '', industry: str = '', region: str = 'Saudi Arabia') -> Dict:
    """Run complete research pipeline combining all modules."""
    print(f'[Tavily] Full research for {url}')

    company_data = research_company(url, company_name, industry)
    if not company_name:
        company_name = company_data.get('company_name', url)
    if not industry:
        industry = company_data.get('industry', '')

    competitor_data = find_competitors(company_name, industry, region)
    brand_data = monitor_brand_mentions(company_name)
    gap_data = analyze_content_gaps(url, company_name, industry)

    print(f'[Tavily] Done: {company_name}')
    return {
        'ok': True,
        'company_name': company_name, 'url': url,
        'industry': industry, 'region': region,
        'company_research': company_data,
        'competitors': competitor_data,
        'brand_monitoring': brand_data,
        'content_gaps': gap_data,
        'tavily_powered': True,
        'key_status': key_manager.get_status()
    }


# ── API Key Status Endpoint ───────────────────────────────────────────────────

def get_tavily_key_status() -> Dict:
    """Get current status of all Tavily API keys"""
    return {
        'ok': True,
        'tavily_keys': key_manager.get_status(),
        'available_keys': len(TAVILY_KEYS),
        'current_key_working': True  # Assume working unless proven otherwise
    }
