"""
Pytest configuration and fixtures for VoyageAI test suite.
"""

import pytest
from app import create_app, db
from app.models import User, City, Place, Review


@pytest.fixture
def app():
    """Create and configure a clean testing app instance."""
    app = create_app('testing')
    
    with app.app_context():
        db.create_all()
        
        # Seed test data if not already present
        if not City.query.filter_by(name='Test City').first():
            test_city = City(name='Test City', country='Test Country', description='A test destination')
            db.session.add(test_city)
            db.session.commit()
            
            test_place = Place(name='Test Palace', city_id=test_city.id, place_type='heritage', description='A historic palace')
            db.session.add(test_place)
            db.session.commit()
            
            test_user = User(username='testuser', email='test@example.com')
            test_user.set_password('password123')
            db.session.add(test_user)
            db.session.commit()

        yield app
        
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """A test client for the app."""
    return app.test_client()


@pytest.fixture
def runner(app):
    """A test runner for the app's Click commands."""
    return app.test_cli_runner()


@pytest.fixture
def auth_client(app, client):
    """A client with an authenticated user session."""
    client.post('/auth/login', data={
        'username': 'testuser',
        'password': 'password123'
    }, follow_redirects=True)
    return client
