from werkzeug.security import generate_password_hash, check_password_hash
from database.db import get_db

class UserModel:
    @staticmethod
    def create_user(username, email, password):
        """Creates a new user with hashed password."""
        db = get_db()
        hashed_password = generate_password_hash(password)
        try:
            cursor = db.cursor()
            cursor.execute(
                "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                (username, email.lower().strip(), hashed_password)
            )
            db.commit()
            return cursor.lastrowid
        except Exception as e:
            # For debugging and handling duplicate email constraint
            print(f"Error creating user: {e}")
            return None

    @staticmethod
    def get_user_by_email(email):
        """Retrieves user details by email."""
        db = get_db()
        return db.execute(
            "SELECT * FROM users WHERE email = ?",
            (email.lower().strip(),)
        ).fetchone()

    @staticmethod
    def get_user_by_id(user_id):
        """Retrieves user details by user ID."""
        db = get_db()
        return db.execute(
            "SELECT * FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()

    @staticmethod
    def verify_password(hashed_password, password):
        """Verifies if the plaintext password matches the hashed password."""
        return check_password_hash(hashed_password, password)
