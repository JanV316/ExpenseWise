import os
import sqlite3
from flask import g, current_app

DATABASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(DATABASE_DIR, 'expense_tracker.db')

def get_db():
    """Returns a database connection. Reuses the connection for the same request."""
    if 'db' not in g:
        g.db = sqlite3.connect(
            DATABASE_PATH,
            detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row

    return g.db

def close_db(e=None):
    """Closes the database connection if it exists for this request."""
    db = g.pop('db', None)

    if db is not None:
        db.close()

def init_db():
    """Initializes the database using the schema.sql script."""
    db = sqlite3.connect(DATABASE_PATH)
    schema_path = os.path.join(DATABASE_DIR, 'schema.sql')
    
    with open(schema_path, 'r', encoding='utf-8') as f:
        db.executescript(f.read())
        
    db.commit()
    db.close()
    print("Database initialized successfully.")

def init_app(app):
    """Registers database teardown hook with the Flask app."""
    app.teardown_appcontext(close_db)
