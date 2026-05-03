from __future__ import annotations


class ArticleNotFound(Exception):
    pass


class CommentNotFound(Exception):
    pass


class ConflictError(Exception):
    pass


class ValidationError(Exception):
    pass


class InvalidStatus(Exception):
    pass


class InvalidFile(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


class ExtractionFailed(Exception):
    pass
