# -*- coding: utf-8 -*-
"""
Arrow - Exception Handling
=========================

This module contains the custom exception hierarchy for Arrow.
All exceptions inherit from BaseArrowError, which extends the built-in Exception class.
"""


class BaseArrowError(Exception):
    """
    The base exception class for all Arrow-related errors.
    
    Attributes:
        message (str): The error message.
        code (str): The error code.
        details (dict): Additional details about the error.
    """
    
    def __init__(self, message: str, code: str = "ARROW_ERROR", details: dict = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}


class ArrowParseError(BaseArrowError):
    """
    Raised when parsing of a time string or input fails.
    
    Examples:
        >>> ArrowParseError("Cannot parse date '2023-13-01'")
        ArrowParseError("Cannot parse date '2023-13-01'")
    """
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, code="PARSE_ERROR", details=details)


class TimezoneError(BaseArrowError):
    """
    Raised when there's an issue with timezone operations or conversions.
    
    Examples:
        >>> TimezoneError("Invalid timezone 'UTC+25'")
        TimezoneError("Invalid timezone 'UTC+25'")
    """
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, code="TIMEZONE_ERROR", details=details)


class DateBoundsError(BaseArrowError):
    """
    Raised when a date or time is out of the supported bounds.
    
    Examples:
        >>> DateBoundsError("Year 10000 is out of bounds (max: 9999)")
        DateBoundsError("Year 10000 is out of bounds (max: 9999)")
    """
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, code="BOUNDS_ERROR", details=details)


class TypeMismatchError(BaseArrowError):
    """
    Raised when an operation is performed with incompatible types.
    
    Examples:
        >>> TypeMismatchError("Cannot add str to Arrow object")
        TypeMismatchError("Cannot add str to Arrow object")
    """
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, code="TYPE_MISMATCH", details=details)


class DateUnitError(BaseArrowError):
    """
    Raised when an invalid date/time unit is specified.
    
    Examples:
        >>> DateUnitError("Invalid unit 'decade' (valid units: year, month, day, ...)")
        DateUnitError("Invalid unit 'decade' (valid units: year, month, day, ...)")
    """
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, code="UNIT_ERROR", details=details)


class LocaleError(BaseArrowError):
    """
    Raised when there's an issue with locale operations or loading.
    
    Examples:
        >>> LocaleError("Unknown locale 'fr_CA'")
        LocaleError("Unknown locale 'fr_CA'")
    """
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, code="LOCALE_ERROR", details=details)


class ArrowDeprecatedError(BaseArrowError):
    """
    Raised when using a deprecated feature or API.
    
    Examples:
        >>> ArrowDeprecatedError("Arrow.foobar() is deprecated, use Arrow.baz() instead")
        ArrowDeprecatedError("Arrow.foobar() is deprecated, use Arrow.baz() instead")
    """
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, code="DEPRECATED", details=details)


class ArrowNotImplementedError(BaseArrowError):
    """
    Raised when a requested operation is not implemented.
    
    Examples:
        >>> ArrowNotImplementedError("Timezone conversion not implemented for this backend")
        ArrowNotImplementedError("Timezone conversion not implemented for this backend")
    """
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, code="NOT_IMPLEMENTED", details=details)


class ArrowInvalidError(BaseArrowError):
    """
    Raised when an invalid operation is performed on an Arrow object.
    
    Examples:
        >>> ArrowInvalidError("Cannot shift a naive Arrow object")
        ArrowInvalidError("Cannot shift a naive Arrow object")
    """
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, code="INVALID_OPERATION", details=details)


class ArrowSerializationError(BaseArrowError):
    """
    Raised when serialization or deserialization of an Arrow object fails.
    
    Examples:
        >>> ArrowSerializationError("Failed to serialize Arrow object to JSON")
        ArrowSerializationError("Failed to serialize Arrow object to JSON")
    """
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, code="SERIALIZATION_ERROR", details=details)


# Export all exception classes
__all__ = [
    "BaseArrowError",
    "ArrowParseError",
    "TimezoneError",
    "DateBoundsError",
    "TypeMismatchError",
    "DateUnitError",
    "LocaleError",
    "ArrowDeprecatedError",
    "ArrowNotImplementedError",
    "ArrowInvalidError",
    "ArrowSerializationError"
]
