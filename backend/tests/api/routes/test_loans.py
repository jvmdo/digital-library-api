import uuid

from fastapi.testclient import TestClient
from sqlmodel import Session

from app import crud
from app.core.config import settings
from app.models import BookCopyCreate, BookCreate, UserCreate
from tests.utils.user import authentication_token_from_email
from tests.utils.utils import random_email, random_lower_string


def test_create_loan_success(client: TestClient, db: Session) -> None:
    # Use fresh user
    user_in = UserCreate(email=random_email(), password=random_lower_string())
    crud.create_user(session=db, user_create=user_in)
    headers = authentication_token_from_email(client=client, email=user_in.email, db=db)

    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book = crud.create_book(session=db, book_in=book_in)
    copy = crud.create_book_copy(
        session=db, book_copy_in=BookCopyCreate(book_id=book.id)
    )

    data = {"book_copy_id": str(copy.id)}
    response = client.post(
        f"{settings.API_V1_STR}/loans/",
        headers=headers,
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


def test_create_loan_already_on_loan(client: TestClient, db: Session) -> None:
    # User 1 borrows
    user1_in = UserCreate(email=random_email(), password=random_lower_string())
    crud.create_user(session=db, user_create=user1_in)
    headers1 = authentication_token_from_email(
        client=client, email=user1_in.email, db=db
    )

    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book = crud.create_book(session=db, book_in=book_in)
    copy = crud.create_book_copy(
        session=db, book_copy_in=BookCopyCreate(book_id=book.id)
    )

    data = {"book_copy_id": str(copy.id)}
    client.post(
        f"{settings.API_V1_STR}/loans/",
        headers=headers1,
        json=data,
    )

    # User 2 tries to borrow same copy
    user2_in = UserCreate(email=random_email(), password=random_lower_string())
    crud.create_user(session=db, user_create=user2_in)
    headers2 = authentication_token_from_email(
        client=client, email=user2_in.email, db=db
    )

    response = client.post(
        f"{settings.API_V1_STR}/loans/",
        headers=headers2,
        json=data,
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "This book copy is already on loan"


def test_create_loan_user_limit_reached(client: TestClient, db: Session) -> None:
    user_in = UserCreate(email=random_email(), password=random_lower_string())
    crud.create_user(session=db, user_create=user_in)
    headers = authentication_token_from_email(client=client, email=user_in.email, db=db)

    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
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
            headers=headers,
            json=data,
        )

    # Attempt 4th loan
    data = {"book_copy_id": str(copies[3].id)}
    response = client.post(
        f"{settings.API_V1_STR}/loans/",
        headers=headers,
        json=data,
    )
    assert response.status_code == 400
    assert (
        response.json()["detail"]
        == "User has reached the maximum limit of 3 active loans"
    )


def test_read_loans_filtering_and_ownership(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    db: Session,
) -> None:
    # 1. Create Normal User 1 and their loan
    u1_in = UserCreate(email=random_email(), password=random_lower_string())
    crud.create_user(session=db, user_create=u1_in)
    h1 = authentication_token_from_email(client=client, email=u1_in.email, db=db)

    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book = crud.create_book(session=db, book_in=book_in)
    copy1 = crud.create_book_copy(
        session=db, book_copy_in=BookCopyCreate(book_id=book.id)
    )

    resp1 = client.post(
        f"{settings.API_V1_STR}/loans/",
        headers=h1,
        json={"book_copy_id": str(copy1.id)},
    )
    loan1_id = resp1.json()["id"]

    # 2. Create Normal User 2 and their loan
    u2_in = UserCreate(email=random_email(), password=random_lower_string())
    crud.create_user(session=db, user_create=u2_in)
    h2 = authentication_token_from_email(client=client, email=u2_in.email, db=db)
    copy2 = crud.create_book_copy(
        session=db, book_copy_in=BookCopyCreate(book_id=book.id)
    )

    resp2 = client.post(
        f"{settings.API_V1_STR}/loans/",
        headers=h2,
        json={"book_copy_id": str(copy2.id)},
    )
    loan2_id = resp2.json()["id"]

    # Test: User 1 sees only their loan
    response = client.get(
        f"{settings.API_V1_STR}/loans/",
        headers=h1,
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert any(loan["id"] == loan1_id for loan in data)
    assert all(loan["id"] != loan2_id for loan in data)

    # Test: Superuser sees all loans
    response = client.get(
        f"{settings.API_V1_STR}/loans/",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert any(loan["id"] == loan1_id for loan in data)
    assert any(loan["id"] == loan2_id for loan in data)

    # Test: Filtering status=active
    response = client.get(
        f"{settings.API_V1_STR}/loans/?status=active",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    assert all(loan["returned_at"] is None for loan in response.json()["data"])


def test_return_book_loan(
    client: TestClient,
    db: Session,
) -> None:
    # 1. Create User and their loan
    u1_in = UserCreate(email=random_email(), password=random_lower_string())
    crud.create_user(session=db, user_create=u1_in)
    h1 = authentication_token_from_email(client=client, email=u1_in.email, db=db)

    book_in = BookCreate(
        title=random_lower_string(), isbn=random_lower_string()[:20], author_ids=[]
    )
    book = crud.create_book(session=db, book_in=book_in)
    copy = crud.create_book_copy(
        session=db, book_copy_in=BookCopyCreate(book_id=book.id)
    )

    resp = client.post(
        f"{settings.API_V1_STR}/loans/",
        headers=h1,
        json={"book_copy_id": str(copy.id)},
    )
    loan_id = resp.json()["id"]

    # 2. Return the book
    response = client.post(
        f"{settings.API_V1_STR}/loans/{loan_id}/return",
        headers=h1,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["returned_at"] is not None
    assert content["fine_amount"] == 0.0

    # 3. Try to return again
    response = client.post(
        f"{settings.API_V1_STR}/loans/{loan_id}/return",
        headers=h1,
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Loan already returned"

    # 4. Try to return someone else's loan
    u2_in = UserCreate(email=random_email(), password=random_lower_string())
    crud.create_user(session=db, user_create=u2_in)
    h2 = authentication_token_from_email(client=client, email=u2_in.email, db=db)

    copy2 = crud.create_book_copy(
        session=db, book_copy_in=BookCopyCreate(book_id=book.id)
    )
    resp2 = client.post(
        f"{settings.API_V1_STR}/loans/",
        headers=h2,
        json={"book_copy_id": str(copy2.id)},
    )
    loan2_id = resp2.json()["id"]

    response = client.post(
        f"{settings.API_V1_STR}/loans/{loan2_id}/return",
        headers=h1,  # User 1 trying to return User 2's loan
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "Not enough permissions"
