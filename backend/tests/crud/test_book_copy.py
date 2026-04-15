from datetime import datetime, timezone

from sqlmodel import Session

from app import crud
from app.models import BookCopyCreate, BookCreate
from tests.utils.utils import random_lower_string


def test_create_book_copy(db: Session) -> None:
    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book = crud.create_book(session=db, book_in=book_in)

    acquisition_date = datetime.now(timezone.utc)
    book_copy_in = BookCopyCreate(book_id=book.id, acquisition_date=acquisition_date)
    book_copy = crud.create_book_copy(session=db, book_copy_in=book_copy_in)

    assert book_copy.book_id == book.id
    assert book_copy.acquisition_date == acquisition_date
    assert book_copy.id is not None


def test_get_book_copy_by_id(db: Session) -> None:
    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book = crud.create_book(session=db, book_in=book_in)
    book_copy_in = BookCopyCreate(book_id=book.id)
    book_copy = crud.create_book_copy(session=db, book_copy_in=book_copy_in)

    stored_copy = crud.get_book_copy_by_id(session=db, copy_id=book_copy.id)
    assert stored_copy
    assert stored_copy.id == book_copy.id
    assert stored_copy.book_id == book.id


def test_get_book_copies(db: Session) -> None:
    book1_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book1 = crud.create_book(session=db, book_in=book1_in)
    book2_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book2 = crud.create_book(session=db, book_in=book2_in)

    crud.create_book_copy(session=db, book_copy_in=BookCopyCreate(book_id=book1.id))
    crud.create_book_copy(session=db, book_copy_in=BookCopyCreate(book_id=book1.id))
    crud.create_book_copy(session=db, book_copy_in=BookCopyCreate(book_id=book2.id))

    # Test getting all copies
    all_copies = crud.get_book_copies(session=db)
    assert len(all_copies) >= 3

    # Test filtering by book_id
    book1_copies = crud.get_book_copies(session=db, book_id=book1.id)
    assert len(book1_copies) == 2
    for copy in book1_copies:
        assert copy.book_id == book1.id

    book2_copies = crud.get_book_copies(session=db, book_id=book2.id)
    assert len(book2_copies) == 1
    assert book2_copies[0].book_id == book2.id
