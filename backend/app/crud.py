import math
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlmodel import Session, func, select

from app.core.security import get_password_hash, verify_password
from app.models import (
    Author,
    AuthorCreate,
    Book,
    BookCopy,
    BookCopyCreate,
    BookCreate,
    Item,
    ItemCreate,
    Loan,
    LoanCreate,
    User,
    UserCreate,
    UserUpdate,
)


def create_user(*, session: Session, user_create: UserCreate) -> User:
    db_obj = User.model_validate(
        user_create, update={"hashed_password": get_password_hash(user_create.password)}
    )
    session.add(db_obj)
    session.commit()
    session.refresh(db_obj)
    return db_obj


def update_user(*, session: Session, db_user: User, user_in: UserUpdate) -> Any:
    user_data = user_in.model_dump(exclude_unset=True)
    extra_data = {}
    if "password" in user_data:
        password = user_data["password"]
        hashed_password = get_password_hash(password)
        extra_data["hashed_password"] = hashed_password
    db_user.sqlmodel_update(user_data, update=extra_data)
    session.add(db_user)
    session.commit()
    session.refresh(db_user)
    return db_user


def get_user_by_email(*, session: Session, email: str) -> User | None:
    statement = select(User).where(User.email == email)
    session_user = session.exec(statement).first()
    return session_user


# Dummy hash to use for timing attack prevention when user is not found
# This is an Argon2 hash of a random password, used to ensure constant-time comparison
DUMMY_HASH = "$argon2id$v=19$m=65536,t=3,p=4$MjQyZWE1MzBjYjJlZTI0Yw$YTU4NGM5ZTZmYjE2NzZlZjY0ZWY3ZGRkY2U2OWFjNjk"


def authenticate(*, session: Session, email: str, password: str) -> User | None:
    db_user = get_user_by_email(session=session, email=email)
    if not db_user:
        # Prevent timing attacks by running password verification even when user doesn't exist
        # This ensures the response time is similar whether or not the email exists
        verify_password(password, DUMMY_HASH)
        return None
    verified, updated_password_hash = verify_password(password, db_user.hashed_password)
    if not verified:
        return None
    if updated_password_hash:
        db_user.hashed_password = updated_password_hash
        session.add(db_user)
        session.commit()
        session.refresh(db_user)
    return db_user


def create_item(*, session: Session, item_in: ItemCreate, owner_id: uuid.UUID) -> Item:
    db_item = Item.model_validate(item_in, update={"owner_id": owner_id})
    session.add(db_item)
    session.commit()
    session.refresh(db_item)
    return db_item


def create_author(*, session: Session, author_in: AuthorCreate) -> Author:
    db_obj = Author.model_validate(author_in)
    session.add(db_obj)
    session.commit()
    session.refresh(db_obj)
    return db_obj


def get_author_by_name(*, session: Session, name: str) -> Author | None:
    statement = select(Author).where(Author.name == name)
    session_author = session.exec(statement).first()
    return session_author


def get_author_by_id(*, session: Session, author_id: uuid.UUID) -> Author | None:
    session_author = session.get(Author, author_id)
    return session_author


def create_book(*, session: Session, book_in: BookCreate) -> Book:
    # Exclude author_ids from validation as it's not in the Book table model
    db_obj = Book.model_validate(book_in)

    # Handle author associations
    for author_id in book_in.author_ids:
        author = session.get(Author, author_id)
        if author:
            db_obj.authors.append(author)

    session.add(db_obj)
    session.commit()
    session.refresh(db_obj)
    return db_obj


def get_book_by_isbn(*, session: Session, isbn: str) -> Book | None:
    statement = select(Book).where(Book.isbn == isbn)
    session_book = session.exec(statement).first()
    return session_book


def get_book_by_id(*, session: Session, book_id: uuid.UUID) -> Book | None:
    session_book = session.get(Book, book_id)
    return session_book


