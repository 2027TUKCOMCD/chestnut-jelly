class Conflict(Exception):
    """A write conflicts with data already saved for this owner."""


class InvalidPeriod(ValueError):
    """The requested local date range cannot be represented."""


class AuthenticationError(Exception):
    """Credentials are missing or invalid."""


class AuthenticationUnavailable(Exception):
    """Authentication configuration could not be loaded."""
