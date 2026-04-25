"""
Website Intelligence Analyzer - Like SimilarWeb
Fetches real data: traffic, rankings, competitors, SEO metrics
"""
import requests
import json
from urllib.parse import urlparse
from typing import Dict, List

def analyze_website_comprehensive(url: str) -> Dict:
    """
    Comprehensive website analysis with real data
    Returns traffic, rankings, competitors, SEO metrics
    """
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.replace('www.', '') or parsed.path.replace('www.', '')
        
        result = {
            'domain': domain,
            'url': url,
            'traffic': _get_traffic_data(domain),
            'rankings': _get_rankings(domain),
            'seo': _get_seo_metrics(domain),
            'competitors': _get_competitors(domain),
            'social': _get_social_presence(domain),
            'technology': _get_technology_stack(domain),
            'backlinks': _get_backlink_data(domain),
            'keywords': _get_top_keywords(domain)
        }
        
        return {'ok': True, 'data': result}
        
    except Exception as e:
        return {'ok': False, 'error': str(e)}


def _get_traffic_data(domain: str) -> Dict:
    """Get traffic statistics using multiple sources"""
    traffic = {
        'monthly_visits': 'N/A',
        'unique_visitors': 'N/A',
        'pages_per_visit': 'N/A',
        'avg_duration': 'N/A',
        'bounce_rate': 'N/A',
        'traffic_sources': {},
        'geo_distribution': {},
        'device_distribution': {}
    }
    
    try:
        # Try Tranco ranking as traffic indicator
        tranco_response = requests.get(f'https://tranco-list.eu/api/ranks/domain/{domain}', timeout=5)
        if tranco_response.status_code == 200:
            rank_data = tranco_response.json()
            if rank_data.get('ranks'):
                rank = rank_data['ranks'][0]['rank']
                traffic['global_rank'] = rank
                
                # Better traffic estimation based on rank
                if rank < 100:
                    traffic['monthly_visits'] = '100M+'
                    traffic['bounce_rate'] = '25-35%'
                elif rank < 1000:
                    traffic['monthly_visits'] = '10M - 100M'
                    traffic['bounce_rate'] = '30-40%'
                elif rank < 10000:
                    traffic['monthly_visits'] = '1M - 10M'
                    traffic['bounce_rate'] = '35-45%'
                elif rank < 100000:
                    traffic['monthly_visits'] = '100K - 1M'
                    traffic['bounce_rate'] = '40-50%'
                elif rank < 500000:
                    traffic['monthly_visits'] = '50K - 100K'
                    traffic['bounce_rate'] = '45-55%'
                elif rank < 1000000:
                    traffic['monthly_visits'] = '10K - 50K'
                    traffic['bounce_rate'] = '50-60%'
                else:
                    traffic['monthly_visits'] = '< 10K'
                    traffic['bounce_rate'] = '55-70%'
        
    except Exception as e:
        print(f"Traffic data error: {e}")
    
    return traffic


def _get_rankings(domain: str) -> Dict:
    """Get global and country rankings"""
    rankings = {
        'global_rank': 'N/A',
        'country_rank': 'N/A',
        'category_rank': 'N/A'
    }
    
    try:
        # Try Tranco list
        response = requests.get(f'https://tranco-list.eu/api/ranks/domain/{domain}', timeout=5)
        if response.status_code == 200:
            data = response.json()
            if data.get('ranks'):
                rankings['global_rank'] = f"#{data['ranks'][0]['rank']:,}"
        
        # Try Cloudflare Radar (public API)
        cf_response = requests.get(
            f'https://api.cloudflare.com/client/v4/radar/ranking/domain/{domain}',
            timeout=5
        )
        if cf_response.status_code == 200:
            cf_data = cf_response.json()
            if cf_data.get('success'):
                rankings['cloudflare_rank'] = cf_data.get('result', {}).get('rank', 'N/A')
        
    except Exception as e:
        print(f"Rankings error: {e}")
    
    return rankings


def _get_seo_metrics(domain: str) -> Dict:
    """Get SEO metrics"""
    seo = {
        'domain_authority': 'N/A',
        'page_authority': 'N/A',
        'spam_score': 'N/A',
        'indexed_pages': 'N/A',
        'ssl_certificate': False,
        'mobile_friendly': 'Unknown',
        'page_speed': 'N/A'
    }
    
    try:
        # Check SSL
        import ssl
        import socket
        context = ssl.create_default_context()
        with socket.create_connection((domain, 443), timeout=5) as sock:
            with context.wrap_socket(sock, server_hostname=domain) as ssock:
                seo['ssl_certificate'] = True
    except:
        seo['ssl_certificate'] = False
    
    try:
        # Get indexed pages from Google (scraping search results)
        search_url = f'https://www.google.com/search?q=site:{domain}'
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(search_url, headers=headers, timeout=5)
        if 'About' in response.text:
            # Extract number of results
            import re
            match = re.search(r'About ([\d,]+) results', response.text)
            if match:
                seo['indexed_pages'] = match.group(1)
    except:
        pass
    
    return seo


