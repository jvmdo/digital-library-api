import uuid

from fastapi.testclient import TestClient
from sqlmodel import Session

from app import crud
from app.core.config import settings
from app.models import BookCopyCreate, BookCreate
from tests.utils.utils import random_lower_string


def test_create_book_copy_superuser(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book = crud.create_book(session=db, book_in=book_in)

    data = {"book_id": str(book.id)}
    response = client.post(
        f"{settings.API_V1_STR}/book-copies/",
        headers=superuser_token_headers,
        json=data,
    )

    assert response.status_code == 200
    content = response.json()
    assert content["book_id"] == str(book.id)
    assert "id" in content


def test_create_book_copy_normal_user(
    client: TestClient, normal_user_token_headers: dict[str, str], db: Session
) -> None:
    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book = crud.create_book(session=db, book_in=book_in)

    data = {"book_id": str(book.id)}

    response = client.post(
        f"{settings.API_V1_STR}/book-copies/",
        headers=normal_user_token_headers,
        json=data,
    )

    assert response.status_code == 403


def test_create_book_copy_invalid_book(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    data = {"book_id": str(uuid.uuid4())}

    response = client.post(
        f"{settings.API_V1_STR}/book-copies/",
        headers=superuser_token_headers,
        json=data,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Book not found."


def test_read_book_copies(
    client: TestClient, normal_user_token_headers: dict[str, str], db: Session
) -> None:
    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book = crud.create_book(session=db, book_in=book_in)
    crud.create_book_copy(session=db, book_copy_in=BookCopyCreate(book_id=book.id))

    response = client.get(
        f"{settings.API_V1_STR}/book-copies/",
        headers=normal_user_token_headers,
    )

    assert response.status_code == 200
    content = response.json()
    assert content["count"] >= 1


def test_read_book_copies_filter_by_book(
    client: TestClient, normal_user_token_headers: dict[str, str], db: Session
) -> None:
    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book = crud.create_book(session=db, book_in=book_in)
    crud.create_book_copy(session=db, book_copy_in=BookCopyCreate(book_id=book.id))

    response = client.get(
        f"{settings.API_V1_STR}/book-copies/?book_id={book.id}",
        headers=normal_user_token_headers,
    )

    assert response.status_code == 200
    content = response.json()
    assert content["count"] >= 1
    for copy in content["data"]:
        assert copy["book_id"] == str(book.id)


def test_read_book_copy_by_id(
    client: TestClient, normal_user_token_headers: dict[str, str], db: Session
) -> None:
    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book = crud.create_book(session=db, book_in=book_in)
    book_copy = crud.create_book_copy(
        session=db, book_copy_in=BookCopyCreate(book_id=book.id)
    )

    response = client.get(
        f"{settings.API_V1_STR}/book-copies/{book_copy.id}",
        headers=normal_user_token_headers,
    )

    assert response.status_code == 200
    content = response.json()
    assert content["id"] == str(book_copy.id)
    assert content["book_id"] == str(book.id)
