from collections.abc import Iterable
from typing import Any


def build_where_clause(
        filters: Iterable[tuple[str, str, Any, str]]
) -> tuple[str, dict[str, Any]]:
    """ Tạo mệnh đề WHERE và tham số truy vấn từ các bộ lọc dùng chung. """
    clauses = []
    params = {}
    allowed_operators = {"=", ">=", "<="}

    for column, key, value, operator in filters:
        if value is None:
            continue
        if operator not in allowed_operators:
            raise ValueError(f"Unsupported SQL filter operator: {operator}")
        clauses.append(f"{column} {operator} :{key}")
        params[key] = value

    return (" WHERE " + " AND ".join(clauses) if clauses else ""), params
