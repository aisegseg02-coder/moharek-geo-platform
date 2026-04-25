import os
import json
import requests
from datetime import datetime
from server.db import SessionLocal, Mention, Action

def _get_sentiment(text: str) -> int:
    """Mock sentiment analysis. Returns score -5 to +5."""
    # In a real app, we'd use a small model or API here.
    text = text.lower()
    negative_words = ['bad', 'expensive', 'slow', 'horrible', 'worst', 'سيء', 'غالي', 'بطيء']
    positive_words = ['good', 'amazing', 'fast', 'best', 'excellent', 'ممتاز', 'سريع', 'رائع']
    
    score = 0
    for word in negative_words:
        if word in text: score -= 2
    for word in positive_words:
        if word in text: score += 2
    return max(-5, min(5, score))

def track_reddit_mentions(brand: str):
    """Simplified Reddit mention tracker via search."""
    db = SessionLocal()
    try:
        # Mocking a real search for now. 
        # In production: use PRAW or search.pushshift.io
        mock_mentions = [
            {
                "source": "Reddit",
                "content": f"I just tried {brand}, it's pretty good but a bit expensive.",
                "url": f"https://reddit.com/r/reviews/comments/mock1"
            },
            {
                "source": "Reddit",
                "content": f"Does anyone know if {brand} is reliable? I need it for my SEO work.",
                "url": f"https://reddit.com/r/seo/comments/mock2"
            }
        ]
        
        for m in mock_mentions:
            sentiment = _get_sentiment(m['content'])
            new_mention = Mention(
                brand=brand,
                source=m['source'],
                content=m['content'],
                url=m['url'],
                sentiment_score=sentiment
            )
            db.add(new_mention)
            
            # Auto-Trigger Action for negative mentions or high-importance alerts
            if sentiment < 0:
                from server.action_engine import generate_action_plan
                # Generate a specific repair action
                new_act = Action(
                    type="reputation",
                    task=f"Respond to negative mention on {m['source']}: {m['url']}",
                    priority_score=90, # High priority for negative PR
                    status='pending'
                )
                db.add(new_act)
                
        db.commit()
    finally:
        db.close()

def track_news_mentions(brand: str):
    """Simplified News/Web mention tracker via GDELT or RSS."""
    db = SessionLocal()
    try:
        # In production: use GDELT API or Google RSS
        mock_news = [
            {
                "source": "News",
                "content": f"New startup {brand} shakes up the AI SEO market with autonomous engines.",
                "url": f"https://techcrunch.mock/article1"
            }
        ]
        
        for n in mock_news:
            sentiment = _get_sentiment(n['content'])
            new_mention = Mention(
                brand=brand,
                source=n['source'],
                content=n['content'],
                url=n['url'],
                sentiment_score=sentiment
            )
            db.add(new_mention)
        db.commit()
    finally:
        db.close()

def run_listening_cycle(brand: str):
    """Runs a full cycle of listening for a brand."""
    print(f"Listening cycle started for: {brand}")
    track_reddit_mentions(brand)
    track_news_mentions(brand)
    return True
