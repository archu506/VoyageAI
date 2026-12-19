"""
Regression tests for user-facing bugs fixed on the error-fix branch.
"""

import json
import re

from app import db
from app.models import Place, Review, SavedTrip, User
from app.services import CrowdPredictor


def test_city_page_is_case_insensitive(client):
    response = client.get('/itinerary/city/test city')
    assert response.status_code == 200
    assert b'Test Palace' in response.data


def test_city_page_shows_place_type_badge(client):
    response = client.get('/itinerary/city/Test City')
    assert b'Heritage' in response.data


def test_search_by_query_string_and_by_attraction_name(client):
    # Pagination links use GET ?search_query=...
    assert b'Test City' in client.get('/search?search_query=test').data
    # Searching an attraction finds its city
    assert b'Test City' in client.get('/search?search_query=palace').data


def test_plan_page_prefills_city_and_days(client):
    html = client.get('/itinerary/plan?city=Test%20City&days=4').get_data(as_text=True)
    assert re.search(r'id="cityInput"[^>]*value="Test City"|value="Test City"[^>]*id="cityInput"', html)
    assert re.search(r'id="daysInput"[^>]*value="4"|value="4"[^>]*id="daysInput"', html)


def test_long_trip_can_be_saved(auth_client, app):
    payload = json.dumps({'Day 1': [{'place_name': 'Test Palace'}]})
    response = auth_client.post('/itinerary/save', data={
        'city_name': 'Test City', 'num_days': 20, 'itinerary_data': payload,
    })
    assert response.status_code == 302
    assert response.headers['Location'].endswith('/auth/profile')
    with app.app_context():
        assert SavedTrip.query.filter_by(num_days=20).count() == 1


def test_delete_review_form_works_with_csrf_enabled(app):
    app.config['WTF_CSRF_ENABLED'] = True
    client = app.test_client()
    with app.app_context():
        user = User.query.filter_by(username='testuser').first()
        place = Place.query.filter_by(name='Test Palace').first()
        review = Review(user_id=user.id, place_id=place.id, rating=4, comment='Lovely courtyards and gardens.')
        db.session.add(review)
        db.session.commit()
        review_id, place_id = review.id, place.id

    login_page = client.get('/auth/login').get_data(as_text=True)
    token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', login_page).group(1)
    client.post('/auth/login', data={'username': 'testuser', 'password': 'password123', 'csrf_token': token})

    page = client.get(f'/reviews/place/{place_id}').get_data(as_text=True)
    form = re.search(r'<form[^>]*action="/reviews/%d/delete"[^>]*>(.*?)</form>' % review_id, page, re.S)
    assert form, 'delete form not rendered'
    token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', form.group(1))
    assert token, 'delete form has no CSRF token'

    response = client.post(f'/reviews/{review_id}/delete', data={'csrf_token': token.group(1)})
    assert response.status_code == 302
    with app.app_context():
        assert db.session.get(Review, review_id) is None


def test_crowd_prediction_varies_by_time_and_place_type():
    predictor = CrowdPredictor()
    morning = predictor.predict('morning', False, 'clear', 'heritage')['crowd_score']
    evening = predictor.predict('evening', False, 'clear', 'heritage')['crowd_score']
    nature = predictor.predict('evening', False, 'clear', 'nature')['crowd_score']
    assert morning < evening
    assert nature < evening
    assert predictor.quietest_time(True, 'clear', 'heritage') == 'morning'
