"""Background worker CLI to process queued jobs from `server.job_queue`.

Run: `python -m server.worker` from project root.
"""
import time
import os
import concurrent.futures
from server import job_queue
from src.main import run_pipeline
from server import ai_visibility, ai_analysis, geo_services
import json
import os
from pathlib import Path

OUTPUT_DIR = Path(os.environ.get('OUTPUT_DIR', str(Path(__file__).resolve().parent.parent / 'output')))
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def _run_visibility(org_name, queries, perplexity_key, openai_key):
    """Run AI visibility check. Called in a thread with hard timeout."""
    if perplexity_key:
        result = ai_visibility.check_perplexity(org_name, queries)
        if result.get('enabled'):
            return result
    if openai_key:
        return ai_visibility.check_openai_visibility(org_name, queries)
    return {'enabled': False, 'reason': 'no AI keys configured', 'results': []}


def process_job(job):
    jid = job['id']
    # ensure job is claimed
    claimed = job_queue.claim_job(jid)
    if not claimed:
        print(f"Job {jid} not pending; skipping")
        return
    job_queue.update_job(jid, progress={'stage':'started', 'percent':0})
    try:
        out_dir = OUTPUT_DIR / f'job-{jid}'
        out_dir.mkdir(parents=True, exist_ok=True)

        job_queue.update_job(jid, progress={'stage':'crawling', 'percent':10})
        res = run_pipeline(job['url'], job['org_name'], job['org_url'], max_pages=job.get('max_pages',3), output_dir=out_dir)

        # attach AI visibility
        job_queue.update_job(jid, progress={'stage':'ai_visibility', 'percent':50})

        # resolve org_name early so queries can use it
        _raw_name = job.get('org_name','') or ''
        if not _raw_name or _raw_name in ('Company', 'تحليل سريع', 'quick'):
            try:
                from urllib.parse import urlparse as _up
                _raw_name = _up(job.get('url','')).netloc.replace('www.','').split('.')[0].title()
            except Exception:
                _raw_name = 'Company'
        org_name = _raw_name

        queries = [f"What is {org_name}?", f"Best services by {org_name}", f"{org_name} reviews"]

        # ── AI visibility with hard 30-second timeout ───────────────────
        perf = {'enabled': False, 'reason': 'timeout or no key', 'results': []}
        perplexity_key = os.getenv('PERPLEXITY_KEY')
        openai_key = os.getenv('OPENAI_API_KEY')

        if perplexity_key or openai_key:
            try:
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as _ex:
                    future = _ex.submit(
                        _run_visibility,
                        job['org_name'], queries, perplexity_key, openai_key
                    )
                    perf = future.result(timeout=30)
            except concurrent.futures.TimeoutError:
                print(f'[worker] ai_visibility timed out for job {jid}, continuing')
                perf = {'enabled': False, 'reason': 'timed out after 30s', 'results': []}
            except Exception as _vis_err:
                print(f'[worker] ai_visibility error for job {jid}: {_vis_err}')
                perf = {'enabled': False, 'reason': str(_vis_err), 'results': []}

        # write combined audit file
        audit_path = out_dir / 'audit.json'
        with open(audit_path, 'r', encoding='utf-8') as f:
            audit = json.load(f)
        audit['ai_visibility'] = perf
        
        # Store industry override if provided
        if job.get('industry_override'):
            audit['industry_override'] = job['industry_override']
        
        # ═══════════════════════════════════════════════════════════
        # RUN ALL QUALITY CHECKS
        # ═══════════════════════════════════════════════════════════
        
        # 1. Extract Keywords
        job_queue.update_job(jid, progress={'stage':'extracting_keywords', 'percent':55})
        try:
            from server import keyword_engine
            keywords = keyword_engine.extract_keywords_from_audit(audit, top_n=40)
            audit['keywords'] = keywords
            audit['keywords_count'] = len(keywords)
            print(f" [Job {jid}] Extracted {len(keywords)} keywords")
        except Exception as e:
            print(f" [Job {jid}] Keyword extraction failed: {e}")
            audit['keywords'] = []
            audit['keywords_count'] = 0
        
        # 2. Mobile-Friendly Check
        job_queue.update_job(jid, progress={'stage':'checking_mobile', 'percent':60})
        try:
            from server import mobile_checker
            mobile_result = mobile_checker.get_mobile_score_from_pagespeed(job['url'])
            audit['mobile_score'] = mobile_result.get('score', 0)
            audit['mobile_issues'] = mobile_result.get('issues', [])
            print(f" [Job {jid}] Mobile score: {mobile_result.get('score', 0)}/100")
        except Exception as e:
            print(f"⚠️ [Job {jid}] Mobile check failed: {e}")
            audit['mobile_score'] = 0
            audit['mobile_issues'] = []
        
        # 3. Generate Schema
        job_queue.update_job(jid, progress={'stage':'generating_schema', 'percent':65})
        try:
            from server import schema_generator
            schemas = schema_generator.generate_all_schemas(audit)
            schema_html = schema_generator.format_schema_for_html(schemas)
            
            schema_path = out_dir / 'schema.jsonld'
            with open(schema_path, 'w', encoding='utf-8') as f:
                f.write(schema_html)
            
            audit['schema_types'] = list(schemas.keys())
            audit['schema_count'] = len(schemas)
            print(f"✅ [Job {jid}] Generated {len(schemas)} schema types")
        except Exception as e:
            print(f"⚠️ [Job {jid}] Schema generation failed: {e}")
            audit['schema_types'] = []
            audit['schema_count'] = 0
        
        # 4. Generate Meta Descriptions
        job_queue.update_job(jid, progress={'stage':'generating_meta', 'percent':70})
        try:
            from server import meta_generator
            meta_results = meta_generator.generate_meta_descriptions_for_audit(audit, {})
            audit['meta_descriptions'] = meta_results
            audit['meta_score'] = len([r for r in meta_results if r.get('generated')])
            print(f"✅ [Job {jid}] Generated {audit['meta_score']} meta descriptions")
        except Exception as e:
            print(f"⚠️ [Job {jid}] Meta generation failed: {e}")
            audit['meta_descriptions'] = []
            audit['meta_score'] = 0
        
        # Save enhanced audit before analysis
        with open(audit_path, 'w', encoding='utf-8') as f:
            json.dump(audit, f, ensure_ascii=False, indent=2)

        job_queue.update_job(jid, progress={'stage':'analysis', 'percent':75})
        # run analysis and compute geo score
        pages = audit.get('pages', [])
        # filter out hacked/spam pages before analysis
        spam_words = ['gacor','situs','slot','casino','deposit','qris','togel','poker','judi','betting']
        pages = [p for p in pages if not any(w in (p.get('title') or '').lower() for w in spam_words)]
        org_name = job['org_name'] or audit.get('org_name', org_name)
        # update audit with resolved name
        if org_name and org_name != audit.get('org_name'):
            audit['org_name'] = org_name
        
        # Get API keys from environment
        api_keys = {
            'OPENAI_API_KEY': os.getenv('OPENAI_API_KEY'),
            'GROQ_API_KEY': os.getenv('GROQ_API_KEY'),
            'SERPAPI_KEY': os.getenv('SERPAPI_KEY'),
            'ZENSERP_KEY': os.getenv('ZENSERP_KEY')
        }
        
        # Run real search queries to get rankings
        searches = []
        core_queries = [f"{org_name}", f"{org_name} review"]
        for cq in core_queries[:2]:
            s_res = geo_services._serp_api_search(cq, api_key=api_keys.get('SERPAPI_KEY'))
            if not s_res or 'error' in s_res:
                s_res = geo_services._zenserp_search(cq, api_key=api_keys.get('ZENSERP_KEY'))
            if s_res and 'error' not in s_res:
                searches.append(s_res)
        
        # Get competitor insights
        comp_insight = {}
        try:
            industry_override = audit.get('industry_override')
            comp_insight = geo_services.get_competitor_insights(
                org_name, 
                job.get('url'), 
                api_keys=api_keys,
                industry_override=industry_override
            )
        except Exception as e:
            print(f"Competitor insight error: {e}")
        
        analysis = ai_analysis.analyze_pages(pages, api_keys=api_keys)
        
        # Calculate v2 visibility score with real data
        ai_mentions = perf.get('mentions', 0) if perf else 0
        total_queries = perf.get('total_queries', 1) if perf else 1
        traffic_est = comp_insight.get('monthly_visits', 'unknown')
        
        geo_v2 = geo_services.calculate_visibility_score_v2(
            org_name, searches, ai_mentions, total_queries, traffic_est
        )
        
        geo = ai_analysis.compute_geo_score(pages, audit=audit, ai_visibility=audit.get('ai_visibility'))
        geo['v2'] = geo_v2
        
        out = { 'analysis': analysis, 'geo_score': geo, 'competitor_insight': comp_insight }
        
        analysis_path = out_dir / 'analysis.json'
        with open(analysis_path, 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, indent=2)

        # Update the main audit.json and analysis.json so UI `/api/results` sees the latest job
        try:
            main_out = out_dir.parent
            with open(main_out / 'audit.json', 'w', encoding='utf-8') as m_audit:
                m_audit.write(audit_path.read_text(encoding='utf-8'))
            with open(main_out / 'analysis.json', 'w', encoding='utf-8') as m_ana:
                m_ana.write(analysis_path.read_text(encoding='utf-8'))
        except Exception as copy_err:
            print(f"Failed to copy job results to main output dir: {copy_err}")

        job_queue.update_job(jid, status='completed', progress={'stage':'done','percent':100}, result_path=str(out_dir))

        # Clear cache to ensure fresh data is served
        try:
            from server.cache_manager import invalidate_job_cache, invalidate_results_cache, invalidate_url_cache
            invalidate_job_cache(jid)
            invalidate_results_cache()
            invalidate_url_cache(job.get('url', ''))
            print(f'[worker] Cache invalidated for job {jid}')
        except Exception as cache_err:
            print(f'Cache invalidation error (non-fatal): {cache_err}')

        # ── Save tracking snapshots & check alerts ────────────────────────
        try:
            from server.advanced_features import (
                save_keyword_snapshot, save_geo_score_snapshot, check_and_create_alerts
            )
            from server.keyword_engine import extract_keywords_from_audit
            kws = extract_keywords_from_audit({'pages': pages}, top_n=30, enrich=False)
            save_keyword_snapshot(jid, job.get('url', ''), kws if isinstance(kws, list) else kws.get('top_keywords', []))
            save_geo_score_snapshot(jid, job.get('url', ''), geo)
            check_and_create_alerts(jid, job.get('url', ''), geo)
        except Exception as track_err:
            print(f'Tracking error (non-fatal): {track_err}')
    except Exception as e:
        job_queue.update_job(jid, status='failed', progress={'stage':'error','error': str(e)})


def run_worker(poll_interval=3):
    print('Worker started, polling for jobs...')
    while True:
        job = job_queue.claim_next_job()
        if job:
            try:
                print('Processing job', job['id'])
                process_job(job)
            except Exception as e:
                print('Error processing job', job['id'], e)
        else:
            time.sleep(poll_interval)


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('--job-id', type=int, help='Process a single job id (claim and run)')
    p.add_argument('--poll', type=float, default=3.0, help='Poll interval for worker')
    args = p.parse_args()
    if args.job_id:
        job = job_queue.get_job(args.job_id)
        if not job:
            print('Job not found')
        else:
            process_job(job)
    else:
        run_worker(poll_interval=args.poll)
