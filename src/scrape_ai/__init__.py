"""scrape-ai: A natural language web scraper powered by Claude."""

from scrape_ai.extractor import Extractor
from scrape_ai.models import ExtractionResult, ScrapeConfig
from scrape_ai.scraper import Scraper

__version__ = "0.1.0"
__all__ = ["Extractor", "ExtractionResult", "ScrapeConfig", "Scraper"]
