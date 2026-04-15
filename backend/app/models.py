import uuid
from datetime import datetime, timezone

from pydantic import EmailStr
from sqlalchemy import DateTime
from sqlmodel import Field, Relationship, SQLModel


def get_datetime_utc() -> datetime:
    return datetime.now(timezone.utc)


# Shared properties
class UserBase(SQLModel):
    email: EmailStr = Field(unique=True, index=True, max_length=255)
    is_active: bool = True
    is_superuser: bool = False
    full_name: str | None = Field(default=None, max_length=255)


# Properties to receive via API on creation
class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)


class UserRegister(SQLModel):
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=255)


# Properties to receive via API on update, all are optional
class UserUpdate(UserBase):
    email: EmailStr | None = Field(default=None, max_length=255)  # type: ignore[assignment]
    password: str | None = Field(default=None, min_length=8, max_length=128)


class UserUpdateMe(SQLModel):
    full_name: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = Field(default=None, max_length=255)


class UpdatePassword(SQLModel):
    current_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


# Database model, database table inferred from class name
class User(UserBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    hashed_password: str
    created_at: datetime | None = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    items: list["Item"] = Relationship(back_populates="owner", cascade_delete=True)
    loans: list["Loan"] = Relationship(back_populates="user", cascade_delete=True)


# Properties to return via API, id is always required
class UserPublic(UserBase):
    id: uuid.UUID
    created_at: datetime | None = None


class UsersPublic(SQLModel):
    data: list[UserPublic]
    count: int


class BookAuthor(SQLModel, table=True):
    book_id: uuid.UUID = Field(foreign_key="book.id", primary_key=True)
    author_id: uuid.UUID = Field(foreign_key="author.id", primary_key=True)


# Shared properties
class AuthorBase(SQLModel):
    name: str = Field(min_length=1, max_length=150)


# Properties to receive via API on creation
class AuthorCreate(AuthorBase):
    pass


# Properties to receive via API on update
class AuthorUpdate(AuthorBase):
    name: str | None = Field(default=None, min_length=1, max_length=150)  # type: ignore[assignment]


# Database model, database table inferred from class name
class Author(AuthorBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime | None = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    books: list["Book"] = Relationship(back_populates="authors", link_model=BookAuthor)


# Properties to return via API, id is always required
class AuthorPublic(AuthorBase):
    id: uuid.UUID
    created_at: datetime | None = None


class AuthorsPublic(SQLModel):
    data: list[AuthorPublic]
    count: int


# Shared properties
class BookBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    isbn: str | None = Field(default=None, unique=True, max_length=20)
    publication_year: int | None = Field(default=None)


# Properties to receive via API on creation
class BookCreate(BookBase):
    author_ids: list[uuid.UUID]


# Properties to receive via API on update
class BookUpdate(BookBase):
    title: str | None = Field(default=None, min_length=1, max_length=255)  # type: ignore[assignment]
    author_ids: list[uuid.UUID] | None = None


# Database model, database table inferred from class name
class Book(BookBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime | None = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    authors: list["Author"] = Relationship(
        back_populates="books", link_model=BookAuthor
    )
    copies: list["BookCopy"] = Relationship(back_populates="book", cascade_delete=True)


# Properties to return via API, id is always required
class BookPublic(BookBase):
    id: uuid.UUID
    created_at: datetime | None = None
    authors: list[AuthorPublic] = []


class BooksPublic(SQLModel):
    data: list[BookPublic]
    count: int


# Shared properties
class BookCopyBase(SQLModel):
    book_id: uuid.UUID = Field(foreign_key="book.id", nullable=False)
    acquisition_date: datetime | None = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )


# Properties to receive via API on creation
class BookCopyCreate(BookCopyBase):
    pass


# Properties to receive via API on update
class BookCopyUpdate(SQLModel):
    book_id: uuid.UUID | None = None
    acquisition_date: datetime | None = None


# Database model
class BookCopy(BookCopyBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    book: Book = Relationship(back_populates="copies")
    loans: list["Loan"] = Relationship(back_populates="book_copy", cascade_delete=True)


# Properties to return via API
class BookCopyPublic(BookCopyBase):
    id: uuid.UUID


class BookCopiesPublic(SQLModel):
    data: list[BookCopyPublic]
    count: int


# Shared properties
class LoanBase(SQLModel):
    user_id: uuid.UUID = Field(foreign_key="user.id", nullable=False)
    book_copy_id: uuid.UUID = Field(foreign_key="bookcopy.id", nullable=False)
    borrowed_at: datetime = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    due_date: datetime = Field(sa_type=DateTime(timezone=True), index=True)  # type: ignore
    returned_at: datetime | None = Field(
        default=None,
        sa_type=DateTime(timezone=True),  # type: ignore
        index=True,
    )
    fine_amount: float = Field(default=0.0)


# Properties to receive via API on creation
class LoanCreate(SQLModel):
    book_copy_id: uuid.UUID


# Database model
class Loan(LoanBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    user: User = Relationship(back_populates="loans")
    book_copy: BookCopy = Relationship(back_populates="loans")


# Properties to return via API
class LoanPublic(LoanBase):
    id: uuid.UUID


class LoansPublic(SQLModel):
    data: list[LoanPublic]
    count: int


class UserLoansPublic(SQLModel):
    data: list[LoanPublic]
    count: int


# Shared properties
class ItemBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=255)


# Properties to receive on item creation
class ItemCreate(ItemBase):
    pass


# Properties to receive on item update
class ItemUpdate(ItemBase):
    title: str | None = Field(default=None, min_length=1, max_length=255)  # type: ignore[assignment]


# Database model, database table inferred from class name
class Item(ItemBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime | None = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    owner: User | None = Relationship(back_populates="items")


# Properties to return via API, id is always required
class ItemPublic(ItemBase):
    id: uuid.UUID
    owner_id: uuid.UUID
    created_at: datetime | None = None


class ItemsPublic(SQLModel):
    data: list[ItemPublic]
    count: int


# Generic message
class Message(SQLModel):
    message: str


# JSON payload containing access token
class Token(SQLModel):
    access_token: str
    token_type: str = "bearer"


# Contents of JWT token
class TokenPayload(SQLModel):
    sub: str | None = None


class NewPassword(SQLModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)
