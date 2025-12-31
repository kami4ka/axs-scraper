#!/usr/bin/env python3
"""Main entry point for AXS scraper."""
import argparse
import sys
from pathlib import Path

from scraper import AXSScraper
from config import Config


def main():
    """Run the AXS scraper."""
    parser = argparse.ArgumentParser(
        description="Scrape events from AXS.com using ScrapingAnt API"
    )
    parser.add_argument(
        "--city-id",
        default=Config.DEFAULT_CITY_ID,
        help=f"City ID to scrape (default: {Config.DEFAULT_CITY_ID} - Los Angeles)",
    )
    parser.add_argument(
        "--city-slug",
        default=Config.DEFAULT_CITY_SLUG,
        help=f"City slug (default: {Config.DEFAULT_CITY_SLUG})",
    )
    parser.add_argument(
        "--pages",
        type=int,
        default=1,
        help="Number of pages to scrape (default: 1)",
    )
    parser.add_argument(
        "--output",
        "-o",
        default="output/axs_events.csv",
        help="Output CSV file path (default: output/axs_events.csv)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Also export to JSON format",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose output",
    )
    parser.add_argument(
        "--api-key",
        help="ScrapingAnt API key (or set SCRAPINGANT_API_KEY env var)",
    )

    args = parser.parse_args()

    # Create output directory if needed
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        scraper = AXSScraper(api_key=args.api_key, verbose=args.verbose)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"Scraping AXS events for city: {args.city_slug}")
    print(f"Pages to scrape: {args.pages}")

    if args.pages > 1:
        collection = scraper.scrape_multiple_pages(
            city_id=args.city_id,
            city_slug=args.city_slug,
            max_pages=args.pages,
        )
    else:
        collection = scraper.scrape_city_page(
            city_id=args.city_id,
            city_slug=args.city_slug,
        )

    if not collection.events:
        print("No events found.")
        sys.exit(0)

    # Export results
    collection.to_csv(str(output_path))
    print(f"Exported {len(collection)} events to {output_path}")

    if args.json:
        json_path = output_path.with_suffix(".json")
        collection.to_json(str(json_path))
        print(f"Exported {len(collection)} events to {json_path}")

    # Print summary
    print("\n--- Summary ---")
    print(f"Total events: {len(collection)}")

    available = collection.get_by_status("Available")
    cancelled = collection.get_by_status("Cancelled")
    print(f"Available: {len(available)}")
    print(f"Cancelled: {len(cancelled)}")

    # Show sample events
    print("\n--- Sample Events ---")
    for event in collection.events[:5]:
        print(f"  [{event.event_id}] {event.title}")
        print(f"    {event.venue}, {event.city}, {event.state}")
        print(f"    {event.date} {event.time} - {event.status}")
        print()


if __name__ == "__main__":
    main()
