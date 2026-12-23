class ResourceNotFoundError(Exception):
    pass

class InvalidInputError(Exception):
    pass

class DuplicateResourceError(Exception):
    pass

class ResourceConflictError(Exception):
    pass


class InvalidRoleError(Exception):
    pass