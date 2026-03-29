import requests
from bs4 import BeautifulSoup
import time
from typing import List, Dict
import logging
from urllib.parse import quote_plus

logger = logging.getLogger(__name__)


class IndianKanoonScraper:
    BASE_URL = "https://indiankanoon.org"

    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
    }

    def search_cases(self, query: str, max_results: int = 5) -> List[Dict]:
        """Search Indian Kanoon and return a list of {name, url} dicts."""
        encoded = quote_plus(query)
        search_url = f"{self.BASE_URL}/search/?formInput={encoded}&pagenum=0"
        cases = []

        try:
            response = requests.get(search_url, headers=self.HEADERS, timeout=20)
            soup = BeautifulSoup(response.content, "html.parser")

            # Primary: div.result blocks with a title link
            result_divs = soup.find_all("div", class_="result")
            for div in result_divs[:max_results]:
                # Title link is usually <a class="result_title"> or first <a>
                a = div.find("a", class_="result_title") or div.find("a", href=True)
                if a:
                    href = a.get("href", "")
                    name = a.get_text(strip=True)
                    if href and name and len(name) > 5:
                        full_url = (
                            self.BASE_URL + href
                            if href.startswith("/")
                            else href
                        )
                        cases.append({"name": name, "url": full_url})

            # Fallback: any /doc/ link on the page
            if not cases:
                for a in soup.find_all("a", href=True):
                    href = a.get("href", "")
                    name = a.get_text(strip=True)
                    if "/doc/" in href and name and len(name) > 8:
                        full_url = (
                            self.BASE_URL + href
                            if href.startswith("/")
                            else href
                        )
                        cases.append({"name": name, "url": full_url})
                        if len(cases) >= max_results:
                            break

            logger.info(f"Indian Kanoon search '{query}': {len(cases)} results")
            time.sleep(1)  # polite rate limit

        except Exception as e:
            logger.error(f"Indian Kanoon search error: {e}")

        return cases

    def get_case_details(self, case_url: str) -> Dict:
        """Fetch judgment text from an Indian Kanoon case page."""
        try:
            response = requests.get(case_url, headers=self.HEADERS, timeout=20)
            soup = BeautifulSoup(response.content, "html.parser")

            judgement_text = ""

            # Try selectors from most to least specific
            selectors = [
                ("div", "judgments"),
                ("div", "doc_content"),
                ("div", "judgment"),
                ("div", "judgement"),
                ("div", "body"),
            ]
            for tag, cls in selectors:
                div = soup.find(tag, class_=cls)
                if div:
                    judgement_text = div.get_text(separator="\n", strip=True)
                    if len(judgement_text) > 200:
                        break

            # Try id-based selectors
            if not judgement_text:
                for id_name in ["judgement", "judgment", "doc"]:
                    div = soup.find("div", id=id_name)
                    if div:
                        judgement_text = div.get_text(separator="\n", strip=True)
                        if len(judgement_text) > 200:
                            break

            # Fallback: collect all <p> text
            if not judgement_text or len(judgement_text) < 100:
                paragraphs = soup.find_all("p")
                judgement_text = "\n".join(
                    p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)
                )

            logger.info(f"Indian Kanoon fetched {case_url}: {len(judgement_text)} chars")

            return {
                "url": case_url,
                "judgement": judgement_text or "Unable to extract judgment text",
                "source": "Indian Kanoon",
            }

        except Exception as e:
            logger.error(f"Indian Kanoon case fetch error: {e}")
            return {}


scraper = IndianKanoonScraper()
