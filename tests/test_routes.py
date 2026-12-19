"""
Tests for main and itinerary routes.
"""

def test_home_page(client):
    """Test that homepage loads successfully."""
    response = client.get('/')
    assert response.status_code == 200
    assert b'Smart Tourism' in response.data or b'VoyageAI' in response.data or b'Destination' in response.data


def test_search_page_get(client):
    """Test destination search GET page."""
    response = client.get('/search')
    assert response.status_code == 200
    assert b'Search' in response.data


def test_search_page_post(client):
    """Test destination search POST with query."""
    response = client.post('/search', data={'search_query': 'Jaipur'})
    assert response.status_code == 200
    assert b'Jaipur' in response.data


def test_featured_page(client):
    """Test featured destinations."""
    response = client.get('/featured')
    assert response.status_code == 200


def test_about_page(client):
    """Test about page."""
    response = client.get('/about')
    assert response.status_code == 200


def test_404_page(client):
    """Test custom 404 error page."""
    response = client.get('/nonexistent-page-url')
    assert response.status_code == 404


def test_itinerary_plan_page(client):
    """Test GET /itinerary/plan renders form."""
    response = client.get('/itinerary/plan')
    assert response.status_code == 200


def test_place_reviews_page(client):
    """Test viewing reviews for a valid seeded place."""
    response = client.get('/reviews/place/1')
    assert response.status_code == 200
    assert b'Reviews' in response.data or b'Amber Fort' in response.data or b'rating' in response.data.lower()


import pytest
from unittest.mock import patch


@pytest.mark.parametrize('description,expected', [
    ('Clear Sky', 'clear'),
    ('Overcast Clouds', 'cloudy'),
    ('Light Rain', 'rainy'),
    ('Thunderstorm With Heavy Rain', 'stormy'),
])
def test_itinerary_plan_maps_weather_for_crowd_prediction(client, description, expected):
    """OpenWeather descriptions are mapped to crowd predictor conditions by keyword."""
    weather = {'temperature': 25, 'feels_like': 25, 'humidity': 50,
               'description': description, 'icon': '01d', 'wind_speed': 1}
    with patch('app.routes.itinerary.WeatherService.get_weather', return_value=weather), \
         patch('app.services.crowd_predictor.CrowdPredictor.predict',
               return_value={'crowd_score': 10, 'crowd_level': 'low'}) as predict:
        response = client.post('/itinerary/plan', data={'city': 'Test City', 'days': 1})
    assert response.status_code == 200
    assert predict.called
    assert all(call.args[2] == expected for call in predict.call_args_list)
