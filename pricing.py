
# pricing.py - Aadukalam Sports Arena price rules
# Starter file supplied in the assessment.
# We will fix its bugs in Task 4.

from datetime import date

OPEN_HOUR = 6
CLOSE_HOUR = 22
MAX_HOURS = 3
PEAK_FROM = 18
PEAK_MULTIPLIER = 1.25
WEEKEND_EXTRA = 100
GST_PERCENT = 18


def is_peak(hour):
    """Return True if the slot that starts at this hour is a peak-hour slot."""
    return hour > PEAK_FROM


def is_weekend(play_date):
    """Return True if play_date (YYYY-MM-DD) is a Saturday or Sunday."""
    return date.fromisoformat(play_date).weekday() >= 5


def hourly_rate(price_per_hour, play_date, hour):
    """Return the price in whole rupees for one hour that starts at this hour."""
    rate = price_per_hour

    if is_peak(hour):
        rate = int(price_per_hour * PEAK_MULTIPLIER)

    if is_weekend(play_date):
        rate += WEEKEND_EXTRA

    return rate


def check_slot(start_hour, hours):
    """Return an error message if the arena cannot take this booking, or None if it can."""
    if hours < 1 or hours > MAX_HOURS:
        return "A booking must be 1 to 3 hours"

    if start_hour < OPEN_HOUR:
        return "Arena opens at 06:00"

    if start_hour + hours >= CLOSE_HOUR:
        return "Arena closes at 22:00"

    return None


def quote(price_per_hour, play_date, start_hour, hours):
    """Return the price breakdown: lines, subtotal, gst and total."""
    lines = []
    subtotal = 0

    for hour in range(start_hour, start_hour + hours):
        rate = hourly_rate(price_per_hour, play_date, hour)

        lines.append({
            "hour": hour,
            "rate": rate
        })

        subtotal += rate

    gst = int(subtotal * GST_PERCENT / 100)

    return {
        "lines": lines,
        "subtotal": subtotal,
        "gst": gst,
        "total": subtotal + gst
    }
