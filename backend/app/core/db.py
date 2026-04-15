import random
from datetime import timedelta, timezone

from faker import Faker
from sqlmodel import Session, create_engine, select

from app import crud
from app.core.config import settings
from app.models import (
    AuthorCreate,
    BookCopyCreate,
    BookCreate,
    LoanCreate,
    User,
    UserCreate,
)

engine = create_engine(str(settings.SQLALCHEMY_DATABASE_URI))

fake = Faker()


def populate_library_data(session: Session) -> None:
    # 1. Create Users
    users = []
    for _ in range(10):
        email = fake.unique.email()
        user_in = UserCreate(
            email=email,
            password="password123",  # Simple password for testing
            full_name=fake.name(),
        )
        users.append(crud.create_user(session=session, user_create=user_in))

    # 2. Create Authors
    authors = []
    for _ in range(5):
        author_in = AuthorCreate(name=fake.name())
        authors.append(crud.create_author(session=session, author_in=author_in))

    # 3. Create Books
    books = []
    for _ in range(20):
        # Assign 1 to 2 random authors
        assigned_authors = random.sample(authors, random.randint(1, 2))
        book_in = BookCreate(
            title=fake.catch_phrase(),
            isbn=fake.unique.isbn13(),
            publication_year=random.randint(1900, 2026),
            author_ids=[a.id for a in assigned_authors],
        )
        books.append(crud.create_book(session=session, book_in=book_in))

    # 4. Create Book Copies
    copies = []
    for book in books:
        # 1 to 5 copies per book
        for _ in range(random.randint(1, 5)):
            copy_in = BookCopyCreate(
                book_id=book.id,
                acquisition_date=fake.date_time_between(
                    start_date="-2y", end_date="now", tzinfo=timezone.utc
                ),
            )
            copies.append(crud.create_book_copy(session=session, book_copy_in=copy_in))

    # 5. Create Loans
    # Create some active loans and some historical ones
    for _ in range(15):
        user = random.choice(users)
        # Ensure user doesn't have > 3 active loans (business rule)
        active_count = crud.get_active_loans_count_for_user(
            session=session, user_id=user.id
        )
        if active_count >= 3:
            continue

        # Choose a copy that is available
        available_copies = [
            c
            for c in copies
            if crud.is_book_copy_available(session=session, copy_id=c.id)
        ]
        if not available_copies:
            break

        copy = random.choice(available_copies)

        loan_in = LoanCreate(book_copy_id=copy.id)
        loan = crud.create_loan(session=session, loan_in=loan_in, user_id=user.id)

        # Randomly decide if it's an old loan (already returned)
        if random.choice([True, False]):
            # Set a past borrowed_at
            loan.borrowed_at = fake.date_time_between(
                start_date="-1y", end_date="-1m", tzinfo=timezone.utc
            )
            loan.due_date = loan.borrowed_at + timedelta(days=14)
            session.add(loan)
            # Process return
            crud.return_loan(session=session, db_loan=loan)


def init_db(session: Session) -> None:
    # Tables should be created with Alembic migrations
    # But if you don't want to use migrations, create
    # the tables un-commenting the next lines
    # from sqlmodel import SQLModel

    # This works because the models are already imported and registered from app.models
    # SQLModel.metadata.create_all(engine)

    user = session.exec(
        select(User).where(User.email == settings.FIRST_SUPERUSER)
    ).first()
    if not user:
        user_in = UserCreate(
            email=settings.FIRST_SUPERUSER,
            password=settings.FIRST_SUPERUSER_PASSWORD,
            is_superuser=True,
        )
        user = crud.create_user(session=session, user_create=user_in)

        # Only populate library data if we just created the superuser (fresh DB)
        populate_library_data(session)
