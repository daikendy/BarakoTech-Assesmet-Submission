from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Optional


SESSION_TIMEOUT_SECONDS = 30 * 60  # 30 minutes


def parse_timestamp(ts: Any) -> Optional[float]:
    """Normalize ISO-8601 strings and Unix epoch timestamps (s/ms/us) to UTC epoch seconds."""
    if ts is None or isinstance(ts, bool):
        return None

    # Handle numeric Unix timestamps (int, float, or numeric string)
    try:
        val = float(ts)
        if not math.isfinite(val):
            return None

        # Normalize ms (13 digits) or us (16 digits) down to seconds
        if abs(val) > 1e14:      # microseconds
            val /= 1_000_000.0
        elif abs(val) > 1e11:    # milliseconds
            val /= 1_000.0

        return val
    except (ValueError, TypeError, OverflowError):
        pass

    # Handle ISO-8601 strings (e.g., "2026-01-10T09:00:00Z")
    if isinstance(ts, str):
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.timestamp()
        except (ValueError, OverflowError, OSError):
            return None

    return None


def sessionize_events(
    events: list[dict[str, Any]],
    timeout_seconds: int = SESSION_TIMEOUT_SECONDS,
) -> dict[str, dict[str, float | int]]:
    """Group user events into sessions and compute count & average duration (in minutes)."""
    user_timestamps: dict[str, list[float]] = defaultdict(list)

    # 1. Parse, filter invalid records, and group by user
    for event in events:
        user = event.get("user")
        ts = parse_timestamp(event.get("ts"))
        if user is None or ts is None:
            continue
        user_timestamps[user].append(ts)

    results: dict[str, dict[str, float | int]] = {}

    # 2. Sort per user, sessionize, and aggregate
    for user, timestamps in sorted(user_timestamps.items()):
        timestamps.sort()

        session_durations_sec: list[float] = []
        session_start = timestamps[0]
        prev_ts = timestamps[0]

        for curr_ts in timestamps[1:]:
            if (curr_ts - prev_ts) > timeout_seconds:
                session_durations_sec.append(prev_ts - session_start)
                session_start = curr_ts
            prev_ts = curr_ts

        # Close the final session
        session_durations_sec.append(prev_ts - session_start)

        session_count = len(session_durations_sec)
        avg_duration_min = (sum(session_durations_sec) / session_count) / 60.0

        results[user] = {
            "sessions": session_count,
            "avg_duration_minutes": round(avg_duration_min, 2),
        }

    return results


if __name__ == "__main__":
    events = [
        {"user": "a", "ts": "2026-01-10T09:00:00Z", "action": "login"},
        {"user": "a", "ts": "2026-01-10T09:05:00Z", "action": "click"},
        {"user": "b", "ts": "2026-01-10T09:02:00Z", "action": "login"},
        {"user": "a", "ts": "2026-01-10T08:58:00Z", "action": "view"},
        {"user": "a", "ts": "2026-01-10T10:00:00Z", "action": "click"},
        {"user": "c", "ts": "1736500200",           "action": "login"},
        {"user": "b", "ts": "2026-01-10T09:40:00Z", "action": "logout"},
        {"user": "d", "ts": "not-a-date",           "action": "click"},
        {"user": "e", "ts": "2026-01-10T11:00:00Z", "action": "login"},
    ]

    output = sessionize_events(events)
    for user, stats in output.items():
        print(f"User {user}: {stats}")


        """(b) Your output for this data, plus 3–4 sentences explaining any decisions you
        had to make along the way."""

        """
        User a: {'sessions': 2, 'avg_duration_minutes': 3.5}
        User b: {'sessions': 2, 'avg_duration_minutes': 0.0}
        User c: {'sessions': 1, 'avg_duration_minutes': 0.0}
        User e: {'sessions': 1, 'avg_duration_minutes': 0.0}
        
        The data had mixed timestamp formats and wasn't in order,
        so I converted everything to UTC epoch seconds and sorted each user's events before checking gaps.
        I split sessions only when the gap is strictly more than 30 minutes (exactly 30 stays in the same session), 
        counted single-event sessions as 0 minutes, and dropped user d entirely since "not-a-date" can't be parsed and leaves them with no valid events. 
        After reviewing my first version, I hardened the parser so it rejects nan/inf (which float() accepts but would silently break the sorting),
        ignores booleans, catches overflow errors, and converts millisecond/microsecond timestamps to seconds. 
        I also added from __future__ import annotations so the type hints don't crash on older Python versions, 
        and I'd switch to a single-pass streaming version if this had to handle much bigger data, as long as events arrive in order.
        """