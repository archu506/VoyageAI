"""
Flask application factory.
Initializes and configures the Flask application.
"""

import os
import re
import logging
from datetime import datetime
from flask import Flask, request, jsonify, render_template, redirect, url_for, flash
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy

from flask_wtf.csrf import CSRFProtect

from config import config, Config
from app.models import db, User
from app.routes import main_bp
from app.routes.auth import auth_bp
from app.routes.itinerary import itinerary_bp
from app.routes.reviews import reviews_bp

csrf = CSRFProtect()


def create_app(config_name=None):
    """
    Application factory function.
    
    Args:
        config_name (str): Configuration name ('development', 'testing', 'production')
                          Defaults to environment variable or 'development'
    
    Returns:
        Flask: Configured Flask application instance
    """
    # Use environment variable or default to development
    if config_name is None:
        config_name = os.getenv('FLASK_ENV', 'development')
    
    app = Flask(__name__, instance_relative_config=True)
    
    # Load configuration
    app.config.from_object(config.get(config_name, Config))
    
    # Create instance folder if needed
    try:
        os.makedirs(app.instance_path, exist_ok=True)
    except OSError:
        pass
    
    # Initialize extensions
    db.init_app(app)
    csrf.init_app(app)
    
    # Initialize Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    
    @login_manager.unauthorized_handler
    def unauthorized():
        if request.path.startswith(('/api/', '/reviews/api/')) or request.is_json:
            return jsonify({'error': 'Unauthorized'}), 401
        flash(login_manager.login_message, login_manager.login_message_category)
        return redirect(url_for(login_manager.login_view, next=request.url))

    @login_manager.user_loader
    def load_user(user_id):
        """Load user by ID for Flask-Login."""
        return db.session.get(User, int(user_id))
    
    # Register blueprints
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(itinerary_bp)
    app.register_blueprint(reviews_bp)
    
    # Context processor for destination and attraction visuals
    @app.context_processor
    def utility_processor():
        CITY_IMAGES = {
            'jaipur': '/static/img/jaipur.jpg',
            'goa': '/static/img/goa.jpg',
            'agra': '/static/img/agra.jpg',
            'kerala': '/static/img/kerala.jpg',
            'manali': '/static/img/manali.jpg',
        }
        TYPE_FALLBACKS = {
            'heritage': 'https://images.unsplash.com/photo-1599661046289-e31897846e41?auto=format&fit=crop&w=800&q=80',
            'adventure': 'https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=800&q=80',
            'beach': 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=800&q=80',
            'nature': '/static/img/kerala.jpg',
            'cultural': 'https://images.unsplash.com/photo-1548013146-72479768bada?auto=format&fit=crop&w=800&q=80',
        }
        DEFAULT_IMG = 'https://images.unsplash.com/photo-1488646953014-85cb44e25828?auto=format&fit=crop&w=800&q=80'

        def get_city_image(name):
            if not name:
                return DEFAULT_IMG
            return CITY_IMAGES.get(name.lower().strip(), DEFAULT_IMG)

        places_dir = os.path.join(app.static_folder, 'img', 'places')

        def get_place_image(place_name, place_type=None, city_name=None):
            # 1. A dedicated photo of the landmark, e.g. static/img/places/taj-mahal.jpg
            if place_name:
                slug = re.sub(r'[^a-z0-9]+', '-', place_name.lower()).strip('-')
                if os.path.exists(os.path.join(places_dir, f'{slug}.jpg')):
                    return f'/static/img/places/{slug}.jpg'
            # 2. The destination's own photo
            if city_name and city_name.lower().strip() in CITY_IMAGES:
                return CITY_IMAGES[city_name.lower().strip()]
            # 3. A generic photo for the kind of place
            if place_type and place_type.lower().strip() in TYPE_FALLBACKS:
                return TYPE_FALLBACKS[place_type.lower().strip()]
            return DEFAULT_IMG

        return dict(get_city_image=get_city_image, get_place_image=get_place_image,
                    current_year=datetime.now().year)

    # Setup database
    with app.app_context():
        db.create_all()
        # Load initial data if needed
        _load_initial_data()
    
    # Setup logging
    if not app.debug:
        _setup_logging(app)
    
    # Register error handlers
    _register_error_handlers(app)
    
    return app


def _load_initial_data():
    """Load initial attractions data from JSON file."""
    import json
    from app.models import City, Place
    
    attractions_file = os.path.join(
        os.path.dirname(__file__),
        '..',
        'data',
        'attractions.json'
    )
    
    if not os.path.exists(attractions_file):
        attractions_file = os.path.join(
            os.path.dirname(__file__),
            '..',
            'attractions.json'
        )
    
    if not os.path.exists(attractions_file):
        return
    
    try:
        with open(attractions_file, 'r') as f:
            attractions_data = json.load(f)
        
        for city_name, city_info in attractions_data.items():
            city = City.query.filter_by(name=city_name).first()
            if not city:
                city = City(
                    name=city_name,
                    country='India',
                    description=city_info.get('description', f'Explore the wonders of {city_name}.')
                )
                db.session.add(city)
                db.session.flush()
            elif not city.description and 'description' in city_info:
                city.description = city_info['description']
            
            # Ensure places exist
            for place_data in city_info.get("attractions", []):
                existing_place = Place.query.filter_by(name=place_data['name'], city_id=city.id).first()
                if not existing_place:
                    place = Place(
                        name=place_data['name'],
                        city_id=city.id,
                        place_type=place_data.get('type', 'general'),
                        description=place_data.get('description', f"Iconic attraction in {city_name}.")
                    )
                    db.session.add(place)
        
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print(f'Error loading initial data: {str(e)}')

def _setup_logging(app):
    """Setup logging level for production/non-debug mode."""
    app.logger.setLevel(logging.INFO)
    app.logger.info("Smart Tourism startup")


def _register_error_handlers(app):
    """Register error handlers."""
    
    @app.errorhandler(400)
    def bad_request(error):
        if request.path.startswith(('/api/', '/reviews/api/')):
            return jsonify({'error': 'Bad Request'}), 400
        if hasattr(error, 'get_response'):
            return error.get_response()
        return 'Bad Request', 400

    @app.errorhandler(404)
    def not_found(error):
        if request.path.startswith(('/api/', '/reviews/api/')):
            return jsonify({'error': 'Not Found'}), 404
        return render_template('errors/404.html'), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        if request.path.startswith(('/api/', '/reviews/api/')):
            return jsonify({'error': 'Method Not Allowed'}), 405
        if hasattr(error, 'get_response'):
            return error.get_response()
        return 'Method Not Allowed', 405

    @app.errorhandler(500)
    def server_error(error):
        from app.models import db
        db.session.rollback()
        if request.path.startswith(('/api/', '/reviews/api/')):
            return jsonify({'error': 'Internal Server Error'}), 500
        return render_template('errors/500.html'), 500
    
    @app.errorhandler(403)
    def forbidden(error):
        if request.path.startswith(('/api/', '/reviews/api/')):
            return jsonify({'error': 'Forbidden'}), 403
        return render_template('errors/403.html'), 403
