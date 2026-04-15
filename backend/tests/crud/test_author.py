import uuid

from sqlmodel import Session

from app import crud
from app.models import AuthorCreate
from tests.utils.utils import random_lower_string


def test_create_author(db: Session) -> None:
    name = random_lower_string()
    author_in = AuthorCreate(name=name)
    author = crud.create_author(session=db, author_in=author_in)
    assert author.name == name
    assert hasattr(author, "id")
    assert isinstance(author.id, uuid.UUID)


def test_get_author_by_name(db: Session) -> None:
    name = random_lower_string()
    author_in = AuthorCreate(name=name)
    author = crud.create_author(session=db, author_in=author_in)
    stored_author = crud.get_author_by_name(session=db, name=name)
    assert stored_author
    assert stored_author.name == name
    assert stored_author.id == author.id


def test_get_author_by_id(db: Session) -> None:
    name = random_lower_string()
    author_in = AuthorCreate(name=name)
    author = crud.create_author(session=db, author_in=author_in)
    stored_author = crud.get_author_by_id(session=db, author_id=author.id)
    assert stored_author
    assert stored_author.name == name
    assert stored_author.id == author.id


def test_get_non_existent_author_by_id(db: Session) -> None:
    stored_author = crud.get_author_by_id(session=db, author_id=uuid.uuid4())
    assert stored_author is None
