from flask import Flask, jsonify
from flask_cors import CORS
from mysql.connector import Error

from config import Config
from extensions import bcrypt
from middleware.errors import APIError


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    CORS(app, resources={r"/api/*": {"origins": Config.CORS_ORIGINS}}, supports_credentials=True)
    bcrypt.init_app(app)

    @app.errorhandler(APIError)
    def handle_api_error(exc):
        return jsonify({'message': exc.message, 'error': exc.status, 'details': exc.details}), exc.status

    @app.errorhandler(Error)
    def handle_mysql_error(exc):
        app.logger.exception('Database error: %s', exc)
        if exc.errno == 1062:
            return jsonify({'message': 'A record with these unique values already exists.', 'error': 409}), 409
        if exc.errno == 1452:
            return jsonify({'message': 'Referenced record does not exist.', 'error': 400}), 400
        if exc.errno == 1451:
            return jsonify({'message': 'Cannot delete this record because other records depend on it.', 'error': 409}), 409
        if exc.errno in (1045, 1049, 2003, 2005):
            return jsonify({'message': 'Database connection failed. Check MySQL credentials in backend/.env.', 'error': 503}), 503
        return jsonify({'message': 'Database error. Please check MySQL connection and schema.', 'error': 500}), 500

    @app.errorhandler(404)
    def handle_not_found(_exc):
        return jsonify({'message': 'Endpoint not found'}), 404

    @app.errorhandler(500)
    def handle_server_error(exc):
        app.logger.exception('Unhandled error: %s', exc)
        return jsonify({'message': 'Internal server error'}), 500

    from routes.health import health_bp
    from routes.auth import auth_bp
    from routes.public import public_bp
    from routes.student import student_bp
    from routes.admin import admin_bp

    app.register_blueprint(health_bp, url_prefix='/api')
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(public_bp, url_prefix='/api')
    app.register_blueprint(student_bp, url_prefix='/api/student')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')

    return app


if __name__ == '__main__':
    application = create_app()
    application.run(host='0.0.0.0', port=5000, debug=Config.DEBUG)
