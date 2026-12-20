from __future__ import annotations  # delayed estimate of annotations
from enum import Enum as PyEnum


class NoteStatus(str, PyEnum):
    DRAFT = 'draft'
    PUBLISHED = 'published'
    REVIEWED = 'reviewed'


class AccessStatus(str, PyEnum):
    READER = 'reader'
    WRITER = 'writer'
    MANAGER = 'manager'

    def satisfies(self, status: AccessStatus) -> bool:
        return ACCESS_LEVELS[self] >= ACCESS_LEVELS[status]


class CurrentRole(str, PyEnum):
    READER = 'reader'
    WRITER = 'writer'
    MANAGER = 'manager'
    OWNER = 'owner'


ACCESS_LEVELS = {
            AccessStatus.READER: 1,
            AccessStatus.WRITER: 2,
            AccessStatus.MANAGER: 3
        }