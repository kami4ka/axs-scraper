"""Configuration settings for AXS scraper."""
import os


class Config:
    """Scraper configuration."""

    # ScrapingAnt API settings
    SCRAPINGANT_API_KEY = os.getenv("SCRAPINGANT_API_KEY")
    SCRAPINGANT_API_URL = "https://api.scrapingant.com/v2/general"

    # AXS settings
    BASE_URL = "https://www.axs.com"

    # Default city for scraping (Los Angeles)
    DEFAULT_CITY_ID = "5368361"
    DEFAULT_CITY_SLUG = "los-angeles-ca"

    # Scraping settings
    BROWSER_RENDERING = True
    REQUEST_DELAY = 2  # Delay between requests in seconds
    DEFAULT_RESULTS_PER_PAGE = 10

    # CSS Selectors
    SELECTORS = {
        "event_card": '[data-testid="EventItemCard"]',
        "event_title": '[data-testid="ItemCardTitle"]',
        "event_location": '[data-testid="ItemCardLocation"]',
        "event_date": '[data-testid="ItemCardDate"]',
        "event_link": 'a[href*="/events/"]',
        "event_time": "time.c-axs-date__wrapper",
        "cancelled_status": ".c-axs-pill",
        "load_more_button": 'button[class*="SeeMore"]',
        "results_count": '[class*="ViewCount"]',
    }
