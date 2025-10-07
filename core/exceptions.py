"""Domain specific exception hierarchy."""


class AppError(Exception):
    """Base exception for application level errors."""


class ConfigurationError(AppError):
    """Raised when configuration or environment variables are invalid."""


class ServiceError(AppError):
    """Raised when a downstream integration fails."""


class NotFoundError(AppError):
    """Raised when a requested entity cannot be located."""