def create_book_copy(*, session: Session, book_copy_in: BookCopyCreate) -> BookCopy:
    db_obj = BookCopy.model_validate(book_copy_in)
    session.add(db_obj)
    session.commit()
    session.refresh(db_obj)
    return db_obj


def get_book_copy_by_id(*, session: Session, copy_id: uuid.UUID) -> BookCopy | None:
    session_copy = session.get(BookCopy, copy_id)
    return session_copy


def get_book_copies(
    *,
    session: Session,
    book_id: uuid.UUID | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[BookCopy]:
    statement = select(BookCopy)
    if book_id:
        statement = statement.where(BookCopy.book_id == book_id)
    statement = statement.offset(skip).limit(limit)
    session_copies = session.exec(statement).all()
    return list(session_copies)


def get_active_loans_count_for_user(*, session: Session, user_id: uuid.UUID) -> int:
    statement = (
        select(func.count())
        .select_from(Loan)
        .where(Loan.user_id == user_id)
        .where(Loan.returned_at == None)  # noqa: E711
    )
    count = session.exec(statement).one()
    return count


def get_loans_count_by_user(*, session: Session, user_id: uuid.UUID) -> int:
    statement = select(func.count()).select_from(Loan).where(Loan.user_id == user_id)
    count = session.exec(statement).one()
    return count


def is_book_copy_available(*, session: Session, copy_id: uuid.UUID) -> bool:
    statement = (
        select(func.count())
        .select_from(Loan)
        .where(Loan.book_copy_id == copy_id)
        .where(Loan.returned_at == None)  # noqa: E711
    )
    count = session.exec(statement).one()
    return count == 0


def create_loan(*, session: Session, loan_in: LoanCreate, user_id: uuid.UUID) -> Loan:
    active_loans_count = get_active_loans_count_for_user(
        session=session, user_id=user_id
    )
    if active_loans_count >= 3:
        raise ValueError("User has reached the maximum limit of 3 active loans")

    now = datetime.now(timezone.utc)
    due_date = now + timedelta(days=14)
    db_obj = Loan.model_validate(
        loan_in, update={"user_id": user_id, "borrowed_at": now, "due_date": due_date}
    )
    session.add(db_obj)
    session.commit()
    session.refresh(db_obj)
    return db_obj


def get_loans(
    *,
    session: Session,
    user_id: uuid.UUID | None = None,
    is_active: bool | None = None,
    is_overdue: bool | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[Loan]:
    statement = select(Loan)
    if user_id:
        statement = statement.where(Loan.user_id == user_id)

    if is_active is not None:
        if is_active:
            statement = statement.where(Loan.returned_at == None)  # noqa: E711
        else:
            statement = statement.where(Loan.returned_at != None)  # noqa: E711

    if is_overdue is not None:
        now = datetime.now(timezone.utc)
        if is_overdue:
            # Overdue means active AND past due date
            statement = statement.where(Loan.returned_at == None)  # noqa: E711
            statement = statement.where(Loan.due_date < now)
        else:
            # Not overdue (either returned OR active but not past due date)
            from sqlmodel import or_

            statement = statement.where(
                or_(
                    Loan.returned_at != None,  # noqa: E711
                    Loan.due_date >= now,
                )
            )

    statement = statement.offset(skip).limit(limit)
    session_loans = session.exec(statement).all()
    return list(session_loans)


def get_loan_by_id(*, session: Session, loan_id: uuid.UUID) -> Loan | None:
    return session.get(Loan, loan_id)


def return_loan(*, session: Session, db_loan: Loan) -> Loan:
    now = datetime.now(timezone.utc)
    db_loan.returned_at = now

    if now > db_loan.due_date:
        seconds_overdue = (now - db_loan.due_date).total_seconds()
        days_overdue = math.ceil(seconds_overdue / 86400)
        db_loan.fine_amount = float(days_overdue * 2.0)
    else:
        db_loan.fine_amount = 0.0

    session.add(db_loan)
    session.commit()
    session.refresh(db_loan)
    return db_loan
