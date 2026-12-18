#repository layer
#-------------------------------------------------------
class AppError(Exception):
    """General App Error"""
    default_message: str = 'App Error'
    def __init__(self, message: str = 'App error') -> None:
        self.message = message
        super().__init__(self.message)

class RepositoryError(AppError):
    """Base for Repository Error"""
    default_message = 'Repository Error'

class DataExistsError(RepositoryError):
    """Unique or violates constraints Error"""
    default_message = 'Record already exists or violates constraints'

class NoteFoundError(RepositoryError):
    """Record not found Error"""
    default_message = 'Record not found Error'

#services layer
#-----------------------------------------------------
class ServiceError(AppError):
    """Base for Service Error"""
    default_message = 'Service Error'

class UserAlreadyExistsError(ServiceError):
    default_message = 'User already exists'

class  InvalidCredentialsError(ServiceError):
    default_message = 'Invalid credentials'

class UserNotFoundError(ServiceError):
    default_message = 'User not found'

class PermissionDeniedError(ServiceError):
    default_message = 'Permission denied'

class SamePasswordError(ServiceError):
    default_message = 'Password must be different'

class NoteNotFoundError(ServiceError):
    default_message = 'Note not found'