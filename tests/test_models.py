"""
Tests for SQLAlchemy models: User, City, Place, Review, SavedTrip.
"""

from app.models import db, User, City, Place, Review, SavedTrip


def test_user_password_hashing(app):
    """Test user password generation and verification."""
    with app.app_context():
        user = User(username='hashuser', email='hash@example.com')
        user.set_password('mysecretpass')
        assert user.password_hash is not None
        assert user.check_password('mysecretpass') is True
        assert user.check_password('wrongpass') is False


def test_city_and_place_relationship(app):
    """Test relationship between City and Place models."""
    with app.app_context():
        city = City(name='CustomCity', country='India', description='A peaceful custom destination')
        db.session.add(city)
        db.session.commit()

        place1 = Place(name='Custom Point A', city_id=city.id, place_type='heritage')
        place2 = Place(name='Custom Point B', city_id=city.id, place_type='adventure')
        db.session.add_all([place1, place2])
        db.session.commit()

        assert len(city.places) == 2
        assert place1.city.name == 'CustomCity'


def test_review_ratings(app):
    """Test review rating calculations on Place."""
    with app.app_context():
        user = User.query.filter_by(username='testuser').first()
        place = Place.query.first()

        review = Review(
            user_id=user.id,
            place_id=place.id,
            rating=4.5,
            comment='Wonderful experience!'
        )
        db.session.add(review)
        db.session.commit()

        assert place.get_review_count() >= 1
        assert place.get_average_rating() > 0


def test_saved_trip_model(app):
    """Test SavedTrip JSON methods."""
    with app.app_context():
        user = User.query.filter_by(username='testuser').first()
        trip = SavedTrip(
            user_id=user.id,
            city_name='Test City',
            num_days=2,
            itinerary_data='{"Day 1": ["Place A", "Place B"], "Day 2": ["Place C"]}'
        )
        db.session.add(trip)
        db.session.commit()

        assert trip.get_total_attractions() == 3
        itinerary_dict = trip.get_itinerary_dict()
        assert 'Day 1' in itinerary_dict
        assert len(itinerary_dict['Day 1']) == 2
