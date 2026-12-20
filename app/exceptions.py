#repository layer
#-------------------------------------------------------
class AppError(Exception):
    """General App Error"""
    default_message: str = 'App Error'

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.default_message
        super().__init__(self.message)


class RepositoryError(AppError):
    """Base for Repository Error"""
    default_message = 'Repository Error'


class DataExistsError(RepositoryError):
    """Unique or violates constraints Error"""
    default_message = 'Record already exists or violates constraints'


#services layer
#-----------------------------------------------------
class ServiceError(AppError):
    """Base for Service Error"""
    default_message = 'Service Error'


class UserAlreadyExistsError(ServiceError):
    default_message = 'User already exists'


class InvalidCredentialsError(ServiceError):
    default_message = 'Invalid credentials'


class UserNotFoundError(ServiceError):
    default_message = 'User not found'


class PermissionDeniedError(ServiceError):
    default_message = 'Permission denied'


class SamePasswordError(ServiceError):
    default_message = 'Password must be different'


class NoteNotFoundError(ServiceError):
    default_message = 'Note not found'


# schemas
# _______________________________________________________________
class ValidationError(AppError):
    """Validation Error"""
    default_message = 'Validation error'