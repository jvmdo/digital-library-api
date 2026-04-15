import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import col, func, select

from app import crud
from app.api.deps import SessionDep, get_current_active_superuser, get_current_user
from app.models import Author, AuthorCreate, AuthorPublic, AuthorsPublic

router = APIRouter(prefix="/authors", tags=["authors"])


@router.get("/", dependencies=[Depends(get_current_user)], response_model=AuthorsPublic)
def read_authors(session: SessionDep, skip: int = 0, limit: int = 100) -> Any:
    """
    Retrieve authors.
    """
    count_statement = select(func.count()).select_from(Author)
    count = session.exec(count_statement).one()
    statement = (
        select(Author).order_by(col(Author.created_at).desc()).offset(skip).limit(limit)
    )
    authors = session.exec(statement).all()

    authors_public = [AuthorPublic.model_validate(author) for author in authors]
    return AuthorsPublic(data=authors_public, count=count)


@router.post(
    "/",
    dependencies=[Depends(get_current_active_superuser)],
    response_model=AuthorPublic,
)
def create_author(*, session: SessionDep, author_in: AuthorCreate) -> Any:
    """
    Create new author.
    """
    author = crud.get_author_by_name(session=session, name=author_in.name)
    if author:
        raise HTTPException(
            status_code=400,
            detail="The author with this name already exists in the system.",
        )
    author = crud.create_author(session=session, author_in=author_in)
    return author


@router.get(
    "/{id}", dependencies=[Depends(get_current_user)], response_model=AuthorPublic
)
def read_author_by_id(id: uuid.UUID, session: SessionDep) -> Any:
    """
    Get author by ID.
    """
    author = crud.get_author_by_id(session=session, author_id=id)
    if not author:
        raise HTTPException(status_code=404, detail="Author not found")
    return author
