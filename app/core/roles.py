from abc import ABC, abstractmethod
from enum import Enum

from app.core.exceptions import InvalidRoleError


class Permission(str, Enum):
    READ_BUSINESS_DATA = "read_business_data"
    CREATE_BUSINESS_DATA = "create_business_data"
    UPDATE_BUSINESS_DATA = "update_business_data"
    DELETE_BUSINESS_DATA = "delete_business_data"
    MANAGE_ACCOUNTS = "manage_accounts"
    VIEW_STATISTICS = "view_statistics"


class BaseRole(ABC):
    @property
    @abstractmethod
    def permissions(self) -> frozenset[Permission]:
        """ Trả về các quyền được cấp cho vai trò. """

    def has_permission(self, permission: Permission) -> bool:
        """ Kiểm tra vai trò có quyền thực hiện hành động hay không. """
        return permission in self.permissions


class AdminRole(BaseRole):
    @property
    def permissions(self) -> frozenset[Permission]:
        return frozenset(Permission)


class GiaoVuRole(BaseRole):
    @property
    def permissions(self) -> frozenset[Permission]:
        return frozenset({
            Permission.READ_BUSINESS_DATA,
            Permission.CREATE_BUSINESS_DATA,
            Permission.UPDATE_BUSINESS_DATA,
            Permission.VIEW_STATISTICS
        })


ROLE_REGISTRY: dict[str, type[BaseRole]] = {
    "Admin": AdminRole,
    "GiaoVu": GiaoVuRole
}


def create_role(role_name: str) -> BaseRole:
    """ Tạo đối tượng vai trò từ giá trị trong database. """
    role_class = ROLE_REGISTRY.get(role_name)
    if role_class is None:
        raise InvalidRoleError(f"Unknown account role: {role_name}")
    return role_class()
