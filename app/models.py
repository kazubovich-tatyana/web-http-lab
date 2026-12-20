from datetime import datetime

from sqlalchemy import String, Text, ForeignKey, Index, func, Enum, DateTime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql.schema import UniqueConstraint

from app.enums import AccessStatus, NoteStatus


class BaseModel(DeclarativeBase):
    pass


# many to many for note tag
class NoteTagModel(BaseModel):
    __tablename__ = 'note_tag'
    note_id: Mapped[int] = mapped_column(
        ForeignKey('notes.id',ondelete='CASCADE'),
        primary_key=True
    )
    tag_id: Mapped[int] = mapped_column(
        ForeignKey('tags.id', ondelete='CASCADE'),
        primary_key=True
    )


# object User,  many to many: user, note (access)
class UsersModel(BaseModel):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(25), nullable=False)
    login: Mapped[str] = mapped_column(String(25), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    # one to many : user,note(owner);
    notes: Mapped[list['NotesModel']] = relationship(
        back_populates='author',
        cascade='all, delete-orphan'
    )
    # many to many: user, note (access)
    shared_access: Mapped[list['NotePermissionsModel']] = relationship(
        back_populates='user',
        cascade='all, delete-orphan'
    )


# object note
class NotesModel(BaseModel):
    __tablename__ = 'notes'
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(80), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    #Enum status: draft, reviewed, published
    status: Mapped[NoteStatus] = mapped_column(
        Enum(
            NoteStatus,
            name='note_status_enum',
            native_enum=True,
            create_type=True
        ),
        default=NoteStatus.DRAFT, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    # one to many: user note
    author_id: Mapped[int] = mapped_column(
        ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False
    )
    __table_args__ = (
        Index('ix_notes_created_at', 'created_at'),
        Index('ix_notes_author_id', 'author_id')
    )
    # one to many: user note
    author: Mapped['UsersModel'] = relationship(back_populates='notes')
    # many to many note tag
    tags: Mapped[list['TagsModel']] = relationship(
        secondary='note_tag',
        back_populates='notes')
    # many to many user note (access)
    access_grants: Mapped[list['NotePermissionsModel']] = relationship(
        back_populates='note',
        cascade='all, delete-orphan'
    )


# secondary for many to many user note
class NotePermissionsModel(BaseModel):
    __tablename__ = 'note_permissions'
    id: Mapped[int] = mapped_column(primary_key=True)
    note_id: Mapped[int] = mapped_column(
        ForeignKey('notes.id', ondelete='CASCADE'),
        nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False
    )
    # Enum access status: writer, reader,
    access_status: Mapped[AccessStatus] = mapped_column(
        Enum(
            AccessStatus,
            name='access_status_enum',
            native_enum=True,
            create_type=True
        ),
        nullable=False,
        default=AccessStatus.READER)
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    # ensure unique note's permission for user
    __table_args__ = (UniqueConstraint(
        'note_id',
        'user_id',
        name='uq_note_permissions'),
    )

    note: Mapped['NotesModel'] = relationship(back_populates='access_grants')
    user: Mapped['UsersModel'] = relationship(back_populates='shared_access')


# object tag
class TagsModel(BaseModel):
    __tablename__ = 'tags'
    id: Mapped[int] = mapped_column(primary_key=True)
    tag: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    # many to many tag note
    notes: Mapped[list['NotesModel']] = relationship(
        secondary='note_tag',
        back_populates='tags')

