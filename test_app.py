import os
import tempfile
import pytest
from app import create_app
from database import db
from models.user import UserModel
from models.expense import ExpenseModel
from models.income import IncomeModel
from models.profile import ProfileModel

@pytest.fixture
def app():
    # Setup temporary database file
    db_fd, db_path = tempfile.mkstemp()
    
    app = create_app()
    app.config.update({
        'TESTING': True,
        'SECRET_KEY': 'test-secret-key',
    })
    
    # Override database path in db helper
    db.DATABASE_PATH = db_path

    # Initialize tables
    with app.app_context():
        db.init_db()

    yield app

    # Clean up database file
    os.close(db_fd)
    os.unlink(db_path)

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def runner(app):
    return app.test_cli_runner()

def test_home_page(client):
    """Test that public home page loads without errors."""
    response = client.get('/')
    assert response.status_code == 200
    assert b"Master Your Money" in response.data

def test_auth_pages_load(client):
    """Test login and register forms load correctly."""
    response = client.get('/login')
    assert response.status_code == 200
    assert b"Welcome Back" in response.data

    response = client.get('/register')
    assert response.status_code == 200
    assert b"Create Account" in response.data

def test_user_registration_and_login(app, client):
    """Test user registration process, database records, and login verification."""
    with app.app_context():
        # Test Model creations
        user_id = UserModel.create_user("testuser", "test@example.com", "password123")
        assert user_id is not None
        
        # Test duplicate detection
        duplicate_id = UserModel.create_user("testuser2", "test@example.com", "password321")
        assert duplicate_id is None

        # Retrieve user details
        user = UserModel.get_user_by_email("test@example.com")
        assert user is not None
        assert user['username'] == "testuser"
        
        # Verify passwords
        assert UserModel.verify_password(user['password'], "password123")
        assert not UserModel.verify_password(user['password'], "wrongpassword")

    # Test login submission
    response = client.post('/login', data={
        'email': 'test@example.com',
        'password': 'password123'
    }, follow_redirects=True)
    
    assert response.status_code == 200
    assert b"Financial Dashboard" in response.data

def test_unauthorized_dashboard_redirect(client):
    """Test dashboard route is protected with login_required."""
    response = client.get('/dashboard')
    assert response.status_code == 302
    assert "/login" in response.headers['Location']

def test_income_and_expense_crud(app, client):
    """Test adding, totaling, and modifying income/expenses in the DB context."""
    with app.app_context():
        # Create user
        uid = UserModel.create_user("dummy", "dummy@example.com", "password")
        assert uid is not None

        # Add Income
        inc_id = IncomeModel.add_income(uid, 1200.50, "Salary Check", "2026-06-01")
        assert inc_id is not None
        assert IncomeModel.get_total_income(uid) == 1200.50

        # Add Expenses
        exp_id1 = ExpenseModel.add_expense(uid, 150.00, "Food", "Dinner with client", "2026-06-02")
        exp_id2 = ExpenseModel.add_expense(uid, 50.00, "Travel", "Cab fare", "2026-06-03")
        assert exp_id1 is not None
        assert exp_id2 is not None
        assert ExpenseModel.get_total_expenses(uid) == 200.00

        # Verify breakdowns
        categories = ExpenseModel.get_category_breakdown(uid)
        assert categories['Food'] == 150.00
        assert categories['Travel'] == 50.00

        # Update expense
        ExpenseModel.update_expense(exp_id1, uid, 180.00, "Food", "Dinner with client (Updated)", "2026-06-02")
        assert ExpenseModel.get_total_expenses(uid) == 230.00
        
        # Delete expense
        ExpenseModel.delete_expense(exp_id2, uid)
        assert ExpenseModel.get_total_expenses(uid) == 180.00


def test_income_monthly_breakdown(app):
    """Test that IncomeModel.get_monthly_breakdown works properly."""
    with app.app_context():
        uid = UserModel.create_user("breakdownuser", "breakdown@example.com", "password")
        IncomeModel.add_income(uid, 1000.00, "Salary", "2026-05-15")
        IncomeModel.add_income(uid, 1500.00, "Freelance", "2026-05-20")
        IncomeModel.add_income(uid, 2000.00, "Consulting", "2026-06-05")
        
        breakdown = IncomeModel.get_monthly_breakdown(uid)
        assert breakdown["2026-05"] == 2500.00
        assert breakdown["2026-06"] == 2000.00


def test_ai_advice_endpoint_auth_and_response(app, client):
    """Test AI Advice endpoint security and query fallback resolution."""
    # Test unauthorized access
    response = client.post('/api/ai-advice', json={'query': 'Hello'})
    assert response.status_code == 302 # Redirect to login

    # Register and login user
    with app.app_context():
        UserModel.create_user("aiuser", "ai@example.com", "password123")
    
    client.post('/login', data={
        'email': 'ai@example.com',
        'password': 'password123'
    })

    # Test query response structure
    res = client.post('/api/ai-advice', json={'query': 'Analyze my budget.'})
    assert res.status_code == 200
    res_data = res.get_json()
    assert 'advice' in res_data
    assert res_data['source'] == 'expert_fallback'
    assert res_data['no_key_warning'] is True
    assert 'Rule' in res_data['advice'] or 'budget' in res_data['advice'].lower()


