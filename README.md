# Digital Library Management System

A REST API for a digital library built with FastAPI, designed to manage users, books, authors, and loans.

## Getting Started

- The easiest way is using Docker:
  - Run `docker compose up --build` and wait for services to be completely up.
  - Ready. See [this mini guide](#api-usage-guide) for usage details.

- Without Docker:
  - Get a running Postgres database server URL and update `.env`
  - Install dependencies with `uv sync` from within this directory
  - Active the venv: `source .venv/bin/activate`
  - Start the server: `bash backend/scripts/prestart.sh`
  - Ready. See [this mini guide](#api-usage-guide) for usage details.

## Features

### Book Catalog

- Author Management: Create, list, and retrieve details for book authors.
- Book Inventory: Register books with bibliographic data (title, ISBN, publication year) and link them to one or more authors.
- Physical Copy Tracking: Manage multiple physical copies for each book title to allow simultaneous lending.
- Availability Checking: Automatically track which copies are currently available or on loan.

### Loan System

- Borrowing: Users can borrow available book copies.
- Returns & Fines: Process book returns with automatic fine calculation if returned after the 14-day standard period.
- Monitoring: List all loans with filters for active or overdue status.

### User Management

- Self-Service: Public signup and profile management (update name/email, change password).
- Admin Control: Full CRUD for users, including the ability to promote users to Superusers.
- Activity History: Retrieve a comprehensive history of all current and past loans for any specific user.

### Security & Infrastructure

- Authentication: Secure JWT-based (stateless) authentication.
- Authorization: Granular permissions (e.g., only Admins can add books; Users can only view their own loan history).
- Automatic Documentation: Interactive Swagger UI available at /docs for testing all endpoints.
- Initial Data: Comes with a built-in population script that generates a realistic library environment with users, authors, books, and existing loan records.

## Architectural Decisions

This project follows a modern, scalable architecture based on the official FastAPI template. I chose the template because it ships with great defaults and configurations for development, testing and deployment (which saves me a few hours).

Below are the key architectural decisions.

### Framework & Language

- **FastAPI**: Chosen for its high performance, ease of use, and built-in support for asynchronous programming and automatic OpenAPI/Swagger documentation.
- **Python 3.10+**: Leveraging modern Python features like `match` statements and improved type hinting.
- **Typed Python**: Strict type hinting is enforced throughout the codebase using `mypy` and `ruff`.

### Database & Data Modeling

- **SQLModel**: Used as the ORM (Object-Relational Mapping) layer. It combines **SQLAlchemy** (for database interactions) and **Pydantic** (for data validation and serialization) into a single, unified model definition.
- **PostgreSQL**: The relational database used for persistent storage.
- **Alembic**: Handles database migrations to ensure schema consistency across environments.
- **Separation of Models**: Each entity has distinct Pydantic-based models for different purposes:
  - `Base`: Common fields shared across all models.
  - `Table`: The actual SQLModel that maps to a database table.
  - `Create/Update`: Schemas for receiving data via the API.
  - `Public`: Schemas for returning data to clients, ensuring sensitive information (like password hashes) is never exposed.

### Project Structure

- **app/api/routes/**: Organizes API endpoints by resource (e.g., users, books, loans).
- **app/crud.py**: A dedicated layer for database interactions (Create, Read, Update, Delete) to keep business logic and routing clean.
- **app/core/**: Centralized location for configuration (`config.py`), security utilities (`security.py`), and database session management (`db.py`).
- **app/api/deps.py**: Implements FastAPI's Dependency Injection system for shared resources like database sessions and authentication guards.

### Security & Authentication

- **JWT (JSON Web Tokens)**: Used for stateless, secure authentication.
- **Argon2/Bcrypt**: Industry-standard algorithms for secure password hashing via `pwdlib`.
- **OAuth2 Password Flow**: Implementation for user login and token generation.
- **Dependency-Based Auth**: Authentication and authorization (e.g., superuser checks) are implemented as FastAPI dependencies, making them reusable across routes.

### Data Modeling

See [the schema design](docs/schema-design.sql). Below are few design decisions I think it's worth justify.

- I prefer to not store values that can be derived on query time.
  - Except for `fine_amount` because `loan` is transactional data.

- `authors` table is needed because the requirement states "books are linked to an author". Storing author names directly on `book` would force duplication.

- `book_authors` is a pure junction table.

- `book_copies` is added because the loan system needs to track physical copies, not just titles. Without it, we can't lend the same book to two users simultaneously. `books` holds bibliographic data; `book_copies` holds inventory. This avoids redundant columns like `available_quantity` or `is_available` that can become inconsistent.

## Design Philosophy & Trade-offs

This project is intentionally optimized for **speed and simplicity**. By using **SQLModel** and a unified **CRUD pattern**, boilerplate is significantly reduced.

### What if the project was more complicated

For larger, more complex systems with many contributors or intricate domain logic, I'd choose a structure like the one below:

```bash
app/
├── api/                    # API routes
│   ├── v1/
│   │   ├── endpoints/
│   │   │   ├── users.py
│   │   │   ├── auth.py
│   │   │   └── items.py
│   │   └── router.py
│   └── dependencies.py     # Shared dependencies
├── core/                   # Core configuration
│   ├── config.py
│   ├── security.py
│   └── database.py
├── models/                 # Database models
│   ├── user.py
│   └── item.py
├── schemas/                # Pydantic schemas
│   ├── user.py
│   └── item.py
├── services/               # Business logic
│   ├── user_service.py
│   └── auth_service.py
├── repositories/           # Data access
│   ├── user_repository.py
│   └── item_repository.py
└── main.py                 # Application entry
```

#### Key Differences

- **Models & Schemas**: While the structure above splits database models and Pydantic schemas, we use **SQLModel** to handle both in a more unified way.
- **Layering**: The decoupled architecture adds **Service** and **Repository** layers to further isolate business logic and data access. We currently consolidate these into **CRUD utilities** (`app/crud.py`) to keep things lean.
- **Complexity**: The structure above is better for large teams and complex domain logic, but it adds more files and overhead for simpler applications.

## Tests

The project uses a real PostgreSQL database for both CRUD integration and API E2E tests, managed by a *db fixture* in `conftest.py` that handles session-scoped initialization and cleanup. Authentication is handled via fixtures providing token headers. The *db fixture* is **shared across the entire session**.

## API Usage Guide

This guide describes the sequence of calls needed to test the core library features.

With the server application running, Swagger is available at `localhost:8000/docs`.

With the server application running, OpenAPI is available at `localhost:8000/api/v1/openapi.json`.

### 1. Authentication

Most endpoints require a Bearer token.

- **Endpoint:** `POST /api/v1/login/access-token`
- **Body (Form Data):**
  - `username`: `admin@example.com` (Default)
  - `password`: `12341234`
- **Action:** Copy the `access_token` from the response and use it as a Bearer token in the `Authorization` header for subsequent calls.

### 2. User Registration (Signup)

Colleagues can create their own accounts without an admin.

- **Endpoint:** `POST /api/v1/users/signup`
- **Body (JSON):** `{"email": "user@example.com", "password": "password123", "full_name": "John Doe"}`

### 3. Borrowing a Book (The Sequence)

To borrow a book, you need to find an available copy first.

1. **Find a Book:** `GET /api/v1/books/`
    - Note the `id` of the book you want.
2. **Find an Available Copy:** `GET /api/v1/book_copies/?book_id={book_id}`
    - Note the `id` of a `BookCopy`.
3. **Create the Loan:** `POST /api/v1/loans/`
    - **Body (JSON):** `{"book_copy_id": "{copy_id}"}`
    - *Note: A user can have a maximum of 3 active loans.*

### 4. Returning a Book

- **Find your Active Loan:** `GET /api/v1/loans/?status=active`
- **Process Return:** `POST /api/v1/loans/{loan_id}/return`
  - *Note: This will automatically calculate fines if the return is overdue.*

### 5. Checking History

- **Own History:** `GET /api/v1/users/me/loans`
- **Specific User (Admin only):** `GET /api/v1/users/{user_id}/loans`
