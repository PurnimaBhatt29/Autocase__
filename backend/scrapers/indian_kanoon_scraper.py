import requests
from bs4 import BeautifulSoup
import time
import re
import json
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
        # Do not advertise Brotli here.  ``requests`` can only transparently
        # decode it when an optional decoder is installed; without one, the
        # response is parsed as compressed bytes and produces an empty soup.
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
    }

    def search_cases(self, query: str, max_results: int = 5) -> List[Dict]:
        """Search Indian Kanoon and return judgment titles, URLs, and courts."""
        encoded = quote_plus(query)
        search_url = f"{self.BASE_URL}/search/?formInput={encoded}&pagenum=0"
        cases = []

        try:
            response = requests.get(search_url, headers=self.HEADERS, timeout=20)
            # Keep lightweight test doubles compatible while still surfacing
            # real HTTP errors in production responses.
            if hasattr(response, "raise_for_status"):
                response.raise_for_status()
            soup = BeautifulSoup(response.content, "html.parser")

            # Indian Kanoon's current search markup puts a result's visible
            # title in ``h4.result_title`` and its canonical judgment link in
            # a separate ``Full Document`` link within the same article.  The
            # title itself usually points to /docfragment/, so use the paired
            # /doc/ URL rather than rejecting the result.
            result_cards = soup.select("article.result, div.result")
            for card in result_cards:
                title_container = card.select_one(".result_title")
                title_link = title_container.find("a", href=True) if title_container else None
                document_link = next(
                    (
                        anchor for anchor in card.find_all("a", href=True)
                        if "/doc/" in anchor.get("href", "")
                    ),
                    None,
                )
                if not title_link or not document_link:
                    continue
                name = title_container.get_text(" ", strip=True)
                href = document_link.get("href", "")
                if not name or not href:
                    continue
                court_element = card.select_one(".docsource")
                court = court_element.get_text(" ", strip=True) if court_element else ""
                full_url = self.BASE_URL + href if href.startswith("/") else href
                if full_url not in {item["url"] for item in cases}:
                    item = {"name": name, "url": full_url}
                    if court:
                        item["court"] = court
                    cases.append(item)
                if len(cases) >= max_results:
                    break

            # Current Indian Kanoon search pages render document URLs as
            # "Full Document" links and put the real result titles in the
            # public #ai-overview-data JSON block.  Pair the ordered titles
            # with ordered /doc/ links before falling back to older markup.
            overview = soup.find("script", id="ai-overview-data")
            if not cases and overview and overview.string:
                try:
                    payload = json.loads(overview.string)
                    titles = [
                        item.get("title", "").strip()
                        for item in payload.get("results", [])
                    ]
                    doc_links = [
                        anchor.get("href", "")
                        for anchor in soup.find_all("a", href=True)
                        if "/doc/" in anchor.get("href", "")
                    ]
                    for name, href in zip(titles, doc_links):
                        if not name or not href:
                            continue
                        full_url = self.BASE_URL + href if href.startswith("/") else href
                        if full_url not in {item["url"] for item in cases}:
                            cases.append({"name": name, "url": full_url})
                        if len(cases) >= max_results:
                            break
                except (TypeError, ValueError, json.JSONDecodeError) as exc:
                    logger.warning("Indian Kanoon search JSON parse error: %s", exc)

            # Legacy result blocks with a title link.  Do not restrict the
            # search to a document type: older, still-valid judgments are not
            # consistently tagged with the same Indian Kanoon document type.
            if not cases:
                result_divs = soup.find_all(["article", "div"], class_="result")
                for div in result_divs[:max_results]:
                    title_container = div.find(class_="result_title")
                    a = (
                        title_container.find("a", href=True)
                        if title_container else div.find("a", href=True)
                    )
                    href = a.get("href", "") if a else ""
                    name = (
                        title_container.get_text(" ", strip=True)
                        if title_container else (a.get_text(" ", strip=True) if a else "")
                    )
                    if href and name and len(name) > 5:
                        full_url = self.BASE_URL + href if href.startswith("/") else href
                        if "/doc/" in full_url and full_url not in {item["url"] for item in cases}:
                            court_element = div.find(class_="docsource")
                            court = court_element.get_text(" ", strip=True) if court_element else ""
                            item = {"name": name, "url": full_url}
                            if court:
                                item["court"] = court
                            cases.append(item)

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
                        if full_url not in {item["url"] for item in cases}:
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
            if hasattr(response, "raise_for_status"):
                response.raise_for_status()
            soup = BeautifulSoup(response.content, "html.parser")

            judgement_text = ""

            # Preserve the source title.  This is used by the RAG service to
            # prove that the fetched page is the judgment requested by a user.
            page_title = ""
            title_tag = soup.find("title")
            if title_tag:
                page_title = title_tag.get_text(" ", strip=True)
                page_title = re.sub(r"\s*-\s*Indian Kanoon\s*$", "", page_title, flags=re.I)
            heading = soup.find(["h1", "h2"], class_=re.compile(r"(title|heading)", re.I))
            if heading:
                page_title = heading.get_text(" ", strip=True) or page_title

            # Try selectors from most to least specific
            selectors = [
                ("div", "judgments"),
                ("div", "doc_content"),
                ("div", "judgment"),
                ("div", "judgement"),
                ("article", None),
                ("main", None),
                ("div", "body"),
            ]
            if not judgement_text or len(judgement_text) < 200:
                for tag, cls in selectors:
                    div = soup.find(tag, class_=cls) if cls else soup.find(tag)
                    if div:
                        judgement_text = div.get_text(separator="\n", strip=True)
                        if len(judgement_text) > 200:
                            break

            # Try id-based selectors.  The length check matters because a
            # small navigation fragment is not usable evidence.
            if not judgement_text or len(judgement_text) < 200:
                for id_name in ["judgement", "judgment", "doc"]:
                    div = soup.find("div", id=id_name)
                    if div:
                        judgement_text = div.get_text(separator="\n", strip=True)
                        if len(judgement_text) > 200:
                            break

            # Older Indian Kanoon judgments can be stored in one or more
            # preformatted blocks.  Use their combined text only as a
            # fallback, after the structured judgment container above.
            if not judgement_text or len(judgement_text) < 100:
                pre_blocks = soup.find_all("pre")
                if pre_blocks:
                    judgement_text = "\n".join(
                        block.get_text("\n", strip=True)
                        for block in pre_blocks
                    )

            # Fallback: collect all <p> text
            if not judgement_text or len(judgement_text) < 100:
                paragraphs = soup.find_all("p")
                judgement_text = "\n".join(
                    p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)
                )

            logger.info(f"Indian Kanoon fetched {case_url}: {len(judgement_text)} chars")

            return {
                "url": case_url,
                "case_name": page_title,
                "judgement": judgement_text or "Unable to extract judgment text",
                "source": "Indian Kanoon",
            }

        except Exception as e:
            logger.error(f"Indian Kanoon case fetch error: {e}")
            return {}


scraper = IndianKanoonScraper()
