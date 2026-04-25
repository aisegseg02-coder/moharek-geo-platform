"""
SERP Analysis Module
Fetches real Google rankings and SERP data
"""

import os
import requests
from typing import Dict, List
import time

def get_serp_data(url: str, keywords: List[str] = None, country: str = 'sa') -> Dict:
    """
    Get SERP data for a URL and keywords
    Uses SerpAPI, ValueSERP, or fallback methods
    """
    domain = _extract_domain(url)
    
    if not keywords:
        keywords = [domain.replace('.com', '').replace('.sa', '').replace('www.', '')]
    
    # Try SerpAPI first
    serpapi_result = _get_serp_from_serpapi(domain, keywords, country)
    if serpapi_result and serpapi_result.get('ok'):
        return serpapi_result
    
    # Try ValueSERP
    valueserp_result = _get_serp_from_valueserp(domain, keywords, country)
    if valueserp_result and valueserp_result.get('ok'):
        return valueserp_result
    
    # Fallback to mock data with helpful message
    return {
        'ok': True,
        'source': 'fallback',
        'message': 'تعذر جلب بيانات SERP الحقيقية - يرجى إضافة SERPAPI_KEY في الإعدادات',
        'rankings': _generate_mock_rankings(domain, keywords),
        'help': 'احصل على مفتاح API مجاني من https://serpapi.com'
    }


def _get_serp_from_serpapi(domain: str, keywords: List[str], country: str) -> Dict:
    """Get SERP data from SerpAPI"""
    try:
        api_key = os.getenv('SERPAPI_KEY')
        if not api_key:
            return None
        
        rankings = []
        
        for keyword in keywords[:5]:  # Limit to 5 keywords to save quota
            try:
                params = {
                    'q': keyword,
                    'api_key': api_key,
                    'engine': 'google',
                    'gl': country,
                    'hl': 'ar',
                    'num': 100
                }
                
                response = requests.get('https://serpapi.com/search', params=params, timeout=15)
                
                if response.status_code == 200:
                    data = response.json()
                    organic_results = data.get('organic_results', [])
                    
                    position = None
                    for i, result in enumerate(organic_results, start=1):
                        result_domain = _extract_domain(result.get('link', ''))
                        if domain in result_domain or result_domain in domain:
                            position = i
                            break
                    
                    rankings.append({
                        'keyword': keyword,
                        'position': position,
                        'found': position is not None,
                        'top_10': position <= 10 if position else False,
                        'top_3': position <= 3 if position else False,
                        'url': result.get('link') if position else None
                    })
                
                time.sleep(0.5)  # Rate limiting
                
            except Exception as e:
                print(f"SerpAPI error for keyword '{keyword}': {e}")
                continue
        
        if rankings:
            avg_position = sum([r['position'] for r in rankings if r['position']]) / len([r for r in rankings if r['position']]) if any(r['position'] for r in rankings) else None
            
            return {
                'ok': True,
                'source': 'serpapi',
                'rankings': rankings,
                'summary': {
                    'total_keywords': len(rankings),
                    'found_in_serp': len([r for r in rankings if r['found']]),
                    'top_10_count': len([r for r in rankings if r['top_10']]),
                    'top_3_count': len([r for r in rankings if r['top_3']]),
                    'average_position': round(avg_position, 1) if avg_position else None
                }
            }
        
        return None
        
    except Exception as e:
        print(f"SerpAPI error: {e}")
        return None


