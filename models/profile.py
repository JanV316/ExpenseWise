from database.db import get_db

class ProfileModel:
    @staticmethod
    def get_profile(user_id):
        """Retrieves user's profile details. Returns default dict if not found."""
        db = get_db()
        row = db.execute(
            "SELECT * FROM user_profiles WHERE user_id = ?",
            (user_id,)
        ).fetchone()
        
        if row:
            return {
                'user_id': row['user_id'],
                'income_source': row['income_source'],
                'income_type': row['income_type'],
                'dependents': row['dependents']
            }
        
        return {
            'user_id': user_id,
            'income_source': 'Salary',
            'income_type': 'individual',
            'dependents': 0
        }

    @staticmethod
    def save_profile(user_id, income_source, income_type, dependents):
        """Saves or updates user's profile details."""
        db = get_db()
        db.execute(
            "INSERT OR REPLACE INTO user_profiles (user_id, income_source, income_type, dependents) VALUES (?, ?, ?, ?)",
            (user_id, income_source.strip(), income_type.strip(), int(dependents))
        )
        db.commit()
