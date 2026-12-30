class APIError(Exception):
    """Structured application error returned as JSON by Flask error handler."""

    def __init__(self, message: str, status: int = 400, details=None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.details = details


def error_response(message: str, status: int = 400, details=None):
    return {'message': message, 'error': status, 'details': details}, status
