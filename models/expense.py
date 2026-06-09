from database.db import get_db

class ExpenseModel:
    @staticmethod
    def add_expense(user_id, amount, category, description, date):
        """Adds a new expense for a user."""
        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO expenses (user_id, amount, category, description, date) VALUES (?, ?, ?, ?, ?)",
            (user_id, float(amount), category.strip(), description.strip(), date)
        )
        db.commit()
        return cursor.lastrowid

    @staticmethod
    def get_expense_by_id(expense_id, user_id):
        """Retrieves a single expense check ownership."""
        db = get_db()
        return db.execute(
            "SELECT * FROM expenses WHERE id = ? AND user_id = ?",
            (expense_id, user_id)
        ).fetchone()

    @staticmethod
    def update_expense(expense_id, user_id, amount, category, description, date):
        """Updates an existing expense."""
        db = get_db()
        db.execute(
            "UPDATE expenses SET amount = ?, category = ?, description = ?, date = ? WHERE id = ? AND user_id = ?",
            (float(amount), category.strip(), description.strip(), date, expense_id, user_id)
        ).rowcount
        db.commit()

    @staticmethod
    def delete_expense(expense_id, user_id):
        """Deletes an expense."""
        db = get_db()
        db.execute(
            "DELETE FROM expenses WHERE id = ? AND user_id = ?",
            (expense_id, user_id)
        )
        db.commit()

    @staticmethod
    def get_expenses_by_user(user_id, category=None, start_date=None, end_date=None, search_query=None):
        """Retrieves filtered list of user expenses, ordered by date descending."""
        db = get_db()
        query = "SELECT * FROM expenses WHERE user_id = ?"
        params = [user_id]

        if category:
            query += " AND category = ?"
            params.append(category)

        if start_date:
            query += " AND date >= ?"
            params.append(start_date)

        if end_date:
            query += " AND date <= ?"
            params.append(end_date)

        if search_query:
            query += " AND (description LIKE ? OR category LIKE ?)"
            search_pattern = f"%{search_query}%"
            params.extend([search_pattern, search_pattern])

        query += " ORDER BY date DESC, id DESC"
        return db.execute(query, params).fetchall()

    @staticmethod
    def get_total_expenses(user_id):
        """Gets total expense amount for a user."""
        db = get_db()
        result = db.execute(
            "SELECT SUM(amount) as total FROM expenses WHERE user_id = ?",
            (user_id,)
        ).fetchone()
        return result['total'] if result['total'] is not None else 0.0

    @staticmethod
    def get_category_breakdown(user_id):
        """Gets expenses aggregated by category."""
        db = get_db()
        rows = db.execute(
            "SELECT category, SUM(amount) as total FROM expenses WHERE user_id = ? GROUP BY category ORDER BY total DESC",
            (user_id,)
        ).fetchall()
        return {row['category']: row['total'] for row in rows}

    @staticmethod
    def get_monthly_breakdown(user_id):
        """Gets expenses aggregated by month (YYYY-MM) for trends."""
        db = get_db()
        # In SQLite, substr(date, 1, 7) extracts YYYY-MM
        rows = db.execute(
            "SELECT substr(date, 1, 7) as month, SUM(amount) as total FROM expenses WHERE user_id = ? GROUP BY month ORDER BY month ASC LIMIT 12",
            (user_id,)
        ).fetchall()
        return {row['month']: row['total'] for row in rows}
