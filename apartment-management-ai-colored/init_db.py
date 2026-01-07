
from config import DATABASE_URL
from db import get_conn, init_schema

if __name__ == "__main__":
    conn = get_conn(DATABASE_URL)
    init_schema(conn)
    print(f"Database initialized at: {DATABASE_URL}")
