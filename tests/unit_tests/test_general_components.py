import pytest

from app.core.exceptions import (
    DuplicateResourceError,
    InvalidInputError,
    ResourceConflictError,
    ResourceNotFoundError
)
from app.repositories.general_repositories import build_where_clause
from app.routers.general_routers import http_exception_for_error
from app.schemas.classes_schemas import ClassListResponse
from app.schemas.general_schemas import MessageResponse
from app.services.general_services import build_paginated_response


@pytest.mark.parametrize(
    ("error", "status_code"),
    [
        (InvalidInputError("invalid"), 400),
        (ResourceNotFoundError("missing"), 404),
        (DuplicateResourceError("duplicate"), 409),
        (ResourceConflictError("conflict"), 409)
    ]
)
def test_http_exception_for_error(error, status_code):
    response = http_exception_for_error(error)

    assert response.status_code == status_code
    assert response.detail == str(error)


def test_build_paginated_response_uses_requested_item_key():
    response = build_paginated_response(1, 2, 10, [{"id": "A"}], "items")

    assert response == {
        "total": 1,
        "skip": 2,
        "limit": 10,
        "items": [{"id": "A"}]
    }


def test_build_where_clause_omits_empty_filters_and_binds_values():
    where, params = build_where_clause((
        ("MAHV", "student_id", "HV001", "="),
        ("DIEM", "min_score", 5, ">="),
        ("DIEM", "max_score", None, "<=")
    ))

    assert where == " WHERE MAHV = :student_id AND DIEM >= :min_score"
    assert params == {"student_id": "HV001", "min_score": 5}


def test_build_where_clause_rejects_unsupported_operator():
    with pytest.raises(ValueError, match="Unsupported SQL filter operator"):
        build_where_clause((("MAHV", "student_id", "HV001", "OR 1=1"),))


def test_shared_schemas_preserve_message_and_paginated_shapes():
    message = MessageResponse(message="Saved")
    page = ClassListResponse(
        total=1,
        skip=0,
        limit=10,
        classes=[
            {
                "MALOP": "L01",
                "TENLOP": "Class 1",
                "TRGLOP": None,
                "SISO": 0,
                "MAGVCN": None
            }
        ]
    )

    assert message.model_dump() == {"message": "Saved"}
    assert page.model_dump() == {
        "total": 1,
        "skip": 0,
        "limit": 10,
        "classes": [
            {
                "MALOP": "L01",
                "TENLOP": "Class 1",
                "TRGLOP": None,
                "SISO": 0,
                "MAGVCN": None
            }
        ]
    }
