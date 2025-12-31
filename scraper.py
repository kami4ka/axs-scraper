"""AXS event scraper using ScrapingAnt API."""
import time
from typing import List, Optional

import requests
from bs4 import BeautifulSoup

from config import Config
from models import Event, EventCollection
from utils import (
    clean_text,
    extract_event_id,
    make_absolute_url,
    parse_location,
    parse_date_time,
    build_city_url,
    extract_status,
)


class AXSScraper:
    """Scraper for AXS event listings."""

    def __init__(self, api_key: Optional[str] = None, verbose: bool = False):
        """
        Initialize the scraper.

        Args:
            api_key: ScrapingAnt API key (uses env var if not provided)
            verbose: Enable verbose output
        """
        self.api_key = api_key or Config.SCRAPINGANT_API_KEY
        self.verbose = verbose
        self.base_url = Config.BASE_URL

        if not self.api_key:
            raise ValueError(
                "ScrapingAnt API key is required. "
                "Set SCRAPINGANT_API_KEY environment variable or pass api_key parameter."
            )

    def _log(self, message: str) -> None:
        """Print message if verbose mode is enabled."""
        if self.verbose:
            print(message)

    def _fetch_page(self, url: str) -> Optional[str]:
        """
        Fetch page content using ScrapingAnt API.

        Args:
            url: URL to fetch

        Returns:
            HTML content or None if failed
        """
        params = {
            "url": url,
            "x-api-key": self.api_key,
            "browser": str(Config.BROWSER_RENDERING).lower(),
        }

        self._log(f"Fetching: {url}")

        try:
            response = requests.get(
                Config.SCRAPINGANT_API_URL,
                params=params,
                timeout=120,
            )
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            self._log(f"Error fetching {url}: {e}")
            return None

    def _parse_event(self, card: BeautifulSoup) -> Optional[Event]:
        """
        Parse a single event from an event card element.

        Args:
            card: BeautifulSoup element for event card

        Returns:
            Event object or None if parsing failed
        """
        try:
            # Get event ID from data attribute
            event_id = card.get("data-event-id", "")
            if not event_id:
                # Try to get from link
                link = card.select_one(Config.SELECTORS["event_link"])
                if link:
                    event_id = extract_event_id(link.get("href", ""))

            if not event_id:
                return None

            # Get event URL
            link = card.select_one(Config.SELECTORS["event_link"])
            event_url = ""
            if link:
                href = link.get("href", "")
                event_url = make_absolute_url(href, self.base_url)

            # Get title
            title_elem = card.select_one(Config.SELECTORS["event_title"])
            title = clean_text(title_elem.get_text()) if title_elem else ""

            # Get location
            location_elem = card.select_one(Config.SELECTORS["event_location"])
            location_text = clean_text(location_elem.get_text()) if location_elem else ""
            venue, city, state, country = parse_location(location_text)

            # Get date/time
            date_elem = card.select_one(Config.SELECTORS["event_date"])
            date_text = clean_text(date_elem.get_text()) if date_elem else ""
            date, event_time = parse_date_time(date_text)

            # Get status
            card_text = card.get_text()
            status = extract_status(card_text)

            if not title:
                return None

            return Event(
                event_id=event_id,
                title=title,
                venue=venue,
                city=city,
                state=state,
                country=country,
                date=date,
                time=event_time,
                status=status,
                url=event_url,
            )

        except Exception as e:
            self._log(f"Error parsing event: {e}")
            return None

    def _parse_events_from_html(self, html: str) -> List[Event]:
        """
        Parse all events from HTML content.

        Args:
            html: HTML content

        Returns:
            List of Event objects
        """
        soup = BeautifulSoup(html, "lxml")
        events = []

        # Find all event cards
        cards = soup.select(Config.SELECTORS["event_card"])
        self._log(f"Found {len(cards)} event cards")

        for card in cards:
            event = self._parse_event(card)
            if event:
                events.append(event)

        return events

    def scrape_city_page(
        self,
        city_id: str = None,
        city_slug: str = None,
    ) -> EventCollection:
        """
        Scrape events from a city page.

        Args:
            city_id: City ID (uses default if not provided)
            city_slug: City slug (uses default if not provided)

        Returns:
            EventCollection with scraped events
        """
        city_id = city_id or Config.DEFAULT_CITY_ID
        city_slug = city_slug or Config.DEFAULT_CITY_SLUG

        url = build_city_url(self.base_url, city_id, city_slug)
        html = self._fetch_page(url)

        if not html:
            return EventCollection()

        events = self._parse_events_from_html(html)
        collection = EventCollection()
        collection.add_events(events)

        self._log(f"Extracted {len(collection)} events from city page")
        return collection

    def scrape_multiple_pages(
        self,
        city_id: str = None,
        city_slug: str = None,
        max_pages: int = 2,
    ) -> EventCollection:
        """
        Scrape multiple pages of events from a city.

        Note: AXS uses "load more" style pagination which requires JavaScript.
        This method fetches the same URL multiple times with delays,
        but ScrapingAnt renders only the initial page state.
        For true multi-page scraping, consider using the AXS API directly.

        Args:
            city_id: City ID (uses default if not provided)
            city_slug: City slug (uses default if not provided)
            max_pages: Maximum number of pages to fetch

        Returns:
            EventCollection with all scraped events
        """
        city_id = city_id or Config.DEFAULT_CITY_ID
        city_slug = city_slug or Config.DEFAULT_CITY_SLUG

        collection = EventCollection()
        url = build_city_url(self.base_url, city_id, city_slug)

        for page in range(1, max_pages + 1):
            self._log(f"Fetching page {page}/{max_pages}")
            html = self._fetch_page(url)

            if not html:
                self._log(f"Failed to fetch page {page}")
                break

            events = self._parse_events_from_html(html)
            added = collection.add_events(events)

            self._log(f"Page {page}: Found {len(events)} events, added {added} new")

            if page < max_pages:
                time.sleep(Config.REQUEST_DELAY)

        self._log(f"Total events collected: {len(collection)}")
        return collection

    def scrape_event_page(self, event_url: str) -> Optional[Event]:
        """
        Scrape details from a single event page.

        Args:
            event_url: URL or path to the event page

        Returns:
            Event object or None if failed
        """
        url = make_absolute_url(event_url, self.base_url)
        html = self._fetch_page(url)

        if not html:
            return None

        soup = BeautifulSoup(html, "lxml")

        try:
            event_id = extract_event_id(url)

            # Get title from page heading
            title_elem = soup.select_one("h1")
            title = clean_text(title_elem.get_text()) if title_elem else ""

            # Additional parsing can be added here for event detail pages
            # For now, return basic info

            return Event(
                event_id=event_id,
                title=title,
                venue="",
                city="",
                state="",
                country="",
                date="",
                time="",
                status="Available",
                url=url,
            )

        except Exception as e:
            self._log(f"Error parsing event page: {e}")
            return None
