from __future__ import annotations #delayed estimate of annotations
from enum import Enum as PyEnum

class NoteStatus(str,PyEnum):
    DRAFT = 'draft'
    PUBLISHED = 'published'
    REVIEWED = 'reviewed'

class AccessStatus(str, PyEnum):
    READER = 'reader'
    WRITER = 'writer'
    MANAGER = 'manager'
    def satisfies(self, requered: 'AccessStatus' | str) -> bool:
        ac_dict = {
            AccessStatus.READER: 1,
            AccessStatus.WRITER: 2,
            AccessStatus.MANAGER: 3
        }
        return ac_dict[self] >= ac_dict[requered]

class CurrentRole(str, PyEnum):
    READER = 'reader'
    WRITER = 'writer'
    MANAGER = 'manager'
    OWNER = 'owner'