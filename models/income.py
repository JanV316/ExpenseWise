from database.db import get_db

class IncomeModel:
    @staticmethod
    def add_income(user_id, amount, source, date):
        """Adds a new income for a user."""
        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO income (user_id, amount, source, date) VALUES (?, ?, ?, ?)",
            (user_id, float(amount), source.strip(), date)
        )
        db.commit()
        return cursor.lastrowid

    @staticmethod
    def get_income_by_user(user_id):
        """Retrieves list of user income, ordered by date descending."""
        db = get_db()
        return db.execute(
            "SELECT * FROM income WHERE user_id = ? ORDER BY date DESC, id DESC",
            (user_id,)
        ).fetchall()

    @staticmethod
    def get_income_by_id(income_id, user_id):
        """Retrieves a single income check ownership."""
        db = get_db()
        return db.execute(
            "SELECT * FROM income WHERE id = ? AND user_id = ?",
            (income_id, user_id)
        ).fetchone()

    @staticmethod
    def update_income(income_id, user_id, amount, source, date):
        """Updates an existing income record."""
        db = get_db()
        db.execute(
            "UPDATE income SET amount = ?, source = ?, date = ? WHERE id = ? AND user_id = ?",
            (float(amount), source.strip(), date, income_id, user_id)
        )
        db.commit()

    @staticmethod
    def delete_income(income_id, user_id):
        """Deletes an income record."""
        db = get_db()
        db.execute(
            "DELETE FROM income WHERE id = ? AND user_id = ?",
            (income_id, user_id)
        )
        db.commit()

    @staticmethod
    def get_total_income(user_id):
        """Gets total income amount for a user."""
        db = get_db()
        result = db.execute(
            "SELECT SUM(amount) as total FROM income WHERE user_id = ?",
            (user_id,)
        ).fetchone()
        return result['total'] if result['total'] is not None else 0.0

    @staticmethod
    def get_monthly_breakdown(user_id):
        """Gets income aggregated by month (YYYY-MM) for trends."""
        db = get_db()
        rows = db.execute(
            "SELECT substr(date, 1, 7) as month, SUM(amount) as total FROM income WHERE user_id = ? GROUP BY month ORDER BY month ASC LIMIT 12",
            (user_id,)
        ).fetchall()
        return {row['month']: row['total'] for row in rows}

