"""
Smart Action Engine - Advanced AI-powered recommendations based on deep audit analysis
Generates highly targeted, actionable SEO and GEO improvements for each specific site
"""

import os
import json
import re
from typing import List, Dict, Any, Tuple
from collections import Counter
from urllib.parse import urlparse

try:
    from groq import Groq
except ImportError:
    Groq = None

try:
    import openai
except ImportError:
    openai = None

class SmartActionEngine:
    def __init__(self, api_keys: dict = None):
        self.api_keys = api_keys or {}
        self.groq_client = None
        self.openai_client = None
        
        # Initialize AI clients
        groq_key = self.api_keys.get('groq') or os.getenv('GROQ_API_KEY')
        if groq_key and Groq:
            self.groq_client = Groq(api_key=groq_key)
            
        openai_key = self.api_keys.get('openai') or os.getenv('OPENAI_API_KEY')
        if openai_key and openai:
            self.openai_client = openai.OpenAI(api_key=openai_key)

    def analyze_audit_deep(self, audit_data: dict) -> Dict[str, Any]:
        """Deep analysis of audit data to extract actionable insights"""
        
        analysis = {
            'site_info': self._analyze_site_structure(audit_data),
            'content_issues': self._analyze_content_quality(audit_data),
            'technical_issues': self._analyze_technical_seo(audit_data),
            'ai_visibility_gaps': self._analyze_ai_visibility(audit_data),
            'entity_opportunities': self._analyze_entities(audit_data),
            'competitive_gaps': self._analyze_competitive_position(audit_data),
            'priority_matrix': {}
        }
        
        # Calculate priority matrix based on impact vs effort
        analysis['priority_matrix'] = self._calculate_priority_matrix(analysis)
        
        return analysis

    def _analyze_site_structure(self, audit_data: dict) -> Dict[str, Any]:
        """Analyze site structure and navigation"""
        pages = audit_data.get('pages', [])
        site_info = {
            'total_pages': len(pages),
            'page_types': {},
            'url_structure': {},
            'navigation_depth': 0,
            'internal_linking': {}
        }
        
        for page in pages:
            url = page.get('url', '')
            parsed = urlparse(url)
            path_parts = [p for p in parsed.path.split('/') if p]
            
            # Analyze URL structure
            depth = len(path_parts)
            site_info['navigation_depth'] = max(site_info['navigation_depth'], depth)
            
            # Categorize page types
            if not path_parts or path_parts == ['']:
                page_type = 'homepage'
            elif 'contact' in url.lower():
                page_type = 'contact'
            elif 'blog' in url.lower() or 'مدونة' in url:
                page_type = 'blog'
            elif 'about' in url.lower() or 'من-نحن' in url:
                page_type = 'about'
            elif 'service' in url.lower() or 'خدمة' in url or 'خدمات' in url:
                page_type = 'service'
            else:
                page_type = 'other'
                
            site_info['page_types'][page_type] = site_info['page_types'].get(page_type, 0) + 1
            
            # Analyze internal linking
            links = page.get('links', [])
            internal_links = [l for l in links if parsed.netloc in l]
            site_info['internal_linking'][url] = len(internal_links)
        
        return site_info

    def _analyze_content_quality(self, audit_data: dict) -> Dict[str, Any]:
        """Analyze content quality and identify improvement opportunities"""
        pages = audit_data.get('pages', [])
        content_issues = {
            'thin_content_pages': [],
            'missing_h1_pages': [],
            'duplicate_titles': [],
            'weak_content_pages': [],
            'content_gaps': [],
            'keyword_opportunities': []
        }
        
        titles_seen = {}
        
        for page in pages:
            url = page.get('url', '')
            title = page.get('title', '')
            headings = page.get('headings', [])
            paragraphs = page.get('paragraphs', [])
            
            # Check for duplicate titles
            if title:
                if title in titles_seen:
                    content_issues['duplicate_titles'].append({
                        'title': title,
                        'urls': [titles_seen[title], url]
                    })
                else:
                    titles_seen[title] = url
            
            # Check for missing H1
            h1_tags = [h for h in headings if h.get('tag') == 'h1']
            if not h1_tags:
                content_issues['missing_h1_pages'].append(url)
            elif len(h1_tags) > 1:
                content_issues['weak_content_pages'].append({
                    'url': url,
                    'issue': 'multiple_h1',
                    'count': len(h1_tags)
                })
            
            # Analyze content depth
            if paragraphs:
                total_words = sum(len(str(p).split()) for p in paragraphs)
                avg_words_per_para = total_words / len(paragraphs)
                
                if total_words < 300:
                    content_issues['thin_content_pages'].append({
                        'url': url,
                        'word_count': total_words,
                        'paragraphs': len(paragraphs)
                    })
                elif avg_words_per_para < 15:
                    content_issues['weak_content_pages'].append({
                        'url': url,
                        'issue': 'short_paragraphs',
                        'avg_words': avg_words_per_para
                    })
            else:
                content_issues['thin_content_pages'].append({
                    'url': url,
                    'word_count': 0,
                    'paragraphs': 0
                })
        
        return content_issues

    def _analyze_technical_seo(self, audit_data: dict) -> Dict[str, Any]:
        """Analyze technical SEO issues"""
        pages = audit_data.get('pages', [])
        technical_issues = {
            'heading_structure_issues': [],
            'url_structure_issues': [],
            'missing_schema': [],
            'performance_issues': []
        }
        
        for page in pages:
            url = page.get('url', '')
            headings = page.get('headings', [])
            
            # Analyze heading hierarchy
            heading_levels = [int(h.get('tag', 'h1')[1]) for h in headings if h.get('tag', '').startswith('h')]
            if heading_levels:
                # Check for proper hierarchy (should be sequential)
                for i in range(1, len(heading_levels)):
                    if heading_levels[i] - heading_levels[i-1] > 1:
                        technical_issues['heading_structure_issues'].append({
                            'url': url,
                            'issue': 'skipped_heading_level',
                            'from_level': heading_levels[i-1],
                            'to_level': heading_levels[i]
                        })
            
            # Check URL structure
            parsed = urlparse(url)
            if '%' in parsed.path:  # URL encoded characters
                technical_issues['url_structure_issues'].append({
                    'url': url,
                    'issue': 'url_encoding',
                    'recommendation': 'Use clean, readable URLs'
                })
        
        return technical_issues

    def _analyze_ai_visibility(self, audit_data: dict) -> Dict[str, Any]:
        """Analyze AI visibility gaps and opportunities"""
        ai_vis = audit_data.get('ai_visibility', {})
        gaps = {
            'visibility_score': 0,
            'missing_queries': [],
            'content_optimization_needed': [],
            'schema_opportunities': [],
            'entity_mentions_needed': []
        }
        
        # Calculate visibility score
        results = ai_vis.get('results', [])
        successful_queries = [r for r in results if 'error' not in r]
        gaps['visibility_score'] = len(successful_queries) / max(len(results), 1) * 100
        
        # Identify failed queries for improvement
        failed_queries = [r for r in results if 'error' in r]
        for query in failed_queries:
            gaps['missing_queries'].append({
                'query': query.get('query', ''),
                'reason': 'API quota exceeded' if '429' in str(query.get('error', '')) else 'Unknown error'
            })
        
        return gaps

    def _analyze_entities(self, audit_data: dict) -> Dict[str, Any]:
        """Analyze entity extraction and knowledge graph opportunities"""
        audits = audit_data.get('audits', [])
        entity_analysis = {
            'entity_density': {},
            'missing_entities': [],
            'entity_opportunities': [],
            'brand_mentions': 0
        }
        
        all_entities = []
        brand_name = audit_data.get('org_name', '').lower()
        
        for audit in audits:
            entities = audit.get('entities', {}).get('entities', [])
            all_entities.extend(entities)
            
            # Count brand mentions
            for entity in entities:
                if brand_name in entity.get('text', '').lower():
                    entity_analysis['brand_mentions'] += 1
        
        # Analyze entity types
        entity_types = [e.get('label') for e in all_entities]
        entity_analysis['entity_density'] = dict(Counter(entity_types))
        
        # Identify missing important entity types
        important_entities = ['ORG', 'PERSON', 'GPE', 'PRODUCT', 'MONEY']
        for entity_type in important_entities:
            if entity_type not in entity_analysis['entity_density']:
                entity_analysis['missing_entities'].append(entity_type)
        
        return entity_analysis

    def _analyze_competitive_position(self, audit_data: dict) -> Dict[str, Any]:
        """Analyze competitive positioning opportunities"""
        return {
            'market_gaps': [],
            'content_opportunities': [],
            'technical_advantages': []
        }

    def _calculate_priority_matrix(self, analysis: Dict[str, Any]) -> Dict[str, int]:
        """Calculate priority scores for different improvement areas"""
        priorities = {}
        
        # High priority: Technical issues that block indexing
        if analysis['content_issues']['missing_h1_pages']:
            priorities['fix_missing_h1'] = 90
        
        if analysis['content_issues']['thin_content_pages']:
            priorities['improve_thin_content'] = 85
        
        # Medium-high priority: AI visibility improvements
        if analysis['ai_visibility_gaps']['visibility_score'] < 50:
            priorities['improve_ai_visibility'] = 80
        
        # Medium priority: Content quality improvements
        if analysis['content_issues']['weak_content_pages']:
            priorities['enhance_content_quality'] = 70
        
        # Lower priority: Technical optimizations
        if analysis['technical_issues']['heading_structure_issues']:
            priorities['fix_heading_structure'] = 60
        
        return priorities

    def generate_smart_actions(self, audit_data: dict) -> Dict[str, Any]:
        """Generate smart, targeted actions based on deep audit analysis"""
        
        # Perform deep analysis
        analysis = self.analyze_audit_deep(audit_data)
        
        # Generate rule-based actions
        rule_actions = self._generate_rule_based_actions(analysis, audit_data)
        
        # Generate AI-enhanced actions
        ai_actions = self._generate_ai_enhanced_actions(analysis, audit_data)
        
        # Combine and prioritize
        all_actions = rule_actions + ai_actions
        prioritized_actions = self._prioritize_actions(all_actions, analysis['priority_matrix'])
        
        return {
            'ok': True,
            'actions': prioritized_actions[:15],  # Top 15 actions
            'analysis_summary': self._create_analysis_summary(analysis),
            'total_issues_found': len(all_actions)
        }

    def _generate_rule_based_actions(self, analysis: Dict[str, Any], audit_data: dict) -> List[Dict[str, Any]]:
        """Generate rule-based actions from analysis"""
        actions = []
        
        # Content issues
        for page_info in analysis['content_issues']['thin_content_pages']:
            actions.append({
                'type': 'content',
                'task': f"توسيع المحتوى في الصفحة: {page_info['url']} (حاليًا {page_info['word_count']} كلمة فقط)",
                'priority': 'high',
                'impact': 'high',
                'effort': 'medium',
                'specific_url': page_info['url'],
                'current_state': f"{page_info['word_count']} كلمة",
                'target_state': "500+ كلمة مع محتوى قيم ومفيد"
            })
        
        for url in analysis['content_issues']['missing_h1_pages']:
            actions.append({
                'type': 'technical',
                'task': f"إضافة وسم H1 رئيسي للصفحة: {url}",
                'priority': 'high',
                'impact': 'high',
                'effort': 'low',
                'specific_url': url,
                'current_state': "لا يوجد وسم H1",
                'target_state': "وسم H1 واضح يصف محتوى الصفحة"
            })
        
        for page_info in analysis['content_issues']['weak_content_pages']:
            if page_info['issue'] == 'multiple_h1':
                actions.append({
                    'type': 'technical',
                    'task': f"إصلاح تعدد وسوم H1 في الصفحة: {page_info['url']} (يوجد {page_info['count']} وسوم H1)",
                    'priority': 'medium',
                    'impact': 'medium',
                    'effort': 'low',
                    'specific_url': page_info['url'],
                    'current_state': f"{page_info['count']} وسوم H1",
                    'target_state': "وسم H1 واحد فقط"
                })
        
        # Technical issues
        for issue in analysis['technical_issues']['heading_structure_issues']:
            actions.append({
                'type': 'technical',
                'task': f"إصلاح تسلسل العناوين في {issue['url']} (قفز من H{issue['from_level']} إلى H{issue['to_level']})",
                'priority': 'medium',
                'impact': 'medium',
                'effort': 'low',
                'specific_url': issue['url'],
                'current_state': f"تسلسل غير صحيح للعناوين",
                'target_state': "تسلسل منطقي للعناوين H1→H2→H3"
            })
        
        # AI Visibility issues
        if analysis['ai_visibility_gaps']['visibility_score'] < 30:
            actions.append({
                'type': 'ai_visibility',
                'task': f"تحسين الظهور في الذكاء الاصطناعي - النتيجة الحالية {analysis['ai_visibility_gaps']['visibility_score']:.0f}%",
                'priority': 'high',
                'impact': 'high',
                'effort': 'high',
                'current_state': f"ظهور ضعيف ({analysis['ai_visibility_gaps']['visibility_score']:.0f}%)",
                'target_state': "ظهور قوي (80%+) في نتائج الذكاء الاصطناعي"
            })
        
        # Entity optimization
        if analysis['entity_opportunities']['brand_mentions'] < 3:
            actions.append({
                'type': 'content',
                'task': f"زيادة ذكر اسم العلامة التجارية في المحتوى (حاليًا {analysis['entity_opportunities']['brand_mentions']} مرات فقط)",
                'priority': 'medium',
                'impact': 'medium',
                'effort': 'low',
                'current_state': f"{analysis['entity_opportunities']['brand_mentions']} إشارات للعلامة التجارية",
                'target_state': "10+ إشارات طبيعية ومتنوعة للعلامة التجارية"
            })
        
        return actions

    def _generate_ai_enhanced_actions(self, analysis: Dict[str, Any], audit_data: dict) -> List[Dict[str, Any]]:
        """Generate AI-enhanced strategic actions"""
        
        if not (self.groq_client or self.openai_client):
            return []
        
        # Prepare context for AI
        context = self._prepare_ai_context(analysis, audit_data)
        
        prompt = f"""
        أنت خبير SEO و GEO متخصص في تحسين المواقع للذكاء الاصطناعي. حلل البيانات التالية واقترح 5 إجراءات استراتيجية متقدمة:

        معلومات الموقع:
        - العلامة التجارية: {audit_data.get('org_name', 'غير محدد')}
        - عدد الصفحات: {analysis['site_info']['total_pages']}
        - نتيجة الظهور في AI: {analysis['ai_visibility_gaps']['visibility_score']:.0f}%
        - الصفحات ضعيفة المحتوى: {len(analysis['content_issues']['thin_content_pages'])}
        - المشاكل التقنية: {len(analysis['technical_issues']['heading_structure_issues'])}

        {context}

        اكتب 5 إجراءات استراتيجية متقدمة بالعربية تركز على:
        1. تحسين الظهور في الذكاء الاصطناعي (GEO)
        2. تحسين جودة المحتوى للمستخدم والروبوتات
        3. بناء السلطة والثقة
        4. التحسين التقني المتقدم
        5. استراتيجية المحتوى طويلة المدى

        الصيغة المطلوبة:
        {{
          "actions": [
            {{
              "type": "strategy|content|technical|authority|ai_visibility",
              "task": "وصف مفصل للإجراء بالعربية",
              "priority": "high|medium|low",
              "impact": "high|medium|low",
              "effort": "high|medium|low",
              "timeline": "فوري|أسبوع|شهر|3 أشهر",
              "expected_result": "النتيجة المتوقعة"
            }}
          ]
        }}
        """
        
        try:
            if self.groq_client:
                response = self.groq_client.chat.completions.create(
                    model=os.getenv('GROQ_MODEL', 'llama-3.3-70b-versatile'),
                    messages=[
                        {'role': 'system', 'content': 'أنت خبير SEO و GEO متخصص. أجب بـ JSON صالح فقط.'},
                        {'role': 'user', 'content': prompt}
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.3
                )
                ai_response = response.choices[0].message.content
            elif self.openai_client:
                response = self.openai_client.chat.completions.create(
                    model=os.getenv('OPENAI_MODEL', 'gpt-4o-mini'),
                    messages=[
                        {'role': 'system', 'content': 'أنت خبير SEO و GEO متخصص. أجب بـ JSON صالح فقط.'},
                        {'role': 'user', 'content': prompt}
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.3
                )
                ai_response = response.choices[0].message.content
            
            parsed_response = json.loads(ai_response)
            return parsed_response.get('actions', [])
            
        except Exception as e:
            print(f"AI action generation error: {e}")
            return []

    def _prepare_ai_context(self, analysis: Dict[str, Any], audit_data: dict) -> str:
        """Prepare context for AI analysis"""
        context_parts = []
        
        # Add page type distribution
        page_types = analysis['site_info']['page_types']
        if page_types:
            context_parts.append(f"أنواع الصفحات: {', '.join([f'{k}: {v}' for k, v in page_types.items()])}")
        
        # Add entity information
        entity_density = analysis['entity_opportunities']['entity_density']
        if entity_density:
            top_entities = sorted(entity_density.items(), key=lambda x: x[1], reverse=True)[:3]
            context_parts.append(f"أهم الكيانات المستخرجة: {', '.join([f'{k}: {v}' for k, v in top_entities])}")
        
        return '\n'.join(context_parts)

    def _prioritize_actions(self, actions: List[Dict[str, Any]], priority_matrix: Dict[str, int]) -> List[Dict[str, Any]]:
        """Prioritize actions based on impact, effort, and priority matrix"""
        
        def calculate_score(action):
            # Base priority score
            priority_scores = {'high': 100, 'medium': 70, 'low': 40}
            impact_scores = {'high': 50, 'medium': 30, 'low': 10}
            effort_scores = {'low': 30, 'medium': 20, 'high': 10}  # Lower effort = higher score
            
            score = priority_scores.get(action.get('priority', 'medium'), 70)
            score += impact_scores.get(action.get('impact', 'medium'), 30)
            score += effort_scores.get(action.get('effort', 'medium'), 20)
            
            return score
        
        # Sort by calculated score
        return sorted(actions, key=calculate_score, reverse=True)

    def _create_analysis_summary(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Create a summary of the analysis for the frontend"""
        return {
            'total_pages_analyzed': analysis['site_info']['total_pages'],
            'critical_issues': len(analysis['content_issues']['missing_h1_pages']) + len(analysis['content_issues']['thin_content_pages']),
            'ai_visibility_score': analysis['ai_visibility_gaps']['visibility_score'],
            'content_quality_score': max(0, 100 - len(analysis['content_issues']['thin_content_pages']) * 20),
            'technical_health_score': max(0, 100 - len(analysis['technical_issues']['heading_structure_issues']) * 10),
            'top_priorities': list(analysis['priority_matrix'].keys())[:3]
        }


def generate_smart_action_plan(audit_data: dict, api_keys: dict = None) -> dict:
    """Main entry point for smart action generation"""
    engine = SmartActionEngine(api_keys)
    return engine.generate_smart_actions(audit_data)