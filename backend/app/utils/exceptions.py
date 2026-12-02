"""Domain and HTTP-safe exceptions for ScamShield AI Module 01."""


class AppError(Exception):
    """Base application exception carrying an HTTP status code and safe public message."""

    def __init__(
        self,
        message: str,
        status_code: int = 400,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.headers = headers or {}


class AuthenticationError(AppError):
    def __init__(self, message: str = "Invalid authentication credentials") -> None:
        super().__init__(message=message, status_code=401)


class AuthorizationError(AppError):
    def __init__(self, message: str = "Insufficient permissions") -> None:
        super().__init__(message=message, status_code=403)


class ConflictError(AppError):
    def __init__(self, message: str = "Resource conflict") -> None:
        super().__init__(message=message, status_code=409)


class NotFoundError(AppError):
    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message=message, status_code=404)


class RateLimitError(AppError):
    def __init__(self, message: str = "Too many requests", retry_after: int = 60) -> None:
        super().__init__(
            message=message,
            status_code=429,
            headers={"Retry-After": str(retry_after)},
        )


class ValidationAppError(AppError):
    def __init__(self, message: str = "Invalid request input") -> None:
        super().__init__(message=message, status_code=422)
