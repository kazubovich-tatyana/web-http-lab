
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
