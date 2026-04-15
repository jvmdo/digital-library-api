import uuid

from sqlmodel import Session

from app import crud
from app.models import AuthorCreate, BookCreate
from tests.utils.utils import random_lower_string


def test_create_book(db: Session) -> None:
    author_name = random_lower_string()
    author = crud.create_author(session=db, author_in=AuthorCreate(name=author_name))
    
    title = random_lower_string()
    isbn = random_lower_string()[:20]
    publication_year = 2024
    book_in = BookCreate(
        title=title, 
        isbn=isbn, 
        publication_year=publication_year,
        author_ids=[author.id]
    )
    book = crud.create_book(session=db, book_in=book_in)
    
    assert book.title == title
    assert book.isbn == isbn
    assert book.publication_year == publication_year
    assert len(book.authors) == 1
    assert book.authors[0].id == author.id


def test_create_book_multiple_authors(db: Session) -> None:
    author1 = crud.create_author(session=db, author_in=AuthorCreate(name=random_lower_string()))
    author2 = crud.create_author(session=db, author_in=AuthorCreate(name=random_lower_string()))
    
    title = random_lower_string()
    isbn = random_lower_string()[:20]
    book_in = BookCreate(
        title=title, 
        isbn=isbn, 
        author_ids=[author1.id, author2.id]
    )
    book = crud.create_book(session=db, book_in=book_in)
    
    assert len(book.authors) == 2
    author_ids = [a.id for a in book.authors]
    assert author1.id in author_ids
    assert author2.id in author_ids


def test_get_book_by_isbn(db: Session) -> None:
    isbn = random_lower_string()[:20]
    book_in = BookCreate(title=random_lower_string(), isbn=isbn, author_ids=[])
    book = crud.create_book(session=db, book_in=book_in)
    
    stored_book = crud.get_book_by_isbn(session=db, isbn=isbn)
    assert stored_book
    assert stored_book.id == book.id
    assert stored_book.isbn == isbn


def test_get_book_by_id(db: Session) -> None:
    book_in = BookCreate(title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[])
    book = crud.create_book(session=db, book_in=book_in)
    
    stored_book = crud.get_book_by_id(session=db, book_id=book.id)
    assert stored_book
    assert stored_book.id == book.id
    assert stored_book.title == book.title
