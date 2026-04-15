import uuid

from fastapi.testclient import TestClient
from sqlmodel import Session

from app import crud
from app.core.config import settings
from app.models import AuthorCreate
from tests.utils.utils import random_lower_string


def test_create_author_superuser(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    name = random_lower_string()
    data = {"name": name}
    response = client.post(
        f"{settings.API_V1_STR}/authors/",
        headers=superuser_token_headers,
        json=data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["name"] == name
    assert "id" in content

    author = crud.get_author_by_name(session=db, name=name)
    assert author
    assert author.name == name


def test_create_author_normal_user(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    name = random_lower_string()
    data = {"name": name}
    response = client.post(
        f"{settings.API_V1_STR}/authors/",
        headers=normal_user_token_headers,
        json=data,
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "The user doesn't have enough privileges"


def test_create_author_duplicate_name(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    name = random_lower_string()
    author_in = AuthorCreate(name=name)
    crud.create_author(session=db, author_in=author_in)

    data = {"name": name}
    response = client.post(
        f"{settings.API_V1_STR}/authors/",
        headers=superuser_token_headers,
        json=data,
    )
    assert response.status_code == 400
    assert (
        response.json()["detail"]
        == "The author with this name already exists in the system."
    )


def test_read_authors(
    client: TestClient, normal_user_token_headers: dict[str, str], db: Session
) -> None:
    name1 = random_lower_string()
    name2 = random_lower_string()
    crud.create_author(session=db, author_in=AuthorCreate(name=name1))
    crud.create_author(session=db, author_in=AuthorCreate(name=name2))

    response = client.get(
        f"{settings.API_V1_STR}/authors/",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert "data" in content
    assert "count" in content
    assert content["count"] >= 2

    names = [author["name"] for author in content["data"]]
    assert name1 in names
    assert name2 in names


def test_read_author_by_id(
    client: TestClient, normal_user_token_headers: dict[str, str], db: Session
) -> None:
    name = random_lower_string()
    author = crud.create_author(session=db, author_in=AuthorCreate(name=name))

    response = client.get(
        f"{settings.API_V1_STR}/authors/{author.id}",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["name"] == name
    assert content["id"] == str(author.id)


def test_read_author_by_id_not_found(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    response = client.get(
        f"{settings.API_V1_STR}/authors/{uuid.uuid4()}",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Author not found"
