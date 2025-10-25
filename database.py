import sqlite3
import secrets
import hashlib
from datetime import datetime, timedelta

DATABASE_FILE = 'subscriptions.db'

def init_database():
    """Initialize the subscription database"""
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    
    # Create subscription codes table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS activation_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            username TEXT,
            created_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            activation_date DATETIME,
            expiry_date DATETIME,
            duration_days INTEGER DEFAULT 30,
            is_active BOOLEAN DEFAULT 1,
            max_uses INTEGER DEFAULT 1,
            current_uses INTEGER DEFAULT 0,
            notes TEXT
        )
    ''')
    
    # Create usage logs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS usage_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT NOT NULL,
            username TEXT,
            action TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            details TEXT
        )
    ''')
    
    conn.commit()
    conn.close()

def generate_activation_code(prefix='SABAA'):
    """Generate a unique activation code"""
    random_part = secrets.token_hex(4).upper()
    return f"{prefix}-{random_part}"

def create_activation_code(duration_days=30, max_uses=1, notes=''):
    """Create a new activation code"""
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    
    code = generate_activation_code()
    
    try:
        cursor.execute('''
            INSERT INTO activation_codes (code, duration_days, max_uses, notes)
            VALUES (?, ?, ?, ?)
        ''', (code, duration_days, max_uses, notes))
        
        conn.commit()
        return code
    except sqlite3.IntegrityError:
        # If code exists, generate a new one
        conn.close()
        return create_activation_code(duration_days, max_uses, notes)
    finally:
        conn.close()

def activate_code(code, username):
    """Activate a code for a user"""
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    
    # Check if code exists and is valid
    cursor.execute('''
        SELECT code, is_active, current_uses, max_uses, duration_days, activation_date
        FROM activation_codes
        WHERE code = ?
    ''', (code,))
    
    result = cursor.fetchone()
    
    if not result:
        conn.close()
        return {'success': False, 'message': 'الكود غير موجود'}
    
    code_val, is_active, current_uses, max_uses, duration_days, activation_date = result
    
    if not is_active:
        conn.close()
        return {'success': False, 'message': 'الكود معطّل من قبل الإدارة'}
    
    if current_uses >= max_uses:
        conn.close()
        return {'success': False, 'message': 'تم استخدام الكود الحد الأقصى من المرات'}
    
    # Check if already activated
    if activation_date:
        # Check if expired
        activation_dt = datetime.fromisoformat(activation_date)
        expiry_dt = activation_dt + timedelta(days=duration_days)
        
        if datetime.now() > expiry_dt:
            conn.close()
            return {'success': False, 'message': 'الكود منتهي الصلاحية'}
        
        # Update username if activating again
        cursor.execute('''
            UPDATE activation_codes
            SET username = ?, current_uses = current_uses + 1
            WHERE code = ?
        ''', (username, code))
    else:
        # First activation
        activation_dt = datetime.now()
        expiry_dt = activation_dt + timedelta(days=duration_days)
        
        cursor.execute('''
            UPDATE activation_codes
            SET username = ?, activation_date = ?, expiry_date = ?, current_uses = 1
            WHERE code = ?
        ''', (username, activation_dt.isoformat(), expiry_dt.isoformat(), code))
    
    # Log the activation
    cursor.execute('''
        INSERT INTO usage_logs (code, username, action, details)
        VALUES (?, ?, ?, ?)
    ''', (code, username, 'activation', 'تفعيل ناجح'))
    
    conn.commit()
    conn.close()
    
    return {
        'success': True,
        'message': 'تم التفعيل بنجاح!',
        'expiry_date': expiry_dt.strftime('%Y-%m-%d')
    }

def check_code_validity(code, username):
    """Check if a code is valid for use"""
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT is_active, activation_date, expiry_date, username
        FROM activation_codes
        WHERE code = ?
    ''', (code,))
    
    result = cursor.fetchone()
    conn.close()
    
    if not result:
        return False
    
    is_active, activation_date, expiry_date, stored_username = result
    
    if not is_active:
        return False
    
    if not activation_date:
        return False
    
    # Check if username matches
    if stored_username != username:
        return False
    
    # Check if expired
    if expiry_date:
        expiry_dt = datetime.fromisoformat(expiry_date)
        if datetime.now() > expiry_dt:
            return False
    
    return True

def get_all_codes():
    """Get all activation codes (for admin panel)"""
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT code, username, created_date, activation_date, expiry_date,
               duration_days, is_active, current_uses, max_uses, notes
        FROM activation_codes
        ORDER BY created_date DESC
    ''')
    
    results = cursor.fetchall()
    conn.close()
    
    codes = []
    for row in results:
        codes.append({
            'code': row[0],
            'username': row[1] or 'غير مفعل',
            'created_date': row[2],
            'activation_date': row[3],
            'expiry_date': row[4],
            'duration_days': row[5],
            'is_active': row[6],
            'current_uses': row[7],
            'max_uses': row[8],
            'notes': row[9] or '',
            'status': 'فعال' if row[6] else 'معطل'
        })
    
    return codes

def toggle_code_status(code):
    """Enable or disable a code"""
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE activation_codes
        SET is_active = NOT is_active
        WHERE code = ?
    ''', (code,))
    
    conn.commit()
    conn.close()
    
    return True

def delete_code(code):
    """Delete a code"""
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM activation_codes WHERE code = ?', (code,))
    cursor.execute('DELETE FROM usage_logs WHERE code = ?', (code,))
    
    conn.commit()
    conn.close()
    
    return True

def get_usage_stats():
    """Get usage statistics"""
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    
    cursor.execute('SELECT COUNT(*) FROM activation_codes')
    total_codes = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM activation_codes WHERE activation_date IS NOT NULL')
    activated_codes = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM activation_codes WHERE is_active = 1')
    active_codes = cursor.fetchone()[0]
    
    cursor.execute('''
        SELECT COUNT(*) FROM activation_codes 
        WHERE expiry_date IS NOT NULL AND datetime(expiry_date) > datetime('now')
    ''')
    valid_codes = cursor.fetchone()[0]
    
    conn.close()
    
    return {
        'total': total_codes,
        'activated': activated_codes,
        'active': active_codes,
        'valid': valid_codes
    }

# Initialize database on import
init_database()
