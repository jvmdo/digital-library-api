import uuid

from fastapi.testclient import TestClient
from sqlmodel import Session

from app import crud
from app.core.config import settings
from app.models import BookCopyCreate, BookCreate
from tests.utils.utils import random_lower_string


def test_create_loan_success(
    client: TestClient, normal_user_token_headers: dict[str, str], db: Session
) -> None:
    book_in = BookCreate(title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[])
    book = crud.create_book(session=db, book_in=book_in)
    copy = crud.create_book_copy(session=db, book_copy_in=BookCopyCreate(book_id=book.id))

    data = {"book_copy_id": str(copy.id)}
    response = client.post(
        f"{settings.API_V1_STR}/loans/",
        headers=normal_user_token_headers,
        json=data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["book_copy_id"] == str(copy.id)
    assert "id" in content
    assert content["returned_at"] is None


def test_create_loan_not_found_copy(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    data = {"book_copy_id": str(uuid.uuid4())}
    response = client.post(
        f"{settings.API_V1_STR}/loans/",
        headers=normal_user_token_headers,
        json=data,
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Book copy not found"


def test_create_loan_already_on_loan(
    client: TestClient, normal_user_token_headers: dict[str, str], db: Session
) -> None:
    book_in = BookCreate(title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[])
    book = crud.create_book(session=db, book_in=book_in)
    copy = crud.create_book_copy(session=db, book_copy_in=BookCopyCreate(book_id=book.id))

    # First loan
    data = {"book_copy_id": str(copy.id)}
    client.post(
        f"{settings.API_V1_STR}/loans/",
        headers=normal_user_token_headers,
        json=data,
    )

    # Second loan attempt for the same copy
    response = client.post(
        f"{settings.API_V1_STR}/loans/",
        headers=normal_user_token_headers,
        json=data,
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "This book copy is already on loan"


def test_create_loan_user_limit_reached(
    client: TestClient, normal_user_token_headers: dict[str, str], db: Session
) -> None:
    book_in = BookCreate(title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[])
    book = crud.create_book(session=db, book_in=book_in)

    copies = [
        crud.create_book_copy(session=db, book_copy_in=BookCopyCreate(book_id=book.id))
        for _ in range(4)
    ]

    # Create 3 loans
    for i in range(3):
        data = {"book_copy_id": str(copies[i].id)}
        client.post(
            f"{settings.API_V1_STR}/loans/",
            headers=normal_user_token_headers,
            json=data,
        )

    # Attempt 4th loan
    data = {"book_copy_id": str(copies[3].id)}
    response = client.post(
        f"{settings.API_V1_STR}/loans/",
        headers=normal_user_token_headers,
        json=data,
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "User has reached the maximum limit of 3 active loans"
