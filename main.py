from contextlib import asynccontextmanager
from fastapi import FastAPI, status, HTTPException, Response, Depends, Query
from fastapi.concurrency import run_in_threadpool
import psycopg

import repository
from schemas import (
    NoteResponse,
    NoteCreate,
    NotePagination,
    NoteUpdate,
    UserResponse,
    UserCreate
)
from db import init_db, get_db, pool


# управление запуском и остановкой приложения
@asynccontextmanager
async def lifespan(app: FastAPI):
    await run_in_threadpool(init_db)
    yield
    await run_in_threadpool(pool.close)


# Инициализация FastApi
app = FastAPI(
    title="Notes API",
    description='Study project, FastApi',
    version="0.1.0", lifespan=lifespan)


# Вся логика взаимодействия с базой вынесена в repository.py
# SQL- запросы прописаны в models.py
# Pydantic модели - schemas.py

# Работа с маршрутами.
# Проверочные endpoints
@app.get('/health')
def check_health():
    return {'status':'ok'}


@app.get('/hello')
def say_hello():
    return {"message": "Hello from Notes API"}


# endpoints для заметок
@app.post(
    '/notes',
    status_code=status.HTTP_201_CREATED,
    response_model=NoteResponse
)
def add_notes(
        note_data: NoteCreate,
        conn: psycopg.Connection = Depends(get_db)
) -> NoteResponse:
    try:
        new_note = repository.add_note_in_db(conn, note_data.model_dump())
        conn.commit()
        return NoteResponse.model_validate(new_note)
    except ValueError as e:
        conn.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from e
    except Exception as e:
        conn.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        ) from e


@app.get('/notes', response_model=NotePagination)
def get_notes(
        limit: int=Query(default=10, ge=1, le=100),
        offset: int=Query(default=0, ge=0),
        conn: psycopg.Connection = Depends(get_db)
) -> NotePagination:
    notes, total = repository.get_notes_in_db(conn, limit, offset)
    res_notes = [NoteResponse.model_validate(note) for note in notes]
    return NotePagination(
        limit=limit,
        offset=offset,
        notes=res_notes,
        total=total,
    )


@app.get('/notes/{note_id}', response_model=NoteResponse)
def get_note(
        note_id: int,
        conn: psycopg.Connection = Depends(get_db)
) -> NoteResponse:
    try:
        note = repository.get_note_in_db(conn, note_id)
        return NoteResponse.model_validate(note)
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from e


@app.head('/notes/{note_id}')
def check_note(
        note_id: int,
        conn: psycopg.Connection = Depends(get_db)
) -> Response:
    if not repository.check_note_in_db(conn, note_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Note not found"
        )
    return Response(
        status_code=status.HTTP_200_OK,
        headers={"note-exists": "true"}
    )


@app.patch('/notes/{note_id}', response_model=NoteResponse)
def update_note(
        note_id: int,
        note_data: NoteUpdate,
        conn: psycopg.Connection = Depends(get_db)
) -> NoteResponse:
    update_fields = note_data.model_dump(exclude_unset=True)
    if not update_fields:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="all fields are empty"
        )

    try:
        note = repository.update_note_in_db(conn, note_id, update_fields)
        conn.commit()
        return NoteResponse.model_validate(note)
    except LookupError as e:
        conn.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from e
    except ValueError as e:
        conn.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from e
    except Exception as e:
        conn.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        ) from e


@app.delete('/notes/{note_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_note(
        note_id: int,
        conn: psycopg.Connection = Depends(get_db)
) -> Response:
    try:
        repository.delete_note_in_db(conn, note_id)
        conn.commit()
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from e
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# endpoints для пользователей
@app.post(
    '/users',
    status_code=status.HTTP_201_CREATED,
    response_model=UserResponse
)
def add_user(
        user_data: UserCreate,
        conn: psycopg.Connection = Depends(get_db)
) -> UserResponse:
    try:
        user = repository.add_user_in_db(conn, user_data.model_dump())
        conn.commit()
        return UserResponse.model_validate(user)
    except LookupError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        ) from e


@app.head('/users/{user_id}')
def check_user(
        user_id: int,
        conn: psycopg.Connection = Depends(get_db)
) -> Response:
    if not repository.check_user_in_db(conn, user_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return Response(
        status_code=status.HTTP_200_OK,
        headers={"user-exists": "true"}
    )


@app.get('/users/{user_id}', response_model=UserResponse)
def get_user(
        user_id: int,
        conn: psycopg.Connection = Depends(get_db)
) -> UserResponse:
    try:
        user = repository.get_user_in_db(conn, user_id)
        return UserResponse.model_validate(user)
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from e


@app.get('/users/{user_id}/notes', response_model=NotePagination)
def get_user_notes(
        user_id: int,
        limit: int = Query(default=10, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        conn:psycopg.Connection=Depends(get_db)
) -> NotePagination:
    try:
        notes, total = repository.get_user_notes_in_db(
            conn,
            user_id,
            limit,
            offset
        )
        notes_res = [NoteResponse.model_validate(note) for note in notes]
        return NotePagination(
            total=total,
            notes=notes_res,
            limit=limit,
            offset=offset,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        ) from e


@app.delete('/users/{user_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
        user_id: int,
        conn: psycopg.Connection = Depends(get_db)
) -> Response:
    try:
        repository.delete_user_in_db(conn, user_id)
        conn.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from e