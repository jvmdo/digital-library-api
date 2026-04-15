import uuid
from typing import Any, Literal

from fastapi import APIRouter, HTTPException

from app import crud
from app.api.deps import CurrentUser, SessionDep
from app.models import LoanCreate, LoanPublic, LoansPublic

router = APIRouter(prefix="/loans", tags=["loans"])


@router.get("/", response_model=LoansPublic)
def read_loans(
    session: SessionDep,
    current_user: CurrentUser,
    status: Literal["all", "active", "overdue"] = "all",
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """
    Retrieve loans.
    """
    user_id = None if current_user.is_superuser else current_user.id
    is_active = None
    is_overdue = None

    if status == "active":
        is_active = True
    elif status == "overdue":
        is_overdue = True

    loans = crud.get_loans(
        session=session,
        user_id=user_id,
        is_active=is_active,
        is_overdue=is_overdue,
        skip=skip,
        limit=limit,
    )
    # For count, we need a separate logic if we want exact count of filtered results
    count = len(
        crud.get_loans(
            session=session,
            user_id=user_id,
            is_active=is_active,
            is_overdue=is_overdue,
            limit=None,  # type: ignore
        )
    )

    return LoansPublic(
        data=[LoanPublic.model_validate(loan) for loan in loans], count=count
    )


@router.post("/", response_model=LoanPublic)
def create_loan(
    *, session: SessionDep, current_user: CurrentUser, loan_in: LoanCreate
) -> Any:
    """
    Create new loan.
    """
    # Check if book copy exists
    copy = crud.get_book_copy_by_id(session=session, copy_id=loan_in.book_copy_id)
    if not copy:
        raise HTTPException(status_code=404, detail="Book copy not found")

    # Check book copy availability
    if not crud.is_book_copy_available(session=session, copy_id=loan_in.book_copy_id):
        raise HTTPException(status_code=400, detail="This book copy is already on loan")

    # Check user loan limit
    active_loans_count = crud.get_active_loans_count_for_user(
        session=session, user_id=current_user.id
    )
    if active_loans_count >= 3:
        raise HTTPException(
            status_code=400,
            detail="User has reached the maximum limit of 3 active loans",
        )

    loan = crud.create_loan(session=session, loan_in=loan_in, user_id=current_user.id)
    return loan


@router.post("/{id}/return", response_model=LoanPublic)
def return_book_loan(
    *, session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Any:
    """
    Process book return.
    """
    loan = crud.get_loan_by_id(session=session, loan_id=id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")

    if loan.returned_at:
        raise HTTPException(status_code=400, detail="Loan already returned")

    if not current_user.is_superuser and loan.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    return crud.return_loan(session=session, db_loan=loan)
