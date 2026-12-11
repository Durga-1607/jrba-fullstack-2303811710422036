
-- Q1: Active courts, most expensive first
SELECT id, name, sport, price_per_hour
FROM courts
WHERE is_active = 1
ORDER BY price_per_hour DESC, id ASC;


-- Q2: Booked reservations on 12 December 2026
SELECT
    b.id,
    c.name AS court_name,
    u.name AS customer_name,
    b.start_hour,
    b.hours
FROM bookings b
JOIN courts c ON b.court_id = c.id
JOIN users u ON b.user_id = u.id
WHERE b.status = 'booked'
  AND b.play_date = '2026-12-12'
ORDER BY b.court_id, b.start_hour;


-- Q3: Booking count and revenue for every active court
SELECT
    c.name,
    COUNT(b.id) AS bookings,
    COALESCE(SUM(b.amount), 0) AS revenue
FROM courts c
LEFT JOIN bookings b
    ON c.id = b.court_id
    AND b.status = 'booked'
WHERE c.is_active = 1
GROUP BY c.id, c.name
ORDER BY revenue DESC;


-- Q4: Spending by each customer
SELECT
    u.name,
    COUNT(b.id) AS bookings,
    SUM(b.amount) AS total_spent
FROM users u
JOIN bookings b ON u.id = b.user_id
WHERE u.role = 'customer'
  AND b.status = 'booked'
GROUP BY u.id, u.name
ORDER BY total_spent DESC;


-- Q5: Bookings overlapping 19:00 to 21:00
SELECT id, start_hour, hours
FROM bookings
WHERE court_id = 1
  AND play_date = '2026-12-12'
  AND status = 'booked'
  AND start_hour < 21
  AND start_hour + hours > 19
ORDER BY start_hour;
