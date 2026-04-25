import os
import sqlite3
import qrcode
import io
import base64
from pathlib import Path
from datetime import datetime, timedelta
import pyotp
from typing import Optional, Tuple

DB_PATH = Path(os.environ.get('OUTPUT_DIR', './output')) / 'security.db'

def init_2fa_db():
    """Initialize 2FA database"""
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("""CREATE TABLE IF NOT EXISTS two_factor_auth (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL UNIQUE,
        secret TEXT NOT NULL,
        enabled BOOLEAN DEFAULT 0,
        backup_codes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        last_used TIMESTAMP
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS login_attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        ip_address TEXT,
        success BOOLEAN,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")
    conn.commit()
    conn.close()

def generate_secret(user_id: int, user_email: str) -> Tuple[str, str]:
    """Generate TOTP secret and QR code"""
    init_2fa_db()
    
    # Generate secret
    secret = pyotp.random_base32()
    
    # Create provisioning URI for QR code
    totp = pyotp.TOTP(secret)
    uri = totp.provisioning_uri(
        name=user_email,
        issuer_name='Moharek GEO Platform'
    )
    
    # Generate QR code
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(uri)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to base64
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    qr_code_base64 = base64.b64encode(buffer.getvalue()).decode()
    
    return secret, f"data:image/png;base64,{qr_code_base64}"

def enable_2fa(user_id: int, secret: str) -> bool:
    """Enable 2FA for user"""
    init_2fa_db()
    conn = sqlite3.connect(str(DB_PATH))
    
    # Generate backup codes
    backup_codes = [pyotp.random_base32()[:8] for _ in range(10)]
    backup_codes_str = ','.join(backup_codes)
    
    conn.execute(
        """INSERT OR REPLACE INTO two_factor_auth (user_id, secret, enabled, backup_codes)
           VALUES (?, ?, 1, ?)""",
        (user_id, secret, backup_codes_str)
    )
    conn.commit()
    conn.close()
    
    return True

def disable_2fa(user_id: int) -> bool:
    """Disable 2FA for user"""
    init_2fa_db()
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute(
        "UPDATE two_factor_auth SET enabled = 0 WHERE user_id = ?",
        (user_id,)
    )
    conn.commit()
    conn.close()
    return True

def verify_totp(user_id: int, token: str) -> bool:
    """Verify TOTP token"""
    init_2fa_db()
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    
    row = conn.execute(
        "SELECT secret FROM two_factor_auth WHERE user_id = ? AND enabled = 1",
        (user_id,)
    ).fetchone()
    conn.close()
    
    if not row:
        return False
    
    secret = row['secret']
    totp = pyotp.TOTP(secret)
    
    # Verify with 30-second window
    return totp.verify(token, valid_window=1)

def verify_backup_code(user_id: int, code: str) -> bool:
    """Verify backup code and mark as used"""
    init_2fa_db()
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    
    row = conn.execute(
        "SELECT backup_codes FROM two_factor_auth WHERE user_id = ?",
        (user_id,)
    ).fetchone()
    
    if not row:
        conn.close()
        return False
    
    backup_codes = row['backup_codes'].split(',')
    
    if code in backup_codes:
        # Remove used code
        backup_codes.remove(code)
        new_codes = ','.join(backup_codes)
        
        conn.execute(
            "UPDATE two_factor_auth SET backup_codes = ? WHERE user_id = ?",
            (new_codes, user_id)
        )
        conn.commit()
        conn.close()
        return True
    
    conn.close()
    return False

def is_2fa_enabled(user_id: int) -> bool:
    """Check if 2FA is enabled for user"""
    init_2fa_db()
    conn = sqlite3.connect(str(DB_PATH))
    
    row = conn.execute(
        "SELECT enabled FROM two_factor_auth WHERE user_id = ?",
        (user_id,)
    ).fetchone()
    conn.close()
    
    return row and row[0] == 1

def get_backup_codes(user_id: int) -> list:
    """Get remaining backup codes"""
    init_2fa_db()
    conn = sqlite3.connect(str(DB_PATH))
    
    row = conn.execute(
        "SELECT backup_codes FROM two_factor_auth WHERE user_id = ?",
        (user_id,)
    ).fetchone()
    conn.close()
    
    if row and row[0]:
        return row[0].split(',')
    return []

def log_login_attempt(user_id: int, ip_address: str, success: bool) -> bool:
    """Log login attempt"""
    init_2fa_db()
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute(
        """INSERT INTO login_attempts (user_id, ip_address, success)
           VALUES (?, ?, ?)""",
        (user_id, ip_address, success)
    )
    conn.commit()
    conn.close()
    return True

def get_login_history(user_id: int, days: int = 30) -> list:
    """Get login history"""
    init_2fa_db()
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    
    cutoff = datetime.utcnow() - timedelta(days=days)
    
    rows = conn.execute(
        """SELECT * FROM login_attempts 
           WHERE user_id = ? AND timestamp > ?
           ORDER BY timestamp DESC LIMIT 100""",
        (user_id, cutoff)
    ).fetchall()
    conn.close()
    
    return [dict(r) for r in rows]

def detect_suspicious_activity(user_id: int) -> dict:
    """Detect suspicious login activity"""
    init_2fa_db()
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    
    # Get last 24 hours
    cutoff = datetime.utcnow() - timedelta(hours=24)
    
    rows = conn.execute(
        """SELECT ip_address, success FROM login_attempts 
           WHERE user_id = ? AND timestamp > ?
           ORDER BY timestamp DESC""",
        (user_id, cutoff)
    ).fetchall()
    conn.close()
    
    if not rows:
        return {'suspicious': False, 'reason': None}
    
    # Check for multiple failed attempts
    failed_attempts = sum(1 for r in rows if not r['success'])
    if failed_attempts >= 5:
        return {'suspicious': True, 'reason': 'Multiple failed login attempts'}
    
    # Check for multiple IPs
    ips = set(r['ip_address'] for r in rows)
    if len(ips) > 3:
        return {'suspicious': True, 'reason': 'Login from multiple IP addresses'}
    
    return {'suspicious': False, 'reason': None}

# Initialize on import
try:
    init_2fa_db()
except Exception:
    pass
