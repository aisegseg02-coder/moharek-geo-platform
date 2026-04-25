import os
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Optional, List

DB_PATH = Path(os.environ.get('OUTPUT_DIR', './output')) / 'support.db'

def init_support_db():
    """Initialize support database"""
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("""CREATE TABLE IF NOT EXISTS support_tickets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        subject TEXT NOT NULL,
        description TEXT NOT NULL,
        category TEXT NOT NULL,
        priority TEXT DEFAULT 'medium',
        status TEXT DEFAULT 'open',
        assigned_to INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        resolved_at TIMESTAMP
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS ticket_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticket_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        message TEXT NOT NULL,
        attachment_url TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS knowledge_base (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        category TEXT NOT NULL,
        tags TEXT,
        views INTEGER DEFAULT 0,
        helpful_count INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS faq (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question TEXT NOT NULL,
        answer TEXT NOT NULL,
        category TEXT NOT NULL,
        order_index INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")
    conn.commit()
    conn.close()

def create_ticket(user_id: int, subject: str, description: str, category: str, 
                 priority: str = 'medium') -> int:
    """Create support ticket"""
    init_support_db()
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.execute(
        """INSERT INTO support_tickets (user_id, subject, description, category, priority)
           VALUES (?, ?, ?, ?, ?)""",
        (user_id, subject, description, category, priority)
    )
    ticket_id = cur.lastrowid
    conn.commit()
    conn.close()
    return ticket_id

def get_ticket(ticket_id: int) -> dict:
    """Get ticket details"""
    init_support_db()
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    
    row = conn.execute(
        "SELECT * FROM support_tickets WHERE id = ?",
        (ticket_id,)
    ).fetchone()
    conn.close()
    
    if row:
        return dict(row)
    return None

def get_user_tickets(user_id: int, status: Optional[str] = None) -> List[dict]:
    """Get user's tickets"""
    init_support_db()
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    
    query = "SELECT * FROM support_tickets WHERE user_id = ?"
    params = [user_id]
    
    if status:
        query += " AND status = ?"
        params.append(status)
    
    query += " ORDER BY created_at DESC"
    
    rows = conn.execute(query, params).fetchall()
    conn.close()
    
    return [dict(r) for r in rows]

def add_ticket_message(ticket_id: int, user_id: int, message: str, 
                      attachment_url: Optional[str] = None) -> int:
    """Add message to ticket"""
    init_support_db()
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.execute(
        """INSERT INTO ticket_messages (ticket_id, user_id, message, attachment_url)
           VALUES (?, ?, ?, ?)""",
        (ticket_id, user_id, message, attachment_url)
    )
    msg_id = cur.lastrowid
    
    # Update ticket updated_at
    conn.execute(
        "UPDATE support_tickets SET updated_at = ? WHERE id = ?",
        (datetime.utcnow(), ticket_id)
    )
    conn.commit()
    conn.close()
    return msg_id

def get_ticket_messages(ticket_id: int) -> List[dict]:
    """Get ticket messages"""
    init_support_db()
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    
    rows = conn.execute(
        "SELECT * FROM ticket_messages WHERE ticket_id = ? ORDER BY created_at ASC",
        (ticket_id,)
    ).fetchall()
    conn.close()
    
    return [dict(r) for r in rows]

def update_ticket_status(ticket_id: int, status: str) -> bool:
    """Update ticket status"""
    init_support_db()
    conn = sqlite3.connect(str(DB_PATH))
    
    resolved_at = datetime.utcnow() if status == 'resolved' else None
    
    conn.execute(
        "UPDATE support_tickets SET status = ?, updated_at = ?, resolved_at = ? WHERE id = ?",
        (status, datetime.utcnow(), resolved_at, ticket_id)
    )
    conn.commit()
    conn.close()
    return True

def assign_ticket(ticket_id: int, admin_id: int) -> bool:
    """Assign ticket to admin"""
    init_support_db()
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute(
        "UPDATE support_tickets SET assigned_to = ?, updated_at = ? WHERE id = ?",
        (admin_id, datetime.utcnow(), ticket_id)
    )
    conn.commit()
    conn.close()
    return True

def get_open_tickets() -> List[dict]:
    """Get all open tickets"""
    init_support_db()
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    
    rows = conn.execute(
        """SELECT * FROM support_tickets 
           WHERE status IN ('open', 'in_progress')
           ORDER BY priority DESC, created_at ASC"""
    ).fetchall()
    conn.close()
    
    return [dict(r) for r in rows]

def add_kb_article(title: str, content: str, category: str, tags: str = '') -> int:
    """Add knowledge base article"""
    init_support_db()
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.execute(
        """INSERT INTO knowledge_base (title, content, category, tags)
           VALUES (?, ?, ?, ?)""",
        (title, content, category, tags)
    )
    article_id = cur.lastrowid
    conn.commit()
    conn.close()
    return article_id

def get_kb_articles(category: Optional[str] = None) -> List[dict]:
    """Get knowledge base articles"""
    init_support_db()
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    
    query = "SELECT * FROM knowledge_base"
    params = []
    
    if category:
        query += " WHERE category = ?"
        params.append(category)
    
    query += " ORDER BY views DESC"
    
    rows = conn.execute(query, params).fetchall()
    conn.close()
    
    return [dict(r) for r in rows]

def search_kb(search_term: str) -> List[dict]:
    """Search knowledge base"""
    init_support_db()
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    
    rows = conn.execute(
        """SELECT * FROM knowledge_base 
           WHERE title LIKE ? OR content LIKE ? OR tags LIKE ?
           ORDER BY views DESC""",
        (f'%{search_term}%', f'%{search_term}%', f'%{search_term}%')
    ).fetchall()
    conn.close()
    
    return [dict(r) for r in rows]

def increment_kb_views(article_id: int) -> bool:
    """Increment article views"""
    init_support_db()
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute(
        "UPDATE knowledge_base SET views = views + 1 WHERE id = ?",
        (article_id,)
    )
    conn.commit()
    conn.close()
    return True

def mark_kb_helpful(article_id: int) -> bool:
    """Mark article as helpful"""
    init_support_db()
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute(
        "UPDATE knowledge_base SET helpful_count = helpful_count + 1 WHERE id = ?",
        (article_id,)
    )
    conn.commit()
    conn.close()
    return True

def add_faq(question: str, answer: str, category: str) -> int:
    """Add FAQ"""
    init_support_db()
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.execute(
        """INSERT INTO faq (question, answer, category)
           VALUES (?, ?, ?)""",
        (question, answer, category)
    )
    faq_id = cur.lastrowid
    conn.commit()
    conn.close()
    return faq_id

def get_faqs(category: Optional[str] = None) -> List[dict]:
    """Get FAQs"""
    init_support_db()
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    
    query = "SELECT * FROM faq"
    params = []
    
    if category:
        query += " WHERE category = ?"
        params.append(category)
    
    query += " ORDER BY order_index ASC"
    
    rows = conn.execute(query, params).fetchall()
    conn.close()
    
    return [dict(r) for r in rows]

def get_ticket_stats() -> dict:
    """Get support statistics"""
    init_support_db()
    conn = sqlite3.connect(str(DB_PATH))
    
    total = conn.execute("SELECT COUNT(*) FROM support_tickets").fetchone()[0]
    open_tickets = conn.execute("SELECT COUNT(*) FROM support_tickets WHERE status = 'open'").fetchone()[0]
    in_progress = conn.execute("SELECT COUNT(*) FROM support_tickets WHERE status = 'in_progress'").fetchone()[0]
    resolved = conn.execute("SELECT COUNT(*) FROM support_tickets WHERE status = 'resolved'").fetchone()[0]
    
    conn.close()
    
    return {
        'total': total,
        'open': open_tickets,
        'in_progress': in_progress,
        'resolved': resolved,
        'resolution_rate': round((resolved / total * 100) if total > 0 else 0, 2)
    }

# Initialize on import
try:
    init_support_db()
except Exception:
    pass
