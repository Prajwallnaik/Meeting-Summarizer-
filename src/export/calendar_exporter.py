"""
Calendar export module using icalendar.

Creates .ics files with VTODO/VEVENT entries for action items with deadlines.
"""

from datetime import datetime, timedelta
from pathlib import Path

from icalendar import Calendar, Todo, Event


def export_to_calendar(
    action_items: list[dict],
    title: str = "Meeting Action Items",
    output_dir: str = "data/outputs",
) -> str:
    """
    Export action items with deadlines to an .ics calendar file.

    Creates one VTODO entry per action item where the deadline is not
    "not specified". Items without deadlines are skipped.

    Args:
        action_items: List of action item dicts with task, owner, deadline,
                      and confidence keys.
        title: Calendar title / meeting name.
        output_dir: Directory to save the .ics file.

    Returns:
        str: Path to the generated .ics file, or empty string if no
             items had valid deadlines.
    """
    # Ensure output directory exists
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # Filter items with actual deadlines
    items_with_deadlines = [
        item for item in action_items
        if item.get("deadline", "not specified").lower() != "not specified"
    ]

    if not items_with_deadlines:
        print("No action items with deadlines to export to calendar.")
        return ""

    # Create calendar
    cal = Calendar()
    cal.add("prodid", "-//Meeting Summarizer//EN")
    cal.add("version", "2.0")
    cal.add("x-wr-calname", title)

    for item in items_with_deadlines:
        todo = Todo()
        todo.add("summary", item.get("task", "Untitled task"))
        todo.add("description", (
            f"Owner: {item.get('owner', 'unassigned')}\n"
            f"Confidence: {item.get('confidence', 'unknown')}\n"
            f"Deadline: {item.get('deadline', 'not specified')}"
        ))

        # Try to parse the deadline into a date
        due_date = _parse_deadline(item.get("deadline", ""))
        if due_date:
            todo.add("due", due_date)

        todo.add("status", "NEEDS-ACTION")
        todo.add("priority", _confidence_to_priority(item.get("confidence", "low")))

        cal.add_component(todo)

    # Generate filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"meeting_{timestamp}.ics"
    file_path = output_path / filename

    # Write .ics file
    file_path.write_bytes(cal.to_ical())
    print(f"Calendar file saved: {file_path}")

    return str(file_path)


def _parse_deadline(deadline_str: str) -> datetime:
    """
    Attempt to parse a deadline string into a datetime object.

    Handles common formats like "2024-07-05", "next Friday",
    "end of sprint", "Thursday", etc.

    Args:
        deadline_str: The deadline string from the action item.

    Returns:
        datetime: Parsed datetime, or None if parsing fails.
    """
    if not deadline_str:
        return None

    # Try ISO format first
    try:
        return datetime.strptime(deadline_str, "%Y-%m-%d")
    except ValueError:
        pass

    # Try common date formats
    formats = ["%m/%d/%Y", "%d/%m/%Y", "%B %d, %Y", "%b %d, %Y"]
    for fmt in formats:
        try:
            return datetime.strptime(deadline_str, fmt)
        except ValueError:
            continue

    # Handle relative dates
    deadline_lower = deadline_str.lower()
    today = datetime.now()

    day_map = {
        "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
        "friday": 4, "saturday": 5, "sunday": 6,
    }

    for day_name, day_num in day_map.items():
        if day_name in deadline_lower:
            days_ahead = day_num - today.weekday()
            if days_ahead <= 0:
                days_ahead += 7
            return today + timedelta(days=days_ahead)

    if "tomorrow" in deadline_lower:
        return today + timedelta(days=1)

    if "next week" in deadline_lower:
        return today + timedelta(weeks=1)

    if "end of sprint" in deadline_lower or "end of week" in deadline_lower:
        # Assume Friday of current week
        days_until_friday = 4 - today.weekday()
        if days_until_friday <= 0:
            days_until_friday += 7
        return today + timedelta(days=days_until_friday)

    return None


def _confidence_to_priority(confidence: str) -> int:
    """
    Map confidence level to iCalendar priority value.

    Args:
        confidence: Confidence level ("high", "medium", or "low").

    Returns:
        int: iCalendar priority (1=high, 5=medium, 9=low).
    """
    priority_map = {"high": 1, "medium": 5, "low": 9}
    return priority_map.get(confidence.lower(), 9)
