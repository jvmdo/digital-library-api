
from sqlmodel import Session

from app import crud
from app.models import BookCopyCreate, BookCreate, LoanCreate, UserCreate
from tests.utils.utils import random_email, random_lower_string


def test_create_loan(db: Session) -> None:
    user_in = UserCreate(email=random_email(), password=random_lower_string())
    user = crud.create_user(session=db, user_create=user_in)
    book_in = BookCreate(title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[])
    book = crud.create_book(session=db, book_in=book_in)
    copy_in = BookCopyCreate(book_id=book.id)
    copy = crud.create_book_copy(session=db, book_copy_in=copy_in)

    loan_in = LoanCreate(book_copy_id=copy.id)
    loan = crud.create_loan(session=db, loan_in=loan_in, user_id=user.id)

    assert loan.user_id == user.id
    assert loan.book_copy_id == copy.id
    assert loan.borrowed_at is not None
    assert loan.due_date is not None
    assert loan.returned_at is None
    # Check 14 days difference (approx)
    diff = loan.due_date - loan.borrowed_at
    assert diff.days == 14


def test_get_active_loans_count_for_user(db: Session) -> None:
    user_in = UserCreate(email=random_email(), password=random_lower_string())
    user = crud.create_user(session=db, user_create=user_in)
    book_in = BookCreate(title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[])
    book = crud.create_book(session=db, book_in=book_in)

    copy1 = crud.create_book_copy(session=db, book_copy_in=BookCopyCreate(book_id=book.id))
    copy2 = crud.create_book_copy(session=db, book_copy_in=BookCopyCreate(book_id=book.id))

    assert crud.get_active_loans_count_for_user(session=db, user_id=user.id) == 0

    crud.create_loan(session=db, loan_in=LoanCreate(book_copy_id=copy1.id), user_id=user.id)
    assert crud.get_active_loans_count_for_user(session=db, user_id=user.id) == 1

    crud.create_loan(session=db, loan_in=LoanCreate(book_copy_id=copy2.id), user_id=user.id)
    assert crud.get_active_loans_count_for_user(session=db, user_id=user.id) == 2


def test_is_book_copy_available(db: Session) -> None:
    user_in = UserCreate(email=random_email(), password=random_lower_string())
    user = crud.create_user(session=db, user_create=user_in)
    book_in = BookCreate(title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[])
    book = crud.create_book(session=db, book_in=book_in)
    copy = crud.create_book_copy(session=db, book_copy_in=BookCopyCreate(book_id=book.id))

    assert crud.is_book_copy_available(session=db, copy_id=copy.id) is True

    crud.create_loan(session=db, loan_in=LoanCreate(book_copy_id=copy.id), user_id=user.id)
    assert crud.is_book_copy_available(session=db, copy_id=copy.id) is False
