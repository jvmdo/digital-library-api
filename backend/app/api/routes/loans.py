from typing import Any

from fastapi import APIRouter, HTTPException

from app import crud
from app.api.deps import CurrentUser, SessionDep
from app.models import LoanCreate, LoanPublic

router = APIRouter(prefix="/loans", tags=["loans"])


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
