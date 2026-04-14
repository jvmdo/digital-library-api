# Roadmap Reasoning - Digital Library Management System

This document explains the classification of requirements and the architectural strategy behind the project roadmap.

## Requirements Classification

### Standalone

- **Author Management**: The system can manage authors independently of other entities.
- **Book Management**: The system can manage books once authors are available.
- **Book Copy Management**: The system manages individual physical copies of a book, which is a prerequisite for the Loan System.
- **Loan Management**: The core logic of borrowing books can be implemented once books, their copies, and users exist.
- **User Registration**: A public-facing entry point that can be built independently.

### Enhancement

- **Fine Calculation**: This extends the "Return Book" functionality and is implemented as part of the Loan System.
- **Loan Limits**: This extends the "Borrow Book" functionality and is implemented as part of the Loan System to enforce business rules.
- **Loan History**: This extends both the Loan System and User Management by providing a consolidated view of historical data.
- **Availability Check**: This is a dynamic status derived from active loans on book copies, enhancing the Book Catalog's utility.

### Cross-cutting

- **Authentication/Authorization**: Applied incrementally. While the project starts with a base authentication system, resource-level permissions (e.g., only superusers can register books) are added with each feature.
- **Error Handling**: Standardized error responses are implemented alongside each API endpoint.
- **Input Validation**: Pydantic schemas for data integrity are implemented for every new model.

## Dependency Reasoning & Strategy

The roadmap follows the **Core App First** strategy:

1. **Phase 1: Book Catalog** - This is the foundational data for the entire library. It includes Authors, Books, and Book Copies. Without physical copies, the system cannot represent what is actually being lent.
2. **Phase 2: Loan System** - This is the primary business logic. It transforms a simple catalog into a library management system by managing loans of specific book copies.
3. **Phase 3: User Management** - While a base user model exists, this phase focuses on the "Infrastructure" and "User-Centric" features: public registration, profile lookups, and historical data across all interactions. This completes the end-to-end user experience.

Every step in each phase results in a fully functional, testable API state, ensuring progressive enhancement of the system's capabilities.
