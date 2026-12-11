
-- Aadukalam Sports Arena Booking System
-- Database schema

DROP TABLE IF EXISTS bookings;
DROP TABLE IF EXISTS courts;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'customer'
        CHECK (role IN ('customer', 'staff'))
);

CREATE TABLE courts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    sport TEXT NOT NULL
        CHECK (sport IN ('Football', 'Badminton', 'Cricket')),
    price_per_hour INTEGER NOT NULL
        CHECK (price_per_hour > 0),
    is_active INTEGER NOT NULL DEFAULT 1
        CHECK (is_active IN (0, 1))
);

CREATE TABLE bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    court_id INTEGER NOT NULL,
    play_date TEXT NOT NULL,
    start_hour INTEGER NOT NULL
        CHECK (start_hour BETWEEN 6 AND 21),
    hours INTEGER NOT NULL
        CHECK (hours BETWEEN 1 AND 3),
    amount INTEGER NOT NULL
        CHECK (amount > 0),
    status TEXT NOT NULL DEFAULT 'booked'
        CHECK (status IN ('booked', 'cancelled')),
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (court_id) REFERENCES courts(id),
    CHECK (start_hour + hours <= 22)
);
