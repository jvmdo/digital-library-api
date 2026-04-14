# Digital Library Management System

A REST API for a digital library built with FastAPI, designed to manage users, books, authors, and loans.

## Architectural Decisions

This project follows a modern, scalable architecture based on the official FastAPI recommendations. Below are the key architectural decisions:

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