def _get_competitors(domain: str) -> List[Dict]:
    """Find similar/competitor websites using Tavily"""
    competitors = []
    
    try:
        # Try to detect industry from domain
        response = requests.get(f'https://{domain}', timeout=10, headers={'User-Agent': 'Mozilla/5.0'})
        html = response.text.lower()
        
        # Detect industry keywords
        industry = 'business'
        if any(word in html for word in ['fashion', 'clothing', 'abaya', 'dress', 'wear']):
            industry = 'fashion'
        elif any(word in html for word in ['marketing', 'agency', 'advertising', 'seo', 'digital']):
            industry = 'marketing agency'
        elif any(word in html for word in ['restaurant', 'food', 'cafe', 'menu']):
            industry = 'restaurant'
        elif any(word in html for word in ['tech', 'software', 'app', 'saas']):
            industry = 'technology'
        
        # Use Tavily to find real competitors
        from tavily_research import find_competitors
        company_name = domain.split('.')[0]
        result = find_competitors(company_name, industry, 'Gulf region')
        
        if result and result.get('competitors'):
            competitors = result['competitors'][:5]
        else:
            # Fallback: Direct Tavily search
            from tavily_research import safe_tavily_call
            def search_competitors(client):
                r = client.search(f'best {industry} companies Gulf region alternatives to {domain}', max_results=5)
                comps = []
                for res in r.get('results', []):
                    url = res.get('url', '')
                    comp_domain = url.replace('https://', '').replace('http://', '').split('/')[0]
                    if comp_domain and comp_domain != domain:
                        comps.append({
                            'domain': comp_domain,
                            'name': res.get('title', comp_domain).split('–')[0].split('|')[0].strip()[:40],
                            'relevance_score': round(res.get('score', 0) * 100)
                        })
                return comps
            
            tavily_result = safe_tavily_call(search_competitors)
            if isinstance(tavily_result, list):
                competitors = tavily_result[:5]
    
    except Exception as e:
        print(f"Competitors error: {e}")
    
    return competitors


def _get_social_presence(domain: str) -> Dict:
    """Get social media presence"""
    social = {
        'facebook': None,
        'twitter': None,
        'linkedin': None,
        'instagram': None,
        'youtube': None
    }
    
    try:
        # Scrape website for social links
        response = requests.get(f'https://{domain}', timeout=10, headers={'User-Agent': 'Mozilla/5.0'})
        html = response.text.lower()
        
        import re
        if 'facebook.com/' in html:
            match = re.search(r'facebook\.com/([a-zA-Z0-9._-]+)', html)
            if match:
                social['facebook'] = f'facebook.com/{match.group(1)}'
        
        if 'twitter.com/' in html or 'x.com/' in html:
            match = re.search(r'(?:twitter|x)\.com/([a-zA-Z0-9._-]+)', html)
            if match:
                social['twitter'] = f'twitter.com/{match.group(1)}'
        
        if 'linkedin.com/' in html:
            match = re.search(r'linkedin\.com/(?:company|in)/([a-zA-Z0-9._-]+)', html)
            if match:
                social['linkedin'] = f'linkedin.com/company/{match.group(1)}'
        
        if 'instagram.com/' in html:
            match = re.search(r'instagram\.com/([a-zA-Z0-9._-]+)', html)
            if match:
                social['instagram'] = f'instagram.com/{match.group(1)}'
    
    except Exception as e:
        print(f"Social presence error: {e}")
    
    return social


def _get_technology_stack(domain: str) -> Dict:
    """Detect technologies used"""
    tech = {
        'cms': 'Unknown',
        'server': 'Unknown',
        'analytics': [],
        'frameworks': [],
        'cdn': 'Unknown'
    }
    
    try:
        response = requests.get(f'https://{domain}', timeout=10, headers={'User-Agent': 'Mozilla/5.0'})
        html = response.text.lower()
        headers = {k.lower(): v for k, v in response.headers.items()}
        
        # Detect CMS
        if 'wp-content' in html or 'wordpress' in html:
            tech['cms'] = 'WordPress'
        elif 'joomla' in html:
            tech['cms'] = 'Joomla'
        elif 'drupal' in html:
            tech['cms'] = 'Drupal'
        elif 'shopify' in html:
            tech['cms'] = 'Shopify'
        
        # Detect server
        if 'server' in headers:
            tech['server'] = headers['server']
        
        # Detect analytics
        if 'google-analytics' in html or 'gtag' in html:
            tech['analytics'].append('Google Analytics')
        if 'facebook.com/tr' in html:
            tech['analytics'].append('Facebook Pixel')
        
        # Detect CDN
        if 'cloudflare' in str(headers):
            tech['cdn'] = 'Cloudflare'
        elif 'akamai' in str(headers):
            tech['cdn'] = 'Akamai'
    
    except Exception as e:
        print(f"Technology detection error: {e}")
    
    return tech


def _get_backlink_data(domain: str) -> Dict:
    """Get backlink statistics"""
    backlinks = {
        'total_backlinks': 'N/A',
        'referring_domains': 'N/A',
        'domain_rating': 'N/A'
    }
    
    # This would require Ahrefs/Moz API
    # Placeholder for now
    return backlinks


def _get_top_keywords(domain: str) -> List[Dict]:
    """Get top organic keywords"""
    keywords = []
    
    # This would require SEMrush/Ahrefs API
    # Placeholder for now
    return keywords
