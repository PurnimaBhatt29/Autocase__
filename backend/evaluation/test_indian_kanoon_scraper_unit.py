"""Unit tests for Indian Kanoon result and legacy judgment extraction."""

import os
import sys
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scrapers.indian_kanoon_scraper import IndianKanoonScraper


def test_search_does_not_append_the_restrictive_doctypes_filter():
    html = b"""
        <div class="result">
            <div class="result_title">
                <a href="/doc/12345/">Navtej Singh Johar v. Union of India</a>
            </div>
        </div>
    """
    with patch(
        "scrapers.indian_kanoon_scraper.requests.get",
        return_value=SimpleNamespace(content=html),
    ) as get, patch("scrapers.indian_kanoon_scraper.time.sleep"):
        results = IndianKanoonScraper().search_cases(
            "Navtej Singh Johar v. Union of India"
        )

    assert results[0]["url"] == "https://indiankanoon.org/doc/12345/"
    assert "doctypes" not in get.call_args.args[0].lower()


def test_search_uses_current_json_titles_instead_of_full_document_link_text():
    html = b'''
        <script id="ai-overview-data" type="application/json">
          {"results": [{"title": "Naz Foundation vs Government Of Nct Of Delhi on 2 July, 2009"}]}
        </script>
        <a href="/doc/100472805/">Full Document</a>
    '''
    with patch(
        "scrapers.indian_kanoon_scraper.requests.get",
        return_value=SimpleNamespace(content=html),
    ), patch("scrapers.indian_kanoon_scraper.time.sleep"):
        results = IndianKanoonScraper().search_cases("Naz Foundation", max_results=1)

    assert results == [{
        "name": "Naz Foundation vs Government Of Nct Of Delhi on 2 July, 2009",
        "url": "https://indiankanoon.org/doc/100472805/",
    }]


def test_legacy_preformatted_judgment_is_extracted():
    judgment = "This is the legacy judgment text. " * 10
    html = (
        "<html><head><title>Example v. State - Indian Kanoon</title></head>"
        f"<body><pre>{judgment}</pre></body></html>"
    ).encode()
    with patch(
        "scrapers.indian_kanoon_scraper.requests.get",
        return_value=SimpleNamespace(content=html),
    ):
        details = IndianKanoonScraper().get_case_details(
            "https://indiankanoon.org/doc/12345/"
        )

    assert details["case_name"] == "Example v. State"
    assert details["judgement"] == judgment.strip()


if __name__ == "__main__":
    test_search_does_not_append_the_restrictive_doctypes_filter()
    test_search_uses_current_json_titles_instead_of_full_document_link_text()
    test_legacy_preformatted_judgment_is_extracted()
    print("Indian Kanoon scraper tests passed")
