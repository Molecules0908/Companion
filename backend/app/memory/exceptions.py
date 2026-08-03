class MemoryValidationError(ValueError):
    """Base error for invalid Memory entity values."""


class InvalidMemoryTypeError(MemoryValidationError):
    """Raised when Memory.type is not a MemoryType."""


class InvalidMemoryContentError(MemoryValidationError):
    """Raised when Memory.content is not meaningful text."""


class InvalidMemoryImportanceError(MemoryValidationError):
    """Raised when importance is outside the inclusive 0..1 range."""


class InvalidMemoryMetadataError(MemoryValidationError):
    """Raised when metadata is not a JSON-compatible string-keyed mapping."""

