import uuid

from fastapi.testclient import TestClient
from sqlmodel import Session

from app import crud
from app.core.config import settings
from app.models import AuthorCreate, BookCreate
from tests.utils.utils import random_lower_string


def test_create_book_superuser(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    author = crud.create_author(session=db, author_in=AuthorCreate(name=random_lower_string()))
    
    title = random_lower_string()
    isbn = random_lower_string()[:20]
    data = {
        "title": title, 
        "isbn": isbn, 
        "author_ids": [str(author.id)]
    }
    response = client.post(
        f"{settings.API_V1_STR}/books/",
        headers=superuser_token_headers,
        json=data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["title"] == title
    assert content["isbn"] == isbn
    assert len(content["authors"]) == 1
    assert content["authors"][0]["id"] == str(author.id)


def test_create_book_normal_user(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    title = random_lower_string()
    data = {
        "title": title, 
        "author_ids": []
    }
    response = client.post(
        f"{settings.API_V1_STR}/books/",
        headers=normal_user_token_headers,
        json=data,
    )
    assert response.status_code == 403


def test_create_book_duplicate_isbn(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    isbn = random_lower_string()[:20]
    book_in = BookCreate(title=random_lower_string(), isbn=isbn, author_ids=[])
    crud.create_book(session=db, book_in=book_in)
    
    data = {
        "title": random_lower_string(), 
        "isbn": isbn, 
        "author_ids": []
    }
    response = client.post(
        f"{settings.API_V1_STR}/books/",
        headers=superuser_token_headers,
        json=data,
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "The book with this ISBN already exists in the system."


def test_create_book_invalid_author(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    data = {
        "title": random_lower_string(), 
        "author_ids": [str(uuid.uuid4())]
    }
    response = client.post(
        f"{settings.API_V1_STR}/books/",
        headers=superuser_token_headers,
        json=data,
    )
    assert response.status_code == 400
    assert "not found" in response.json()["detail"]


def test_read_books(
    client: TestClient, normal_user_token_headers: dict[str, str], db: Session
) -> None:
    author = crud.create_author(session=db, author_in=AuthorCreate(name=random_lower_string()))
    book1_in = BookCreate(title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[author.id])
    book2_in = BookCreate(title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[author.id])
    crud.create_book(session=db, book_in=book1_in)
    crud.create_book(session=db, book_in=book2_in)
    
    response = client.get(
        f"{settings.API_V1_STR}/books/",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["count"] >= 2
    for book in content["data"]:
        assert "authors" in book
        assert len(book["authors"]) >= 0


def test_read_book_by_id(
    client: TestClient, normal_user_token_headers: dict[str, str], db: Session
) -> None:
    author = crud.create_author(session=db, author_in=AuthorCreate(name=random_lower_string()))
    book_in = BookCreate(title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[author.id])
    book = crud.create_book(session=db, book_in=book_in)
    
    response = client.get(
        f"{settings.API_V1_STR}/books/{book.id}",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["title"] == book.title
    assert len(content["authors"]) == 1
    assert content["authors"][0]["name"] == author.name
