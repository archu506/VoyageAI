"""
Tests for services: ReviewService, CityService, ItineraryService, CrowdPredictor, WeatherService.
"""

from unittest.mock import patch
from app.models import db, User, City, Place, Review
from app.services import (
    ReviewService,
    CityService,
    ItineraryService,
    CrowdPredictor,
    WeatherService
)


def test_city_service_search(app):
    """Test CityService searching."""
    with app.app_context():
        results = CityService.search_cities('Jaipur')
        assert results.total >= 1
        assert any(c.name == 'Jaipur' for c in results.items)


def test_city_service_get_city_with_places(app):
    """Test retrieving city with enriched places."""
    with app.app_context():
        data = CityService.get_city_with_places('Jaipur')
        assert data is not None
        assert data['name'] == 'Jaipur'
        assert len(data['places']) > 0


def test_review_service_create_and_delete(app):
    """Test ReviewService creating and deleting reviews."""
    with app.app_context():
        user = User.query.filter_by(username='testuser').first()
        place = Place.query.first()

        # Create review
        review, error = ReviewService.create_review(
            user_id=user.id,
            place_id=place.id,
            rating=5.0,
            comment='Superb place to visit!'
        )
        assert error is None
        assert review.id is not None

        # Prevent duplicate review
        dup_review, dup_error = ReviewService.create_review(
            user_id=user.id,
            place_id=place.id,
            rating=4.0,
            comment='Another review'
        )
        assert dup_review is None
        assert dup_error is not None

        # Delete review
        success, del_error = ReviewService.delete_review(review.id, user.id)
        assert success is True
        assert del_error is None


def test_crowd_predictor_score():
    """Test crowd predictor scoring."""
    predictor = CrowdPredictor()
    result = predictor.predict(time_of_day='afternoon', is_weekend=True, weather='clear')
    assert 'crowd_score' in result
    assert 'crowd_level' in result
    assert 0 <= result['crowd_score'] <= 100
    assert result['crowd_level'] in ['low crowd', 'medium crowd', 'high crowd']


def test_weather_service_mocked(app):
    """Test weather service with mocked response."""
    app.config['WEATHER_API_KEY'] = 'mock-api-key'
    with app.app_context():
        with patch('requests.get') as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.json.return_value = {
                'main': {'temp': 28.5, 'humidity': 45, 'feels_like': 29.0},
                'weather': [{'description': 'clear sky', 'main': 'Clear'}]
            }
            weather = WeatherService.get_weather('Jaipur')
            assert weather is not None
            assert weather['temperature'] == 28.5
            assert weather['description'] == 'Clear Sky'


def test_itinerary_generation(app):
    """Test generating a 2-day itinerary."""
    with app.app_context():
        itinerary = ItineraryService.generate_itinerary('Jaipur', num_days=2)
        assert itinerary is not None
        assert 'Day 1' in itinerary
        assert 'Day 2' in itinerary
        assert len(itinerary['Day 1']) > 0
