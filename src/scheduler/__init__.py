"""
src/scheduler.py

Study session scheduler grounded in cognitive science principles:

1. Spacing Effect — distributing study over multiple sessions improves retention
   more than massed practice (cramming).
2. Backloading curve — sessions get slightly longer closer to the deadline,
   matching natural motivation curves and memory consolidation needs.
3. Session length caps — research suggests 25-60 min focused sessions are optimal;
   we cap at 60 min per assignment per day.
4. Daily load cap — max 3-4 sessions/day across all assignments to avoid burnout.
5. Priority weighting — higher priority assignments get scheduled earlier in the
   available window, giving more buffer time.
"""

import math
from datetime import date, timedelta


MAX_SESSION_MINS = 60       # hard cap per assignment per day
MAX_SESSIONS_PER_DAY = 4   # across all assignments
MIN_SESSION_MINS = 25       # minimum useful session length


def _available_days(start: date, end: date, blocked: set[str]) -> list[date]:
    """Return all days from start up to (not including) end that aren't blocked."""
    days = []
    current = start
    while current < end:
        if current.isoformat() not in blocked:
            days.append(current)
        current += timedelta(days=1)
    return days


def _backload_weights(n: int) -> list[float]:
    """
    Generate n weights that increase toward the end of the study window.
    Uses a mild exponential curve so early sessions exist but later ones
    are slightly longer — matching the spacing + urgency curve.
    """
    if n == 1:
        return [1.0]
    # exponential base slightly above 1 for a gentle curve
    raw = [math.exp(0.3 * i) for i in range(n)]
    total = sum(raw)
    return [w / total for w in raw]


def _priority_order(assignments: list[dict]) -> list[dict]:
    """Sort assignments so high priority ones are scheduled first each day."""
    order = {"High": 0, "Medium": 1, "Low": 2}
    return sorted(assignments, key=lambda a: order.get(a.get("priority", "Medium"), 1))


def generate_schedule(
    assignments: list[dict],
    blocked_days: list[str],
) -> list[dict]:
    """
    Given a list of assignment dicts and blocked day strings,
    return a list of study session dicts ready to insert into the DB.

    Each session dict contains:
        assignment_id, session_date, duration_mins,
        session_number, total_sessions
    """
    blocked = set(blocked_days)
    today = date.today()
    sessions = []

    # Track how many sessions are already scheduled per day
    day_load: dict[str, int] = {}

    sorted_assignments = _priority_order(assignments)

    for a in sorted_assignments:
        assignment_id = a["id"]
        due = date.fromisoformat(a["due_date"][:10])
        total_mins = int(a["est_hours"] * 60)

        if due <= today:
            continue  # skip overdue assignments

        available = _available_days(today, due, blocked)

        if not available:
            continue

        # ── How many sessions do we need? ──────────────────────────────────
        # Each session is capped at MAX_SESSION_MINS.
        # We want at least enough sessions to cover the total time,
        # but also enough spread for the spacing effect (aim for ~1 per day
        # up to the number of available days).
        min_sessions_needed = math.ceil(total_mins / MAX_SESSION_MINS)
        # Spread across at most 2/3 of available days (leave buffer)
        ideal_sessions = max(min_sessions_needed, min(len(available), max(2, len(available) * 2 // 3)))
        n_sessions = min(ideal_sessions, len(available))

        # ── Pick which days to use ─────────────────────────────────────────
        # Prefer days that aren't already fully loaded, spread across window
        candidate_days = []
        step = max(1, len(available) // n_sessions)
        for i in range(n_sessions):
            idx = min(i * step, len(available) - 1)
            d = available[idx]
            # avoid days already at max load
            if day_load.get(d.isoformat(), 0) < MAX_SESSIONS_PER_DAY:
                candidate_days.append(d)

        # If we couldn't find enough clean days, fill from remaining available
        if len(candidate_days) < n_sessions:
            used = set(d.isoformat() for d in candidate_days)
            for d in available:
                if d.isoformat() not in used and day_load.get(d.isoformat(), 0) < MAX_SESSIONS_PER_DAY:
                    candidate_days.append(d)
                if len(candidate_days) >= n_sessions:
                    break

        candidate_days = sorted(candidate_days)[:n_sessions]

        if not candidate_days:
            continue

        # ── Distribute minutes across sessions using backload curve ────────
        weights = _backload_weights(len(candidate_days))
        raw_mins = [w * total_mins for w in weights]

        # Clamp each session to [MIN_SESSION_MINS, MAX_SESSION_MINS]
        clamped = [max(MIN_SESSION_MINS, min(MAX_SESSION_MINS, round(m))) for m in raw_mins]

        # Adjust last session to absorb any rounding difference
        diff = total_mins - sum(clamped[:-1])
        clamped[-1] = max(MIN_SESSION_MINS, min(MAX_SESSION_MINS, diff))

        # ── Build session records ──────────────────────────────────────────
        for i, (d, mins) in enumerate(zip(candidate_days, clamped)):
            sessions.append({
                "assignment_id": assignment_id,
                "session_date": d.isoformat(),
                "duration_mins": mins,
                "session_number": i + 1,
                "total_sessions": len(candidate_days),
            })
            day_load[d.isoformat()] = day_load.get(d.isoformat(), 0) + 1

    return sessions
