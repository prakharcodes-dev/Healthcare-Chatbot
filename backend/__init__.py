import os
import json
import secrets
from flask import Flask, jsonify, request
from flask_cors import CORS
from backend.config import Config
from backend.extensions import db, scheduler
from backend.matcher import EnhancedDiseaseMatcher
from backend.history import ChatHistoryManager
from backend.notifications import NotificationManager
from backend.repositories.health_repository import HealthLogRepository
from backend.repositories.notification_repository import NotificationRepository
from backend.services.registry import ServiceRegistry

def load_diseases():
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    disease_file = os.path.join(base_dir, "data", "diseases.cleaned.json")
    if not os.path.isfile(disease_file):
        raise RuntimeError(f"Cleaned disease catalog is missing: {disease_file}")
    with open(disease_file, 'r', encoding='utf-8') as f:
        catalog = json.load(f)
    if not isinstance(catalog, dict) or catalog.get('schema_version') != '2.0':
        raise RuntimeError('Cleaned disease catalog has an unsupported schema version.')
    raw_diseases = catalog.get('records')
    if not isinstance(raw_diseases, list) or not raw_diseases:
        raise RuntimeError('Cleaned disease catalog has no records.')

    # Keep the existing Flask response contract, but do not invent medical
    # content for fields absent from the source dataset.
    normalized = []
    for disease in raw_diseases:
        if not isinstance(disease, dict) or not disease.get('disease_id'):
            raise RuntimeError('Cleaned disease catalog contains an invalid record.')
        item = dict(disease)
        for field in ('causes', 'risk_factors', 'prevention', 'treatment', 'when_to_seek_care'):
            item.setdefault(field, None)
        item.setdefault('medicine', None)
        item.setdefault('advice', None)
        item.setdefault('prevention_tips', None)
        item.setdefault('specialist', None)
        normalized.append(item)
    return normalized


def create_app(config_overrides=None):
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    template_dir = os.path.abspath(os.path.join(base_dir, 'frontend', 'templates'))
    static_dir = os.path.abspath(os.path.join(base_dir, 'frontend', 'static'))
    
    app = Flask(__name__, 
                template_folder=template_dir, 
                static_folder=static_dir, 
                static_url_path='/static')

    
    # Load configuration
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    # The development server runs with debug disabled; explicitly refresh Jinja
    # templates so navigation changes become visible without stale templates.
    app.config['TEMPLATES_AUTO_RELOAD'] = app.config['APP_ENV'] != 'production'
    app.config['SESSION_COOKIE_SECURE'] = app.config['APP_ENV'] == 'production'
    app.config.setdefault('MAX_CONTENT_LENGTH', 64 * 1024)

    @app.before_request
    def reject_oversized_request():
        max_length = app.config.get('MAX_CONTENT_LENGTH')
        if max_length and request.content_length and request.content_length > max_length:
            return jsonify({'error': 'Request body exceeds the configured size limit.'}), 413


    if app.config['APP_ENV'] == 'production' and not app.config.get('SECRET_KEY'):
        raise RuntimeError('SECRET_KEY must be configured in production.')
    if not app.config.get('SECRET_KEY'):
        app.config['SECRET_KEY'] = secrets.token_hex(32)
    
    # Enable CORS
    if app.config['CORS_ORIGINS']:
        CORS(app, origins=app.config['CORS_ORIGINS'], supports_credentials=False)
    
    # Initialize SQLAlchemy database
    os.makedirs(os.path.join(base_dir, 'instance'), exist_ok=True)
    db.init_app(app)
    
    # Load diseases and initialize services
    diseases = load_diseases()
    matcher = EnhancedDiseaseMatcher(diseases)
    chat_history = ChatHistoryManager()
    notifications = NotificationManager()
    notification_records = NotificationRepository()
    notifications.repository = notification_records
    notifications.bind_app(app)
    health_logs = HealthLogRepository()
    app.extensions['medvitals'] = ServiceRegistry(diseases, matcher, chat_history, notifications, health_logs, notification_records)
    
    # Save services in app configuration for route access
    app.config['DISEASES'] = diseases  # retained for the local startup banner and compatibility
    
    # Register API blueprint
    from backend.routes import api_bp
    app.register_blueprint(api_bp)

    @app.errorhandler(413)
    def request_too_large(_error):
        return {'error': 'Request body exceeds the 64 KB limit.'}, 413
    
    # Create DB tables
    with app.app_context():
        db.create_all()
        if app.config['APP_ENV'] != 'testing' and os.getenv('ENABLE_SCHEDULER', 'true').lower() == 'true':
            if not scheduler.running:
                scheduler.start()
            notifications.restore_pending_jobs()
        
    return app
