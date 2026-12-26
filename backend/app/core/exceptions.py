class EucrasiaException(Exception):
    def __init__(self, message: str, code: str = "error"):
        super().__init__(message)
        self.code = code

class AuthenticationError(EucrasiaException):
    def __init__(self, message: str = "Authentication failed", code: str = "auth_error"):
        super().__init__(message, code)

class AuthorizationError(EucrasiaException):
    def __init__(self, message: str = "Permission denied", code: str = "authz_error"):
        super().__init__(message, code)

class NotFoundError(EucrasiaException):
    def __init__(self, message: str = "Resource not found", code: str = "not_found"):
        super().__init__(message, code)

class ValidationError(EucrasiaException):
    def __init__(self, message: str = "Validation error", code: str = "validation_error"):
        super().__init__(message, code)

class AIServiceError(EucrasiaException):
    def __init__(self, message: str = "AI service error", code: str = "ai_error"):
        super().__init__(message, code)
