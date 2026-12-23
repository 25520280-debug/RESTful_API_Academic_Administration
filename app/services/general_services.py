from typing import TypeVar

T = TypeVar("T")


def build_paginated_response(
        total: int,
        skip: int,
        limit: int,
        items: list[T],
        item_key: str
) -> dict[str, int | list[T]]:
    """ Tạo cấu trúc phản hồi phân trang dùng chung. """
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        item_key: items
    }
