from fastapi import HTTPException

from app.core.exceptions import (
    DuplicateResourceError,
    InvalidInputError,
    ResourceConflictError,
    ResourceNotFoundError
)


def http_exception_for_error(
        error: InvalidInputError
        | ResourceNotFoundError
        | DuplicateResourceError
        | ResourceConflictError
) -> HTTPException:
    """ Chuyển lỗi nghiệp vụ thành HTTPException tương ứng. """
    if isinstance(error, InvalidInputError):
        status_code = 400
    elif isinstance(error, ResourceNotFoundError):
        status_code = 404
    elif isinstance(error, (DuplicateResourceError, ResourceConflictError)):
        status_code = 409
    else:
        raise TypeError("Unsupported application error.")

    return HTTPException(status_code=status_code, detail=str(error))
