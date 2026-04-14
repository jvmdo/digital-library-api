-- =========================
-- USER
-- =========================
CREATE TABLE users (
    user_id            BIGINT PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    name               VARCHAR(150) NOT NULL,
    email              VARCHAR(150) UNIQUE NOT NULL,
    created_at         TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    active             BOOLEAN NOT NULL DEFAULT TRUE
);


-- =========================
-- AUTHOR
-- =========================
CREATE TABLE authors (
    author_id          BIGINT PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    name               VARCHAR(150) NOT NULL
);


-- =========================
-- BOOK
-- =========================
CREATE TABLE books (
    book_id            BIGINT PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    title              VARCHAR(255) NOT NULL,
    isbn               VARCHAR(20) UNIQUE,
    publication_year   INT
);


-- =========================
-- BOOK <-> AUTHOR (M:N)
-- =========================
CREATE TABLE book_authors (
    book_id    BIGINT NOT NULL,
    author_id  BIGINT NOT NULL,
    PRIMARY KEY (book_id, author_id),
    FOREIGN KEY (book_id) REFERENCES books(book_id),
    FOREIGN KEY (author_id) REFERENCES authors(author_id)
);


-- =========================
-- BOOK COPIES
-- =========================
CREATE TABLE book_copies (
    id                BIGINT PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    book_id           BIGINT NOT NULL,
    acquisition_date  DATE,
    FOREIGN KEY (book_id) REFERENCES books(book_id)
);


-- =========================
-- LOAN
-- =========================
CREATE TABLE loans (
    id        BIGINT PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    user_id        BIGINT NOT NULL,
    copy_id        BIGINT NOT NULL,
    borrowed_at    DATE NOT NULL DEFAULT CURRENT_DATE,
    due_date       DATE NOT NULL,
    returned_at    DATE,
    fine_amount    FLOAT,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (copy_id) REFERENCES book_copies(copy_id)
);


-- =========================
-- INDEXES
-- =========================
CREATE INDEX idx_loans_user_id 
ON loans(user_id);

CREATE INDEX idx_loans_copy_id 
ON loans(copy_id);

CREATE INDEX idx_loans_active 
ON loans(return_date);

CREATE INDEX idx_book_copies_book_id 
ON book_copies(book_id);