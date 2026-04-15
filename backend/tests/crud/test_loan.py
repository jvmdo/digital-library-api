from datetime import datetime, timedelta, timezone

import pytest
from sqlmodel import Session

from app import crud
from app.models import BookCopyCreate, BookCreate, LoanCreate, UserCreate
from tests.utils.utils import random_email, random_lower_string


def test_create_loan(db: Session) -> None:
    user_in = UserCreate(email=random_email(), password=random_lower_string())
    user = crud.create_user(session=db, user_create=user_in)
    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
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
    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book = crud.create_book(session=db, book_in=book_in)

    copy1 = crud.create_book_copy(
        session=db, book_copy_in=BookCopyCreate(book_id=book.id)
    )
    copy2 = crud.create_book_copy(
        session=db, book_copy_in=BookCopyCreate(book_id=book.id)
    )

    assert crud.get_active_loans_count_for_user(session=db, user_id=user.id) == 0

    crud.create_loan(
        session=db, loan_in=LoanCreate(book_copy_id=copy1.id), user_id=user.id
    )
    assert crud.get_active_loans_count_for_user(session=db, user_id=user.id) == 1

    crud.create_loan(
        session=db, loan_in=LoanCreate(book_copy_id=copy2.id), user_id=user.id
    )
    assert crud.get_active_loans_count_for_user(session=db, user_id=user.id) == 2


def test_is_book_copy_available(db: Session) -> None:
    user_in = UserCreate(email=random_email(), password=random_lower_string())
    user = crud.create_user(session=db, user_create=user_in)
    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book = crud.create_book(session=db, book_in=book_in)
    copy = crud.create_book_copy(
        session=db, book_copy_in=BookCopyCreate(book_id=book.id)
    )

    assert crud.is_book_copy_available(session=db, copy_id=copy.id) is True

    crud.create_loan(
        session=db, loan_in=LoanCreate(book_copy_id=copy.id), user_id=user.id
    )
    assert crud.is_book_copy_available(session=db, copy_id=copy.id) is False


def test_get_loans(db: Session) -> None:
    user1_in = UserCreate(email=random_email(), password=random_lower_string())
    user1 = crud.create_user(session=db, user_create=user1_in)
    user2_in = UserCreate(email=random_email(), password=random_lower_string())
    user2 = crud.create_user(session=db, user_create=user2_in)

    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book = crud.create_book(session=db, book_in=book_in)

    # Copy 1: Active, Not Overdue (user 1)
    copy1 = crud.create_book_copy(
        session=db, book_copy_in=BookCopyCreate(book_id=book.id)
    )
    loan1 = crud.create_loan(
        session=db, loan_in=LoanCreate(book_copy_id=copy1.id), user_id=user1.id
    )

    # Copy 2: Returned (user 1)
    copy2 = crud.create_book_copy(
        session=db, book_copy_in=BookCopyCreate(book_id=book.id)
    )
    loan2 = crud.create_loan(
        session=db, loan_in=LoanCreate(book_copy_id=copy2.id), user_id=user1.id
    )
    loan2.returned_at = datetime.now(timezone.utc)
    db.add(loan2)
    db.commit()

    # Copy 3: Active, Overdue (user 2)
    copy3 = crud.create_book_copy(
        session=db, book_copy_in=BookCopyCreate(book_id=book.id)
    )
    loan3 = crud.create_loan(
        session=db, loan_in=LoanCreate(book_copy_id=copy3.id), user_id=user2.id
    )
    loan3.due_date = datetime.now(timezone.utc) - timedelta(days=1)
    db.add(loan3)
    db.commit()

    # Test filter by user
    user1_loans = crud.get_loans(session=db, user_id=user1.id)
    assert len(user1_loans) == 2
    assert all(loan.user_id == user1.id for loan in user1_loans)

    # Test filter active
    active_loans = crud.get_loans(session=db, is_active=True)
    assert any(loan.id == loan1.id for loan in active_loans)
    assert any(loan.id == loan3.id for loan in active_loans)
    assert all(loan.returned_at is None for loan in active_loans)


def test_get_loan_by_id(db: Session) -> None:
    user_in = UserCreate(email=random_email(), password=random_lower_string())
    user = crud.create_user(session=db, user_create=user_in)
    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book = crud.create_book(session=db, book_in=book_in)
    copy = crud.create_book_copy(
        session=db, book_copy_in=BookCopyCreate(book_id=book.id)
    )
    loan = crud.create_loan(
        session=db, loan_in=LoanCreate(book_copy_id=copy.id), user_id=user.id
    )

    stored_loan = crud.get_loan_by_id(session=db, loan_id=loan.id)
    assert stored_loan
    assert stored_loan.id == loan.id


def test_return_loan_on_time(db: Session) -> None:
    user_in = UserCreate(email=random_email(), password=random_lower_string())
    user = crud.create_user(session=db, user_create=user_in)
    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book = crud.create_book(session=db, book_in=book_in)
    copy = crud.create_book_copy(
        session=db, book_copy_in=BookCopyCreate(book_id=book.id)
    )
    loan = crud.create_loan(
        session=db, loan_in=LoanCreate(book_copy_id=copy.id), user_id=user.id
    )

    returned_loan = crud.return_loan(session=db, db_loan=loan)
    assert returned_loan.returned_at is not None
    assert returned_loan.fine_amount == 0.0


def test_return_loan_overdue(db: Session) -> None:
    user_in = UserCreate(email=random_email(), password=random_lower_string())
    user = crud.create_user(session=db, user_create=user_in)
    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book = crud.create_book(session=db, book_in=book_in)
    copy = crud.create_book_copy(
        session=db, book_copy_in=BookCopyCreate(book_id=book.id)
    )
    loan = crud.create_loan(
        session=db, loan_in=LoanCreate(book_copy_id=copy.id), user_id=user.id
    )

    # Force overdue by 2 days and a bit
    loan.due_date = datetime.now(timezone.utc) - timedelta(days=2, hours=1)
    db.add(loan)
    db.commit()

    returned_loan = crud.return_loan(session=db, db_loan=loan)
    assert returned_loan.returned_at is not None
    # 2 days and some hours = 3 days fine = 3 * 2.0 = 6.0
    assert returned_loan.fine_amount == 6.0


def test_create_loan_limit_enforced(db: Session) -> None:
    user_in = UserCreate(email=random_email(), password=random_lower_string())
    user = crud.create_user(session=db, user_create=user_in)
    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book = crud.create_book(session=db, book_in=book_in)

    copies = [
        crud.create_book_copy(session=db, book_copy_in=BookCopyCreate(book_id=book.id))
        for _ in range(4)
    ]

    # Create 3 loans successfully
    for i in range(3):
        crud.create_loan(
            session=db, loan_in=LoanCreate(book_copy_id=copies[i].id), user_id=user.id
        )

    # Attempt 4th loan
    with pytest.raises(
        ValueError, match="User has reached the maximum limit of 3 active loans"
    ):
        crud.create_loan(
            session=db, loan_in=LoanCreate(book_copy_id=copies[3].id), user_id=user.id
        )
