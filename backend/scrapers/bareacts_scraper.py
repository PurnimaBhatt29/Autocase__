import requests
from bs4 import BeautifulSoup
from typing import List, Dict
import logging
import time
from urllib.parse import urlencode

logger = logging.getLogger(__name__)

class BareActsScraper:
    BASE_URL = "https://www.bareactslive.com"

    def search_acts(self, query: str, max_results: int = 3) -> List[Dict]:
        """Search BareActs Live for any legal query — IPC sections, acts, articles, etc."""
        results = []
        try:
            # Try Google-style site search for BareActs
            search_url = f"{self.BASE_URL}/?s={query.replace(' ', '+')}"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
            response = requests.get(search_url, headers=headers, timeout=15)
            soup = BeautifulSoup(response.content, "html.parser")

            # Look for article/post links
            links = soup.find_all("a", href=True)
            seen = set()
            for link in links:
                href = link.get("href", "")
                text = link.get_text(strip=True)
                if (
                    self.BASE_URL in href
                    and href not in seen
                    and len(text) > 10
                    and any(kw in href.lower() for kw in ["act", "ipc", "section", "article", "code", "rule", "law"])
                ):
                    seen.add(href)
                    results.append({"name": text, "url": href})
                    if len(results) >= max_results:
                        break

            if not results:
                # Fallback: parse listing page directly
                articles = soup.find_all(["h2", "h3", "article"])
                for item in articles[:max_results]:
                    a_tag = item.find("a", href=True)
                    if a_tag:
                        href = a_tag.get("href", "")
                        if href and len(a_tag.get_text(strip=True)) > 5:
                            results.append({"name": a_tag.get_text(strip=True), "url": href})

            logger.info(f"BareActs search '{query}': found {len(results)} results")
            time.sleep(0.5)
        except Exception as e:
            logger.error(f"BareActs search error: {e}")

        return results

    def get_page_content(self, url: str) -> Dict:
        """Fetch and extract textual legal content from a BareActs page."""
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
            response = requests.get(url, headers=headers, timeout=15)
            soup = BeautifulSoup(response.content, "html.parser")

            content = ""

            # Try common content containers
            for selector in ["div.entry-content", "div.post-content", "article", "div.content", "main"]:
                tag, _, cls = selector.partition(".")
                div = soup.find(tag, class_=cls) if cls else soup.find(tag)
                if div:
                    content = div.get_text(separator="\n", strip=True)
                    if len(content) > 200:
                        break

            # Ultimate fallback — all paragraphs
            if not content or len(content) < 100:
                paras = soup.find_all("p")
                content = "\n".join(p.get_text(strip=True) for p in paras if p.get_text(strip=True))

            logger.info(f"BareActs fetched {url}: {len(content)} chars")
            return {"url": url, "content": content, "source": "BareActs Live"}
        except Exception as e:
            logger.error(f"BareActs fetch error for {url}: {e}")
            return {}

    # ── Backward compatibility ──────────────────────────────────────────────
    def get_constitutional_articles(self) -> List[Dict]:
        return self.search_acts("constitution of india article", max_results=10)

    def get_article_content(self, article_url: str) -> Dict:
        return self.get_page_content(article_url)


bareacts_scraper = BareActsScraper()