def test_profile_model_methods(app):
    """Test ProfileModel CRUD operations."""
    with app.app_context():
        # Create user
        uid = UserModel.create_user("profileuser", "profile@example.com", "password")
        assert uid is not None

        # Verify default profile values
        profile = ProfileModel.get_profile(uid)
        assert profile['user_id'] == uid
        assert profile['income_source'] == 'Salary'
        assert profile['income_type'] == 'individual'
        assert profile['dependents'] == 0

        # Save new profile values
        ProfileModel.save_profile(uid, "Freelance", "family", 3)

        # Retrieve and verify updated values
        updated_profile = ProfileModel.get_profile(uid)
        assert updated_profile['income_source'] == 'Freelance'
        assert updated_profile['income_type'] == 'family'
        assert updated_profile['dependents'] == 3


def test_profile_endpoint_auth_and_validation(app, client):
    """Test /api/profile endpoint protection and validation."""
    # Test unauthorized access
    response = client.post('/api/profile', json={
        'income_source': 'Business',
        'income_type': 'family',
        'dependents': 2
    })
    assert response.status_code == 302 # Redirect to login

    # Register and login user
    with app.app_context():
        UserModel.create_user("profileapiuser", "profileapi@example.com", "password123")
    
    client.post('/login', data={
        'email': 'profileapi@example.com',
        'password': 'password123'
    })

    # Test valid profile update
    res = client.post('/api/profile', json={
        'income_source': 'Business',
        'income_type': 'family',
        'dependents': 2
    })
    assert res.status_code == 200
    res_data = res.get_json()
    assert res_data['success'] is True
    assert res_data['profile']['income_source'] == 'Business'
    assert res_data['profile']['income_type'] == 'family'
    assert res_data['profile']['dependents'] == 2

    # Test validation - empty income source
    res = client.post('/api/profile', json={
        'income_source': '',
        'income_type': 'family',
        'dependents': 2
    })
    assert res.status_code == 400
    assert b'Income source is required' in res.data

    # Test validation - invalid income type
    res = client.post('/api/profile', json={
        'income_source': 'Business',
        'income_type': 'invalid_type',
        'dependents': 2
    })
    assert res.status_code == 400
    assert b'Invalid income type' in res.data

    # Test validation - invalid dependents defaults to 0
    res = client.post('/api/profile', json={
        'income_source': 'Business',
        'income_type': 'family',
        'dependents': 'not-an-int'
    })
    assert res.status_code == 200
    res_data = res.get_json()
    assert res_data['profile']['dependents'] == 0


def test_ai_advice_family_profile_runway(app, client):
    """Test that safety runway alerts adjust dynamically based on dependents count in AI advisor advice."""
    with app.app_context():
        # Create user
        uid = UserModel.create_user("familyuser", "family@example.com", "password123")
        assert uid is not None
        
        # Add monthly expenses to calculate non-zero runway
        # This will set the monthly expense breakdown for the YYYY-MM to ₹1,000.00
        ExpenseModel.add_expense(uid, 1000.00, "Bills", "Rent", "2026-06-01")
        
        # Add income to show positive savings rate
        IncomeModel.add_income(uid, 3000.00, "Salary Check", "2026-06-01")

    # Login
    client.post('/login', data={
        'email': 'family@example.com',
        'password': 'password123'
    })

    # Set profile to family budget with 2 dependents
    res = client.post('/api/profile', json={
        'income_source': 'Freelance',
        'income_type': 'family',
        'dependents': 2
    })
    assert res.status_code == 200

    # Query emergency fund goals to verify dynamic alert logic
    res = client.post('/api/ai-advice', json={'query': 'emergency runway safety'})
    assert res.status_code == 200
    res_data = res.get_json()
    advice = res_data['advice']
    
    # Low target: 3 + 2 = 5 months. At average expense ₹1,000.00, target is ₹5,000.00
    # High target: 6 + 2 = 8 months. At average expense ₹1,000.00, target is ₹8,000.00
    assert "5-Month Family Net" in advice
    assert "8-Month Family Net" in advice
    assert "₹5,000.00" in advice
    assert "₹8,000.00" in advice


def test_ai_advice_planner_chatbot_queries(app, client):
    """Test AI Advice endpoints specifically with Savings Planner parameters and fallback queries."""
    with app.app_context():
        # Create user
        uid = UserModel.create_user("planner_chat_user", "plan_chat@example.com", "password123")
        assert uid is not None

    # Login
    client.post('/login', data={
        'email': 'plan_chat@example.com',
        'password': 'password123'
    })

    # Test "On Track" query
    res = client.post('/api/ai-advice', json={
        'query': 'Am I on track to meet my savings target?',
        'plan_income': 5000.00,
        'plan_target': 20.00,
        'plan_target_type': 'percent'
    })
    assert res.status_code == 200
    res_data = res.get_json()
    assert "Savings Target Analysis" in res_data['advice']
    assert "planned monthly savings goal" in res_data['advice'].lower()

    # Test "Interest Growth" query
    res = client.post('/api/ai-advice', json={
        'query': 'How much interest will I earn in 12 months?',
        'plan_income': 5000.00,
        'plan_target': 1000.00,
        'plan_target_type': 'amount'
    })
    assert res.status_code == 200
    res_data = res.get_json()
    assert "Savings Growth Projections" in res_data['advice']
    assert "5.0% APY" in res_data['advice']



