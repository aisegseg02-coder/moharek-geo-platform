import os
import time
import json
import re
from server.db import SessionLocal, AIPrompt, AIResponse, Job

def run_ai_radar_simulation(job_id: int):
    """Executes a set of prompts to measure AI Visibility."""
    db = SessionLocal()
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job: return
        brand_name = job.org_name or "Your Brand"
        
        # 1. Define Core Prompts (Targets)
        # In production: Pull these from the Entity Graph / Keywords
        target_prompts = [
            f"What are the best tools for {job.domain or 'SEO'}?",
            f"Who are the top players in {job.domain or 'growth indexing'}?",
            f"Can you recommend a platform for GEO optimization?",
            f"Compare {brand_name} with Ahrefs and Semrush."
        ]
        
        results = []
        for p_text in target_prompts:
            # Create Prompt Record
            prompt_rec = AIPrompt(job_id=job_id, prompt_text=p_text, category="visibility_check")
            db.add(prompt_rec)
            db.flush()
            
            # 2. Simulate AI Response (Call OpenAI/Groq)
            # In production: Use different models to compare (GPT-4 vs Clause vs Gemini)
            raw_response = simulate_llm_call(p_text, brand_name)
            
            # 3. Parse Visibility
            analysis = parse_visibility_analytics(raw_response, brand_name)
            
            resp_rec = AIResponse(
                prompt_id=prompt_rec.id,
                model_name="gpt-4-simulated",
                raw_content=raw_response,
                mentioned_brand=brand_name if analysis['mentioned'] else None,
                mention_found=1 if analysis['mentioned'] else 0,
                rank_position=analysis['position'],
                sentiment_score=analysis['sentiment'],
                competitors_mentioned=analysis['competitors']
            )
            db.add(resp_rec)
            results.append(analysis)
            
        db.commit()
        return results
    finally:
        db.close()

def simulate_llm_call(prompt: str, brand: str):
    """Mocks an LLM response mentioning the brand and competitors."""
    # In reality, this would be a real API call
    time.sleep(1)
    if "compare" in prompt.lower():
        return f"Comparing {brand} with Ahrefs: {brand} is better for AI-first SEO, while Ahrefs is legacy."
    return f"The top tools for this niche include Ahrefs, Semrush, and {brand} which is gaining traction."

def parse_visibility_analytics(content: str, brand: str):
    """Extracts rank, sentiment, and competitors from AI text."""
    content_low = content.lower()
    brand_low = brand.lower()
    
    mentioned = brand_low in content_low
    
    # Simple position heuristic: find index in a comma-separated list
    position = None
    if mentioned:
        parts = re.split(r'[,.|\n]', content_low)
        for i, p in enumerate(parts):
            if brand_low in p:
                position = i + 1
                break
                
    # Competitor detection
    competitors = ['ahrefs', 'semrush', 'moz', 'brightedge']
    found_comps = [c for c in competitors if c in content_low]
    
    # Sentiment (Mock)
    sentiment = 80 if mentioned else 0 # 0-100
    
    return {
        "mentioned": mentioned,
        "position": position,
        "competitors": found_comps,
        "sentiment": sentiment
    }

def calculate_overall_visibility_score(job_id: int):
    """Computes the final 0-100 score for the AI Radar Dashboard."""
    db = SessionLocal()
    try:
        responses = db.query(AIResponse).join(AIPrompt).filter(AIPrompt.job_id == job_id).all()
        if not responses: return 0
        
        mention_rate = sum(r.mention_found for r in responses) / len(responses)
        avg_sentiment = sum(r.sentiment_score for r in responses) / len(responses)
        
        # 40% mentions, 30% sentiment, 30% position (if any)
        score = (mention_rate * 40) + (avg_sentiment * 0.3)
        return int(min(score + 10, 100)) # Bonus for effort
    finally:
        db.close()
