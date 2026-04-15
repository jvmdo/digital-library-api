import uuid

from sqlmodel import Session

from app import crud
from app.models import AuthorCreate, BookCopyCreate, BookCreate, Loan, LoanCreate
from tests.utils.utils import random_lower_string


def create_random_loan(db: Session, user_id: uuid.UUID) -> Loan:
    # Create author
    author_in = AuthorCreate(name=random_lower_string())
    author = crud.create_author(session=db, author_in=author_in)

    # Create book
    book_in = BookCreate(title=random_lower_string(), author_ids=[author.id])
    book = crud.create_book(session=db, book_in=book_in)

    # Create book copy
    copy_in = BookCopyCreate(book_id=book.id)
    copy = crud.create_book_copy(session=db, book_copy_in=copy_in)

    # Create loan
    loan_in = LoanCreate(book_copy_id=copy.id)
    return crud.create_loan(session=db, loan_in=loan_in, user_id=user_id)
