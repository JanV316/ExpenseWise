import functools
from flask import Blueprint, flash, redirect, render_template, request, session, url_for, g
from models.user import UserModel

auth_bp = Blueprint('auth', __name__)

def login_required(view):
    """Decorator to protect routes requiring authentication."""
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for('auth.login'))
        return view(**kwargs)
    return wrapped_view

@auth_bp.before_app_request
def load_logged_in_user():
    """Loads the logged-in user details into g.user before handling request."""
    user_id = session.get('user_id')
    if user_id is None:
        g.user = None
    else:
        # Fetch fresh data from DB to verify user still exists
        g.user = UserModel.get_user_by_id(user_id)
        if g.user is None:
            session.clear()

@auth_bp.route('/register', methods=('GET', 'POST'))
def register():
    """Handles new user registration."""
    if g.user is not None:
        return redirect(url_for('dashboard.view_dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        error = None
        if not username:
            error = 'Username is required.'
        elif not email:
            error = 'Email is required.'
        elif '@' not in email:
            error = 'Invalid email address format.'
        elif not password:
            error = 'Password is required.'
        elif password != confirm_password:
            error = 'Passwords do not match.'
        elif len(password) < 6:
            error = 'Password must be at least 6 characters long.'
            
        if error is None:
            # Check duplicate email
            existing = UserModel.get_user_by_email(email)
            if existing is not None:
                error = 'An account with this email already exists.'
            else:
                user_id = UserModel.create_user(username, email, password)
                if user_id:
                    flash('Registration successful! Please log in.', 'success')
                    return redirect(url_for('auth.login'))
                else:
                    error = 'Registration failed due to a database error.'
                    
        flash(error, 'error')

    return render_template('register.html')

@auth_bp.route('/login', methods=('GET', 'POST'))
def login():
    """Handles user authentication."""
    if g.user is not None:
        return redirect(url_for('dashboard.view_dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        
        error = None
        user = UserModel.get_user_by_email(email)
        
        if user is None or not UserModel.verify_password(user['password'], password):
            error = 'Incorrect email or password.'
            
        if error is None:
            session.clear()
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('dashboard.view_dashboard'))
            
        flash(error, 'error')

    return render_template('login.html')

@auth_bp.route('/logout')
def logout():
    """Logs the user out by clearing the session."""
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('home'))
