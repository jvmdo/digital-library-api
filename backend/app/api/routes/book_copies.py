import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import func, select

from app import crud
from app.api.deps import SessionDep, get_current_active_superuser, get_current_user
from app.models import BookCopiesPublic, BookCopy, BookCopyCreate, BookCopyPublic

router = APIRouter(prefix="/book-copies", tags=["book-copies"])


@router.get(
    "/", dependencies=[Depends(get_current_user)], response_model=BookCopiesPublic
)
def read_book_copies(
    session: SessionDep,
    book_id: uuid.UUID | None = None,
    skip: int = 0,
    limit: int = 100,
) -> BookCopiesPublic:
    """
    Retrieve book copies.
    """
    if book_id:
        count_statement = (
            select(func.count())
            .select_from(BookCopy)
            .where(BookCopy.book_id == book_id)
        )
    else:
        count_statement = select(func.count()).select_from(BookCopy)

    count = session.exec(count_statement).one()
    copies = crud.get_book_copies(
        session=session, book_id=book_id, skip=skip, limit=limit
    )

    return BookCopiesPublic(
        data=[BookCopyPublic.model_validate(copy) for copy in copies],
        count=count,
    )


@router.post(
    "/",
    dependencies=[Depends(get_current_active_superuser)],
    response_model=BookCopyPublic,
)
def create_book_copy(*, session: SessionDep, book_copy_in: BookCopyCreate) -> BookCopy:
    """
    Create new book copy.
    """
    book = crud.get_book_by_id(session=session, book_id=book_copy_in.book_id)
    if not book:
        raise HTTPException(
            status_code=404,
            detail="Book not found.",
        )
    book_copy = crud.create_book_copy(session=session, book_copy_in=book_copy_in)
    return book_copy


@router.get(
    "/{id}", dependencies=[Depends(get_current_user)], response_model=BookCopyPublic
)
def read_book_copy_by_id(id: uuid.UUID, session: SessionDep) -> BookCopy:
    """
    Get book copy by ID.
    """
    book_copy = crud.get_book_copy_by_id(session=session, copy_id=id)
    if not book_copy:
        raise HTTPException(status_code=404, detail="Book copy not found")
    return book_copy
