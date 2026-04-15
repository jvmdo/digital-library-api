import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import col, func, select

from app import crud
from app.api.deps import SessionDep, get_current_active_superuser, get_current_user
from app.models import Book, BookCreate, BookPublic, BooksPublic

router = APIRouter(prefix="/books", tags=["books"])


@router.get("/", dependencies=[Depends(get_current_user)], response_model=BooksPublic)
def read_books(session: SessionDep, skip: int = 0, limit: int = 100) -> Any:
    """
    Retrieve books.
    """
    count_statement = select(func.count()).select_from(Book)
    count = session.exec(count_statement).one()
    statement = (
        select(Book).order_by(col(Book.created_at).desc()).offset(skip).limit(limit)
    )
    books = session.exec(statement).all()

    books_public = [BookPublic.model_validate(book) for book in books]
    return BooksPublic(data=books_public, count=count)


@router.post(
    "/", dependencies=[Depends(get_current_active_superuser)], response_model=BookPublic
)
def create_book(*, session: SessionDep, book_in: BookCreate) -> Any:
    """
    Create new book.
    """
    if book_in.isbn:
        book = crud.get_book_by_isbn(session=session, isbn=book_in.isbn)
        if book:
            raise HTTPException(
                status_code=400,
                detail="The book with this ISBN already exists in the system.",
            )

    # Validate authors
    for author_id in book_in.author_ids:
        author = crud.get_author_by_id(session=session, author_id=author_id)
        if not author:
            raise HTTPException(
                status_code=400,
                detail=f"Author with id {author_id} not found.",
            )

    book = crud.create_book(session=session, book_in=book_in)
    return book


@router.get(
    "/{id}", dependencies=[Depends(get_current_user)], response_model=BookPublic
)
def read_book_by_id(id: uuid.UUID, session: SessionDep) -> Any:
    """
    Get book by ID.
    """
    book = crud.get_book_by_id(session=session, book_id=id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book
