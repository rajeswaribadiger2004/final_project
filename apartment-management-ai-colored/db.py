
import sqlite3
from contextlib import closing

def get_conn(db_path: str):
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_schema(conn):
    with closing(conn.cursor()) as cur:
        cur.execute('''
            CREATE TABLE IF NOT EXISTS chats(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_name TEXT,
                flat_no TEXT,
                message TEXT NOT NULL,
                response TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        ''')
        cur.execute('''
            CREATE TABLE IF NOT EXISTS feedback(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_name TEXT,
                email TEXT,
                rating INTEGER CHECK(rating BETWEEN 1 AND 5),
                message TEXT NOT NULL,
                sentiment TEXT,
                sentiment_score REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        ''')
        cur.execute('''
            CREATE TABLE IF NOT EXISTS tickets(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_name TEXT,
                flat_no TEXT,
                issue TEXT NOT NULL,
                preferred_time TEXT,
                status TEXT DEFAULT 'Open',
                photo_path TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        ''')
        cur.execute('''
            CREATE TABLE IF NOT EXISTS visitors(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guest_name TEXT NOT NULL,
                phone TEXT,
                visit_time TEXT,
                host_name TEXT,
                flat_no TEXT,
                code TEXT,
                qr_path TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        ''')
        cur.execute('''
            CREATE TABLE IF NOT EXISTS announcements(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                event_time TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        ''')
        conn.commit()

def insert_chat(conn, user_name, flat_no, message, response):
    with closing(conn.cursor()) as cur:
        cur.execute("INSERT INTO chats(user_name, flat_no, message, response) VALUES (?,?,?,?)",
                    (user_name, flat_no, message, response))
        conn.commit()

def insert_feedback(conn, user_name, email, rating, message, sentiment, score):
    with closing(conn.cursor()) as cur:
        cur.execute("INSERT INTO feedback(user_name, email, rating, message, sentiment, sentiment_score) VALUES (?,?,?,?,?,?)",
                    (user_name, email, rating, message, sentiment, score))
        conn.commit()

def fetch_feedback(conn):
    with closing(conn.cursor()) as cur:
        cur.execute("SELECT * FROM feedback ORDER BY created_at DESC")
        return cur.fetchall()

def create_ticket(conn, user_name, flat_no, issue, preferred_time, status='Open', photo_path=None):
    with closing(conn.cursor()) as cur:
        cur.execute("INSERT INTO tickets(user_name, flat_no, issue, preferred_time, status, photo_path) VALUES (?,?,?,?,?,?)",
                    (user_name, flat_no, issue, preferred_time, status, photo_path))
        conn.commit()
        return cur.lastrowid

def list_tickets(conn, q=None, status=None):
    sql = "SELECT * FROM tickets WHERE 1=1"
    params = []
    if q:
        like = f"%{q}%"
        sql += " AND (issue LIKE ? OR user_name LIKE ? OR flat_no LIKE ?)"
        params += [like, like, like]
    if status and status != "All":
        sql += " AND status=?"
        params.append(status)
    sql += " ORDER BY created_at DESC"
    with closing(conn.cursor()) as cur:
        cur.execute(sql, params)
        return cur.fetchall()

def get_ticket(conn, ticket_id):
    with closing(conn.cursor()) as cur:
        cur.execute("SELECT * FROM tickets WHERE id=?", (ticket_id,))
        return cur.fetchone()

def update_ticket_status(conn, ticket_id, status):
    with closing(conn.cursor()) as cur:
        cur.execute("UPDATE tickets SET status=? WHERE id=?", (status, ticket_id))
        conn.commit()

def create_visitor(conn, guest_name, phone, visit_time, host_name, flat_no, code, qr_path):
    with closing(conn.cursor()) as cur:
        cur.execute("INSERT INTO visitors(guest_name, phone, visit_time, host_name, flat_no, code, qr_path) VALUES (?,?,?,?,?,?,?)",
                    (guest_name, phone, visit_time, host_name, flat_no, code, qr_path))
        conn.commit()
        return cur.lastrowid

def get_visitor(conn, visitor_id):
    with closing(conn.cursor()) as cur:
        cur.execute("SELECT * FROM visitors WHERE id=?", (visitor_id,))
        return cur.fetchone()

def list_visitors(conn, q=None):
    sql = "SELECT * FROM visitors WHERE 1=1"
    params = []
    if q:
        like = f"%{q}%"
        sql += " AND (guest_name LIKE ? OR host_name LIKE ? OR flat_no LIKE ?)"
        params += [like, like, like]
    sql += " ORDER BY created_at DESC"
    with closing(conn.cursor()) as cur:
        cur.execute(sql, params)
        return cur.fetchall()

def create_announcement(conn, title, body, event_time):
    with closing(conn.cursor()) as cur:
        cur.execute("INSERT INTO announcements(title, body, event_time) VALUES (?,?,?)",
                    (title, body, event_time))
        conn.commit()
        return cur.lastrowid

def list_announcements(conn):
    with closing(conn.cursor()) as cur:
        cur.execute("SELECT * FROM announcements ORDER BY created_at DESC")
        return cur.fetchall()
