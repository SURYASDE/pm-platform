"""Domain exceptions. Services raise these; one central handler turns them into HTTP responses."""


class AppError(Exception):
    status_code = 500
    code = "internal_error"
    message = "Something went wrong"

    def __init__(self, message=None, *, details=None):
        self.message = message or self.message
        self.details = details
        super().__init__(self.message)


class BadRequestError(AppError):
    status_code = 400
    code = "bad_request"
    message = "Bad request"


class UnauthorizedError(AppError):
    status_code = 401
    code = "unauthorized"
    message = "Authentication required"


class PermissionDenied(AppError):
    status_code = 403
    code = "forbidden"
    message = "You are not allowed to do that"


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"
    message = "Resource not found"


class ConflictError(AppError):
    status_code = 409
    code = "conflict"
    message = "Conflict"
