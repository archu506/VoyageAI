"""
Tests for authentication workflows (register, login, logout, profile).
"""

def test_login_page_renders(client):
    """Test that login page loads."""
    response = client.get('/auth/login')
    assert response.status_code == 200
    assert b'Login' in response.data or b'Sign In' in response.data


def test_register_page_renders(client):
    """Test that register page loads."""
    response = client.get('/auth/register')
    assert response.status_code == 200
    assert b'Register' in response.data or b'Sign Up' in response.data


def test_register_new_user(client):
    """Test registering a new user."""
    response = client.post('/auth/register', data={
        'username': 'newuser',
        'email': 'new@example.com',
        'password': 'password123',
        'confirm_password': 'password123'
    }, follow_redirects=True)
    assert response.status_code == 200


def test_login_valid_credentials(client):
    """Test logging in with valid user credentials."""
    response = client.post('/auth/login', data={
        'username': 'testuser',
        'password': 'password123'
    }, follow_redirects=True)
    assert response.status_code == 200


def test_login_invalid_credentials(client):
    """Test logging in with invalid credentials fails."""
    response = client.post('/auth/login', data={
        'username': 'testuser',
        'password': 'wrongpassword'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'Invalid' in response.data or b'error' in response.data.lower()


def test_logout(auth_client):
    """Test logging out."""
    response = auth_client.get('/auth/logout', follow_redirects=True)
    assert response.status_code == 200


def test_protected_route_requires_login(client):
    """Test that protected route redirects unauthenticated users."""
    response = client.get('/auth/profile', follow_redirects=False)
    assert response.status_code == 302
    assert '/auth/login' in response.headers.get('Location', '')
