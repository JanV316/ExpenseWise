import os
from flask import Flask, render_template, redirect, url_for, g
from database import db
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp

def create_app():
    app = Flask(__name__, instance_relative_config=True)
    
    # Configure secrets
    app.config.from_mapping(
        SECRET_KEY=os.environ.get('SECRET_KEY', 'dev-expense-tracker-secret-998811'),
    )
    
    # Initialize SQLite database
    db.init_app(app)
    
    # Ensure instance and database folder exists
    try:
        os.makedirs(os.path.join(app.root_path, 'database'), exist_ok=True)
    except OSError:
        pass
        
    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    
    # Home landing page route
    @app.route('/')
    def home():
        if g.user is not None:
            return redirect(url_for('dashboard.view_dashboard'))
        return render_template('index.html')

    # Initialize the database file and tables on startup
    with app.app_context():
        db.init_db()

    return app

app = create_app()

if __name__ == '__main__':
    app.run(debug=True)
