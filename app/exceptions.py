#repository layer
#-------------------------------------------------------
class AppError(Exception):
    """General App Error"""
    def __init__(self, message: str = 'App error') -> None:
        self.message = message
        super().__init__(self.message)

class RepositoryError(AppError):
    """Base for Repository Error"""
    pass

class DataExistsError(RepositoryError):
    """Unique or violates constraints Error, http 409"""
    def __init__(self, message: str = "Record already exists or violates constraints") -> None:
        self.message = message
        super().__init__(self.message)

class NoteFoundError(AppError):
    """Record not found Error, http 404"""
    def __init__(self, message: str = "Record not found") -> None:
        self.message = message
        super().__init__(self.message)

#services layer
#-----------------------------------------------------
class ServiceError(AppError):
    pass

class UserAlreadyExistsError(ServiceError):
    def __init__(self, message: str = 'User already exists') -> None:
        self.message = message
        super().__init__(self.message)

class  InvalidCredentialsError(ServiceError):
    def __init__(self, message: str = 'Invalid credentials') -> None:
        self.message = message
        super().__init__(self.message)

class UserNotFoundError(ServiceError):
    def __init__(self, message: str = 'User not found') -> None:
        self.message = message
        super().__init__(self.message)

class PermissionDeniedError(ServiceError):
    def __init__(self, message: str = 'Permission denied') -> None:
        self.message = message
        super().__init__(self.message)

class SamePasswordError(ServiceError):
    def __init__(self, message: str = 'Password mismatch') -> None:
        self.message = message
        super().__init__(self.message)

class UserAlreadyExistsError(ServiceError):
    def __init__(self, message: str = 'User already exists') -> None:
        self.message = message
        super().__init__(self.message)