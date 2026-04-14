# Development Roadmap - Digital Library Management System

## Phase 1 — Book Catalog

The Book Catalog provides the foundational data for the entire system. It delivers the immediate value of a digital repository.

- Step 1: The system creates and lists authors via the API.
- Step 2: The system registers and lists books linked to authors.
- Step 3: The system registers and lists individual copies of a book.

## Phase 2 — Loan System

The Loan System is the primary business logic. It transforms a simple catalog into a library management system by managing loans of specific book copies.

- Step 1: The system records new loans for available book copies by existing users.
- Step 2: The system lists all active and overdue loans.
- Step 3: The system processes book returns with automatic fine calculation for overdue items.
- Step 4: The system restricts new loans for users who have reached the maximum limit of 3 active loans.

## Phase 3 — User Management

While a base user model exists, this phase focuses on the "Infrastructure" and "User-Centric" features: public registration, profile lookups, and historical data across all interactions.

- Step 1: The system registers new users and retrieves existing user profiles by ID.
- Step 2: The system displays all historical and current loans associated with a specific user.
