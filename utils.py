"""Utility functions for AXS scraper."""
import re
from typing import Optional, Tuple
from urllib.parse import urljoin


def clean_text(text: str) -> str:
    """
    Clean and normalize text content.

    Args:
        text: Raw text to clean

    Returns:
        Cleaned text with normalized whitespace
    """
    if not text:
        return ""
    # Remove extra whitespace and normalize
    text = " ".join(text.split())
    # Remove trailing ellipsis from CSS truncation
    text = text.rstrip("…").rstrip("...")
    return text.strip()


def extract_event_id(url: str) -> str:
    """
    Extract event ID from AXS event URL.

    Args:
        url: Event URL like '/events/1234567' or full URL

    Returns:
        Event ID as string
    """
    match = re.search(r"/events/(\d+)", url)
    return match.group(1) if match else ""


def make_absolute_url(path: str, base_url: str) -> str:
    """
    Convert relative path to absolute URL.

    Args:
        path: Relative or absolute path
        base_url: Base URL to join with

    Returns:
        Absolute URL
    """
    if not path:
        return ""
    if path.startswith(("http://", "https://")):
        return path
    return urljoin(base_url, path)


def parse_location(location_text: str) -> Tuple[str, str, str, str]:
    """
    Parse location string into venue, city, state, and country.

    AXS format: "Venue Name, City, STATE, Country"
    Example: "Crypto.com Arena, Los Angeles, CA, United States"

    Args:
        location_text: Full location string

    Returns:
        Tuple of (venue, city, state, country)
    """
    if not location_text:
        return "", "", "", ""

    # Clean trailing ellipsis first
    location_text = location_text.rstrip("…").rstrip("...")

    parts = [p.strip() for p in location_text.split(",")]

    venue = parts[0] if len(parts) > 0 else ""
    city = parts[1] if len(parts) > 1 else ""
    state = parts[2] if len(parts) > 2 else ""
    country = parts[3] if len(parts) > 3 else ""

    return venue, city, state, country


def parse_date_time(date_text: str) -> Tuple[str, str]:
    """
    Parse date/time string into separate date and time.

    AXS formats:
    - "Dec 31, 2025" (no time)
    - "Dec 31, 2025 - 7:00 PM" (with time)
    - "Wed Dec 31, 2025 - 7:00 PM" (with day of week)

    Args:
        date_text: Date/time string

    Returns:
        Tuple of (date, time)
    """
    if not date_text:
        return "", ""

    # Remove day of week prefix if present
    date_text = re.sub(r"^(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+", "", date_text.strip())

    # Check for time separator
    if " - " in date_text:
        parts = date_text.split(" - ", 1)
        date_part = parts[0].strip()
        time_part = parts[1].strip() if len(parts) > 1 else ""
        return date_part, time_part

    return date_text.strip(), ""


def build_city_url(base_url: str, city_id: str, city_slug: str) -> str:
    """
    Build URL for a city events page.

    Args:
        base_url: Base AXS URL
        city_id: City ID number
        city_slug: City slug (e.g., 'los-angeles-ca')

    Returns:
        Full city page URL
    """
    return f"{base_url}/category/cities/{city_id}/{city_slug}"


def parse_results_count(text: str) -> Tuple[int, int]:
    """
    Parse results count text like "Currently Viewing 10/3093 Results".

    Args:
        text: Results count text

    Returns:
        Tuple of (current_count, total_count)
    """
    match = re.search(r"(\d+)/(\d+)", text)
    if match:
        return int(match.group(1)), int(match.group(2))
    return 0, 0


def extract_status(card_text: str) -> str:
    """
    Extract event status from card text.

    Args:
        card_text: Full text content of event card

    Returns:
        Status string (Available, Cancelled, Sold Out, etc.)
    """
    text_lower = card_text.lower()

    if "cancelled" in text_lower:
        return "Cancelled"
    if "sold out" in text_lower:
        return "Sold Out"
    if "postponed" in text_lower:
        return "Postponed"
    if "rescheduled" in text_lower:
        return "Rescheduled"

    return "Available"
