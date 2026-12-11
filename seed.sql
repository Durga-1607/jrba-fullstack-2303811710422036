
-- Sample users
INSERT INTO users (id, name, email, password_hash, role) VALUES
(1, 'Nandhini Velu', 'nandhini@aadukalam.in', 'set-by-app', 'staff'),
(2, 'Arun Kumar', 'arun@example.com', 'set-by-app', 'customer'),
(3, 'Divya R', 'divya@example.com', 'set-by-app', 'customer'),
(4, 'Farhan S', 'farhan@example.com', 'set-by-app', 'customer');

-- Sample courts
INSERT INTO courts (id, name, sport, price_per_hour, is_active) VALUES
(1, 'Turf A (5-a-side)', 'Football', 1200, 1),
(2, 'Turf B (7-a-side)', 'Football', 1800, 1),
(3, 'Badminton Court 1', 'Badminton', 400, 1),
(4, 'Badminton Court 2', 'Badminton', 400, 1),
(5, 'Cricket Net', 'Cricket', 300, 1),
(6, 'Badminton Court 3', 'Badminton', 400, 0);

-- Sample bookings
INSERT INTO bookings (id, user_id, court_id, play_date, start_hour, hours, amount, status) VALUES
(1, 2, 1, '2026-12-12', 18, 2, 3776, 'booked'),
(2, 3, 3, '2026-12-12', 7, 1, 590, 'booked'),
(3, 4, 1, '2026-12-12', 20, 1, 1888, 'booked'),
(4, 2, 5, '2026-12-14', 19, 1, 443, 'booked'),
(5, 3, 2, '2026-12-13', 16, 2, 4484, 'cancelled'),
(6, 4, 3, '2026-12-14', 6, 2, 944, 'booked'),
(7, 3, 2, '2026-12-12', 9, 3, 6726, 'booked'),
(8, 2, 4, '2026-12-15', 21, 1, 590, 'cancelled');