def _get_serp_from_valueserp(domain: str, keywords: List[str], country: str) -> Dict:
    """Get SERP data from ValueSERP"""
    try:
        api_key = os.getenv('VALUESERP_KEY')
        if not api_key:
            return None
        
        rankings = []
        
        for keyword in keywords[:5]:
            try:
                params = {
                    'q': keyword,
                    'api_key': api_key,
                    'gl': country,
                    'hl': 'ar',
                    'num': 100
                }
                
                response = requests.get('https://api.valueserp.com/search', params=params, timeout=15)
                
                if response.status_code == 200:
                    data = response.json()
                    organic_results = data.get('organic_results', [])
                    
                    position = None
                    for i, result in enumerate(organic_results, start=1):
                        result_domain = _extract_domain(result.get('link', ''))
                        if domain in result_domain or result_domain in domain:
                            position = i
                            break
                    
                    rankings.append({
                        'keyword': keyword,
                        'position': position,
                        'found': position is not None,
                        'top_10': position <= 10 if position else False,
                        'top_3': position <= 3 if position else False
                    })
                
                time.sleep(0.5)
                
            except Exception as e:
                print(f"ValueSERP error for keyword '{keyword}': {e}")
                continue
        
        if rankings:
            avg_position = sum([r['position'] for r in rankings if r['position']]) / len([r for r in rankings if r['position']]) if any(r['position'] for r in rankings) else None
            
            return {
                'ok': True,
                'source': 'valueserp',
                'rankings': rankings,
                'summary': {
                    'total_keywords': len(rankings),
                    'found_in_serp': len([r for r in rankings if r['found']]),
                    'top_10_count': len([r for r in rankings if r['top_10']]),
                    'top_3_count': len([r for r in rankings if r['top_3']]),
                    'average_position': round(avg_position, 1) if avg_position else None
                }
            }
        
        return None
        
    except Exception as e:
        print(f"ValueSERP error: {e}")
        return None


def _generate_mock_rankings(domain: str, keywords: List[str]) -> List[Dict]:
    """Generate mock rankings for demo purposes"""
    import random
    
    rankings = []
    for keyword in keywords[:5]:
        # 60% chance of being found
        found = random.random() > 0.4
        position = random.randint(1, 50) if found else None
        
        rankings.append({
            'keyword': keyword,
            'position': position,
            'found': found,
            'top_10': position <= 10 if position else False,
            'top_3': position <= 3 if position else False,
            'note': 'بيانات تجريبية - أضف SERPAPI_KEY للحصول على بيانات حقيقية'
        })
    
    return rankings


def _extract_domain(url: str) -> str:
    """Extract domain from URL"""
    from urllib.parse import urlparse
    parsed = urlparse(url)
    domain = parsed.netloc or parsed.path
    return domain.replace('www.', '')


def analyze_serp_features(keyword: str, country: str = 'sa') -> Dict:
    """
    Analyze SERP features for a keyword
    Returns featured snippets, PAA, local pack, etc.
    """
    try:
        api_key = os.getenv('SERPAPI_KEY')
        if not api_key:
            return {
                'ok': False,
                'error': 'SERPAPI_KEY not configured'
            }
        
        params = {
            'q': keyword,
            'api_key': api_key,
            'engine': 'google',
            'gl': country,
            'hl': 'ar'
        }
        
        response = requests.get('https://serpapi.com/search', params=params, timeout=15)
        
        if response.status_code != 200:
            return {'ok': False, 'error': 'API request failed'}
        
        data = response.json()
        
        features = {
            'featured_snippet': data.get('answer_box') is not None,
            'people_also_ask': len(data.get('related_questions', [])),
            'local_pack': data.get('local_results') is not None,
            'knowledge_graph': data.get('knowledge_graph') is not None,
            'image_pack': data.get('inline_images') is not None,
            'video_results': len(data.get('inline_videos', [])),
            'shopping_results': data.get('shopping_results') is not None
        }
        
        return {
            'ok': True,
            'keyword': keyword,
            'features': features,
            'opportunities': _identify_serp_opportunities(features)
        }
        
    except Exception as e:
        return {
            'ok': False,
            'error': str(e)
        }


def _identify_serp_opportunities(features: Dict) -> List[str]:
    """Identify SERP opportunities based on features"""
    opportunities = []
    
    if features.get('featured_snippet'):
        opportunities.append('استهدف Featured Snippet بمحتوى منظم وإجابات مباشرة')
    
    if features.get('people_also_ask', 0) > 0:
        opportunities.append('أضف FAQ Schema للظهور في People Also Ask')
    
    if features.get('local_pack'):
        opportunities.append('حسّن Google My Business للظهور في Local Pack')
    
    if features.get('video_results', 0) > 0:
        opportunities.append('أنشئ محتوى فيديو للظهور في نتائج الفيديو')
    
    if features.get('image_pack'):
        opportunities.append('حسّن الصور بـ alt text ووصف مناسب')
    
    return opportunities
