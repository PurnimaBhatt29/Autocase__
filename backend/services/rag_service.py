from rag.embeddings.embedding_service import embedding_service
from rag.retrieval.vector_store import vector_store
from services.llm_service import llm_service
from services.config import config
from services.answer_mode import answer_mode_guidance, normalise_answer_mode
from rag.prompts.prompt_templates import *
from scrapers.indian_kanoon_scraper import scraper as ik_scraper
from scrapers.bareacts_scraper import bareacts_scraper
from rag.ingestion.document_processor import document_processor
from typing import List, Dict, Iterable, Optional, Tuple
from urllib.parse import urlparse
from datetime import datetime
import hashlib
import logging
import re

logger = logging.getLogger(__name__)


class RAGService:

    _CASE_STOP_WORDS = {
        "a", "an", "and", "the", "of", "in", "on", "for", "to", "with",
        "v", "vs", "versus", "case", "others", "another", "or", "ors", "re",
    }
    _GENERIC_SINGLE_CASE_TERMS = {
        "state", "union", "government", "india", "court", "authority",
        "commission", "department", "board", "council",
    }
    # These are legal-institution abbreviations, not case-answer data.  They
    # expand a user's shorthand only for source discovery; the fetched source
    # title and text remain the sole evidence used in an answer.
    _LEGAL_TITLE_ABBREVIATIONS = {
        "nalsa": "national legal services authority",
        "nhrc": "national human rights commission",
        "uidai": "unique identification authority of india",
        "sebi": "securities and exchange board of india",
        "rbi": "reserve bank of india",
        "cbi": "central bureau of investigation",
        "ed": "enforcement directorate",
        "eci": "election commission of india",
        "ugc": "university grants commission",
    }
    _SOURCE_TITLE_SHORT_FORMS = {
        "services": "ser",
        "authority": "auth",
        "government": "govt",
        "department": "dept",
        "commission": "comm",
        "limited": "ltd",
    }
    _CASE_QUERY_END_MARKERS = re.compile(
        r"\b(?:case|judgment|judgement|facts|background|issues?|arguments?|"
        r"holding|held|ruling|decision|summary|impact|precedent|doctrine)\b",
        re.IGNORECASE,
    )
    _MIN_JUDGMENT_CHARS = 500
    _MAX_DISAMBIGUATION_OPTIONS = 5
    _MAX_TIMELINE_EVENTS = 8
    _TIMELINE_DATE_PATTERN = re.compile(
        r"\b(?:\d{1,2}(?:st|nd|rd|th)?\s+"
        r"(?:January|February|March|April|May|June|July|August|September|"
        r"October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|"
        r"Oct|Nov|Dec)\s*,?\s+(?:18|19|20)\d{2}|"
        r"\d{1,2}[./-]\d{1,2}[./-](?:18|19|20)\d{2}|"
        r"(?:18|19|20)\d{2}[./-]\d{1,2}[./-]\d{1,2})\b",
        re.IGNORECASE,
    )
    _PROCEDURAL_HISTORY_MARKERS = (
        "impugned", "present appeal", "this appeal", "appeal is against",
        "appeal against", "order under challenge", "challenged before",
        "writ petition was", "petition was", "revision petition",
        "review petition", "application was", "suit was", "proceeding was",
    )
    _NO_VERIFIED_SOURCE = (
        "A verified judgment source could not be retrieved for this request. "
        "AutoCase will not generate case facts, arguments, provisions, or holdings "
        "without a title-verified source. Please try the complete case title, citation, "
        "court, or year."
    )

    def __init__(self):
        self.enable_dynamic_rag = config.ENABLE_DYNAMIC_RAG
        self.min_confidence_threshold = config.MIN_CONFIDENCE_THRESHOLD  # cosine distance: lower = more similar
        self.min_results_threshold = config.MIN_RESULTS_THRESHOLD
        self.max_external_fetch = config.MAX_EXTERNAL_FETCH

    # ─────────────────────────────────────────────────────────────────────────
    # Exact judgment verification
    # ─────────────────────────────────────────────────────────────────────────

    @classmethod
    def _case_tokens(cls, value: str) -> List[str]:
        """Normalise a title without treating semantic similarity as identity."""
        if not value:
            return []
        value = value.lower()
        value = re.sub(r"\bversus\b|\bvs\.?\b", " v ", value)
        value = value.replace("govt", "government")
        value = re.sub(r"\bser\.?\b", " services ", value)
        value = re.sub(r"\bauth\.?\b", " authority ", value)
        value = re.sub(r"\bdept\.?\b", " department ", value)
        value = re.sub(r"\bcomm\.?\b", " commission ", value)
        value = re.sub(r"\bltd\.?\b", " limited ", value)
        value = re.sub(r"\bn\.?c\.?t\.?\b", " nct ", value)
        # Indian Kanoon commonly appends a date to a result title.
        value = re.sub(
            r"\s+on\s+\d{1,2}\s+[a-z]+\s*,?\s+\d{4}\s*$", "", value
        )
        return [
            token for token in re.findall(r"[a-z0-9]+", value)
            if token not in cls._CASE_STOP_WORDS and not token.isdigit() and len(token) > 1
        ]

    @classmethod
    def _expand_legal_abbreviations(cls, value: str) -> str:
        """Expand legal-body acronyms before searching, never before answering."""
        expanded = value or ""
        for abbreviation, full_name in cls._LEGAL_TITLE_ABBREVIATIONS.items():
            expanded = re.sub(
                rf"\b{re.escape(abbreviation)}\b", full_name, expanded, flags=re.I
            )
        return expanded

    @classmethod
    def _source_style_title_variant(cls, value: str) -> str:
        """Build a conservative query for source titles that abbreviate words."""
        variant = value
        for full_word, short_word in cls._SOURCE_TITLE_SHORT_FORMS.items():
            variant = re.sub(rf"\b{full_word}\b", short_word, variant, flags=re.I)
        return variant

    @staticmethod
    def _requested_year_matches_source(requested_name: str, source_title: str) -> bool:
        requested_years = set(re.findall(r"\b(?:18|19|20)\d{2}\b", requested_name or ""))
        source_years = set(re.findall(r"\b(?:18|19|20)\d{2}\b", source_title or ""))
        return not requested_years or bool(requested_years & source_years)

    @classmethod
    def _identity_queries(cls, requested_name: str) -> List[str]:
        """Create conservative search variants, with no case-specific hardcoding."""
        requested_name = " ".join(cls._expand_legal_abbreviations(requested_name).split())
        if not requested_name:
            return []
        variants = [requested_name]
        marker = cls._CASE_QUERY_END_MARKERS.search(requested_name)
        if marker and marker.start() >= 4:
            variants.append(requested_name[:marker.start()].strip(" ,:-"))
        without_year = re.sub(r"\b(?:18|19|20)\d{2}\b", "", requested_name).strip()
        if without_year and without_year != requested_name:
            variants.append(without_year)
        # Indian Kanoon's full-text ranking can place a cited judgment ahead
        # of the requested judgment when the literal "v." is present.  A
        # title-token search gives the same source a clean party-name query
        # without relying on any hard-coded case alias.
        title_terms = cls._case_tokens(requested_name)
        if len(title_terms) >= 2:
            variants.append(" ".join(title_terms))
        source_style_variant = cls._source_style_title_variant(requested_name)
        if source_style_variant.lower() != requested_name.lower():
            variants.append(source_style_variant)
        unique = []
        for item in variants:
            if item and item.lower() not in {known.lower() for known in unique}:
                unique.append(item)
        return unique

    @classmethod
    def _title_match_score(
        cls, requested_name: str, source_title: str, require_year_match: bool = True
    ) -> float:
        """Return zero unless source title sufficiently identifies the request."""
        if require_year_match and not cls._requested_year_matches_source(
            requested_name, source_title
        ):
            return 0.0
        requested = set(cls._case_tokens(requested_name))
        source = set(cls._case_tokens(source_title))
        if not requested or not source:
            return 0.0
        shared = requested & source
        if len(requested) == 1:
            token = next(iter(requested))
            if token in cls._GENERIC_SINGLE_CASE_TERMS or len(token) < 5:
                return 0.0
            return 1.0 if token in source else 0.0
        coverage = len(shared) / len(requested)
        # At least two identifying terms and three quarters of the requested
        # title must match.  A longer user search may add an issue (for
        # example, "right to privacy judgment"); accepting a complete source
        # title within that search is safe, but unrelated cases are rejected.
        source_coverage = len(shared) / len(source)
        if len(shared) < 2:
            return 0.0
        if coverage >= 0.75:
            return coverage
        if source_coverage >= 0.9:
            return source_coverage
        return 0.0

    @staticmethod
    def _is_case_like_query(query: str) -> bool:
        return bool(re.search(r"\b(?:v\.?|vs\.?|versus|case|judgment|judgement)\b", query or "", re.I))

    @staticmethod
    def _case_identifier(case_name: str, url: str) -> str:
        return hashlib.sha256(
            f"{case_name.lower().strip()}|{url.strip()}".encode("utf-8")
        ).hexdigest()

    @staticmethod
    def _is_trusted_judgment_url(url: Optional[str]) -> bool:
        """Allow an explicit selection only for a canonical Indian Kanoon doc."""
        if not url:
            return False
        parsed = urlparse(url)
        return bool(
            parsed.scheme == "https"
            and parsed.netloc.lower() in {"indiankanoon.org", "www.indiankanoon.org"}
            and re.fullmatch(r"/doc/\d+/?", parsed.path)
        )

    @staticmethod
    def _decision_date(title: str) -> str:
        match = re.search(
            r"\bon\s+(\d{1,2}\s+[A-Za-z]+,?\s+(?:18|19|20)\d{2})\s*$",
            title or "",
            re.IGNORECASE,
        )
        return match.group(1) if match else ""

    @staticmethod
    def _requested_court(query: str) -> str:
        query = (query or "").lower()
        court_terms = {
            "Supreme Court": ("supreme court",),
            "High Court": ("high court",),
            "District Court": ("district court", "trial court"),
        }
        for court, terms in court_terms.items():
            if any(term in query for term in terms):
                return court
        return ""

    @staticmethod
    def _candidate_option(case: Dict) -> Dict:
        """Return safe, compact data for a user-facing disambiguation choice."""
        return {
            "case_name": case["case_name"],
            "url": case["url"],
            "court": case.get("court", ""),
            "decision_date": case.get("decision_date", ""),
        }

    @staticmethod
    def _is_procedural_daily_order(case: Dict) -> bool:
        """Identify Indian Kanoon daily-order entries without judging case merits."""
        label = " ".join((
            case.get("court", ""),
            case.get("case_name", ""),
        )).lower()
        return "daily order" in label or "daily orders" in label

    def _verified_case_from_details(
        self,
        requested_name: str,
        canonical_requested_name: str,
        candidate: Dict,
        details: Dict,
    ) -> Optional[Dict]:
        """Accept a document only when its fetched page title identifies the request."""
        title = (details.get("case_name") or "").strip()
        judgment = (details.get("judgement") or "").strip()
        queries_to_check = (
            [candidate["matched_query"]]
            if candidate.get("matched_query")
            else self._identity_queries(canonical_requested_name) or [canonical_requested_name]
        )
        page_score = max(
            self._title_match_score(query, title, require_year_match=False)
            for query in queries_to_check
        )
        if page_score < 0.75 or len(judgment) < self._MIN_JUDGMENT_CHARS:
            logger.warning(
                "[IK] Rejected candidate %r for %r (page-title score=%s, chars=%s)",
                title or candidate.get("name"), requested_name, page_score, len(judgment),
            )
            return None
        return {
            "case_name": title,
            "url": candidate["url"],
            "judgement": judgment,
            "source": details.get("source", "Indian Kanoon"),
            "court": candidate.get("court", ""),
            "decision_date": self._decision_date(title),
            "title_match_score": round(page_score, 3),
            "requested_year_matches_source": self._requested_year_matches_source(
                requested_name, title
            ),
        }

    def _resolve_title_verified_case(
        self, requested_name: str, selected_url: Optional[str] = None
    ) -> Dict:
        """Resolve exactly one judgment, or require the user to disambiguate.

        A matching party name alone is not a case identity.  When more than
        one fetched, title-verified judgment remains plausible, this method
        deliberately returns choices instead of silently selecting one.
        """
        canonical_requested_name = self._expand_legal_abbreviations(requested_name)

        if selected_url:
            if not self._is_trusted_judgment_url(selected_url):
                logger.warning("[IK] Rejected untrusted selected judgment URL: %r", selected_url)
                return {"status": "not_found", "candidates": []}
            details = ik_scraper.get_case_details(selected_url)
            selected = self._verified_case_from_details(
                requested_name,
                canonical_requested_name,
                {"name": requested_name, "url": selected_url, "court": ""},
                details,
            )
            return (
                {"status": "verified", "case": selected, "candidates": []}
                if selected else {"status": "not_found", "candidates": []}
            )

        candidate_limit = max(8, self.max_external_fetch * 3)
        candidates_by_url = {}

        for query_variant in self._identity_queries(canonical_requested_name):
            try:
                results = ik_scraper.search_cases(query_variant, max_results=candidate_limit)
            except Exception as exc:
                logger.warning("[IK] Search failed for %r: %s", query_variant, exc)
                continue
            for result in results:
                url = result.get("url")
                if not url:
                    continue
                score = self._title_match_score(
                    query_variant, result.get("name", ""), require_year_match=False
                )
                if score < 0.75:
                    continue
                previous = candidates_by_url.get(url)
                if not previous or score > previous["score"]:
                    candidates_by_url[url] = {
                        "name": result.get("name", ""),
                        "url": url,
                        "court": result.get("court", ""),
                        "score": score,
                        "matched_query": query_variant,
                    }

        verified_candidates = []
        for candidate in sorted(
            candidates_by_url.values(), key=lambda item: item["score"], reverse=True
        )[:candidate_limit]:
            details = ik_scraper.get_case_details(candidate["url"])
            verified = self._verified_case_from_details(
                requested_name, canonical_requested_name, candidate, details
            )
            if verified:
                verified_candidates.append(verified)

        requested_years = re.findall(r"\b(?:18|19|20)\d{2}\b", requested_name or "")
        if requested_years:
            verified_candidates = [
                candidate for candidate in verified_candidates
                if candidate["requested_year_matches_source"]
            ]

        requested_court = self._requested_court(requested_name)
        if requested_court:
            verified_candidates = [
                candidate for candidate in verified_candidates
                if requested_court.lower() in candidate.get("court", "").lower()
            ]

        if not verified_candidates:
            return {"status": "not_found", "candidates": []}

        # Multiple title-verified pages may involve the same person or party
        # but be separate proceedings.  Never rank one as "the" answer unless
        # the request itself supplied a date, court, citation, or chosen URL.
        unique_candidates = {candidate["url"]: candidate for candidate in verified_candidates}
        verified_candidates = sorted(
            unique_candidates.values(),
            key=lambda item: (item["title_match_score"], item["decision_date"]),
            reverse=True,
        )

        # Indian Kanoon often returns several procedural daily orders for a
        # case alongside one reported judgment.  When exactly one title-
        # verified substantive judgment remains, it is a safer identity match
        # than a daily-order listing; if two substantive judgments remain, the
        # user must still select one.
        substantive_candidates = [
            candidate for candidate in verified_candidates
            if not self._is_procedural_daily_order(candidate)
        ]
        if len(substantive_candidates) == 1 and len(substantive_candidates) < len(verified_candidates):
            verified = substantive_candidates[0]
            logger.info(
                "[IK] Selected sole substantive judgment %r over %s daily-order entries",
                verified["case_name"], len(verified_candidates) - 1,
            )
            return {"status": "verified", "case": verified, "candidates": []}

        if len(verified_candidates) > 1:
            return {
                "status": "ambiguous",
                "candidates": [
                    self._candidate_option(candidate)
                    for candidate in verified_candidates[:self._MAX_DISAMBIGUATION_OPTIONS]
                ],
            }

        verified = verified_candidates[0]
        logger.info("[IK] Verified requested case %r as %r", requested_name, verified["case_name"])
        return {"status": "verified", "case": verified, "candidates": []}

    def _find_title_verified_case(self, requested_name: str) -> Optional[Dict]:
        """Backward-compatible exact resolver used by Case Brief and Chat."""
        resolution = self._resolve_title_verified_case(requested_name)
        return resolution.get("case") if resolution.get("status") == "verified" else None

    @staticmethod
    def _select_case_chunks(chunks: List[Dict], maximum: int = 7) -> List[Dict]:
        """Give the model diverse excerpts from one judgment, not another case."""
        if len(chunks) <= maximum:
            return chunks
        selected = {0, min(1, len(chunks) - 1), len(chunks) - 1}
        themes = (
            ("facts", "background", "petition", "appeal"),
            ("issue", "question", "whether", "challenge"),
            ("argument", "counsel", "submitted", "contended"),
            ("held", "we hold", "judgment", "judgement", "order"),
            ("reasoning", "therefore", "article", "section"),
            ("conclusion", "accordingly", "disposed", "result"),
        )
        texts = [chunk["text"].lower() for chunk in chunks]
        for theme in themes:
            selected.add(max(
                range(len(texts)),
                key=lambda index: sum(texts[index].count(term) for term in theme),
            ))
        return [chunks[index] for index in sorted(selected)[:maximum]]

    def _context_from_verified_case(
        self, requested_name: str, verified: Dict, max_chunks: int
    ) -> Tuple[str, List[Dict]]:
        """Build isolated RAG context from one already verified judgment."""
        source = {
            "case_name": verified["case_name"],
            "requested_case_name": requested_name,
            "source": verified["source"],
            "url": verified["url"],
            "court": verified.get("court", ""),
            "decision_date": verified.get("decision_date", ""),
            "source_type": "judgment",
            "fetched_live": True,
            "title_verified": True,
            "verification_method": "matching search-result and judgment-page titles",
            "title_match_score": verified.get("title_match_score", 1.0),
            "requested_year_matches_source": verified.get(
                "requested_year_matches_source", True
            ),
        }
        chunks = document_processor.process_document(
            verified["judgement"],
            {
                **source,
                "case_id": self._case_identifier(source["case_name"], source["url"]),
                # Chroma metadata only supports scalar values.
                "title_verified": "true",
            },
        )
        if not chunks:
            return "", []

        # Persist the whole verified document for future use, but build the
        # current answer from only this judgment's selected excerpts.
        self._expand_knowledge_base(
            [chunk["text"] for chunk in chunks],
            [chunk["metadata"] for chunk in chunks],
        )
        excerpts = self._select_case_chunks(chunks, max_chunks)
        # Keep assembled excerpts within Groq's on-demand ITPM limit (7,000 tokens)
        # while always preserving at least the first excerpt.
        max_context_chars = 14000
        bounded_excerpts = []
        total_chars = 0
        for chunk in excerpts:
            text = chunk["text"]
            if bounded_excerpts and total_chars + len(text) > max_context_chars:
                break
            bounded_excerpts.append(chunk)
            total_chars += len(text)

        header = (
            f"[Source 1: {source['case_name']}]\n"
            f"Verified judgment URL: {source['url']}"
        )
        body = "\n\n---\n\n".join(
            f"Excerpt {index}:\n{chunk['text']}"
            for index, chunk in enumerate(bounded_excerpts, start=1)
        )
        return f"{header}\n\n{body}", [source]

    def retrieve_verified_case_context(
        self, requested_name: str, max_chunks: int = 7
    ) -> Tuple[str, List[Dict]]:
        """Retrieve one unambiguous title-verified judgment for legacy callers."""
        verified = self._find_title_verified_case(requested_name)
        if not verified:
            return "", []
        return self._context_from_verified_case(requested_name, verified, max_chunks)

    def _retrieve_case_context_with_resolution(
        self,
        requested_name: str,
        max_chunks: int = 7,
        selected_url: Optional[str] = None,
    ) -> Tuple[str, List[Dict], Dict]:
        """Retrieve context and preserve a safe ambiguity result for the UI."""
        resolution = self._resolve_title_verified_case(requested_name, selected_url)
        if resolution.get("status") != "verified":
            return "", [], resolution
        context, sources = self._context_from_verified_case(
            requested_name, resolution["case"], max_chunks
        )
        return context, sources, resolution

    @classmethod
    def _verification_failure(cls, case_names: Iterable[str]) -> str:
        names = ", ".join(f"**{name}**" for name in case_names)
        return f"{cls._NO_VERIFIED_SOURCE}\n\nUnable to verify: {names}."

    @staticmethod
    def _disambiguation_failure(ambiguous_cases: Iterable[Dict]) -> str:
        names = ", ".join(
            f"**{item['requested_case_name']}**" for item in ambiguous_cases
        )
        return (
            f"More than one title-verified judgment matches {names}. AutoCase will not "
            "guess between different proceedings. Select the court and decision date of "
            "the intended judgment below to continue."
        )

    @staticmethod
    def _has_required_citations(answer: str, citations: Iterable[str]) -> bool:
        return bool(answer and answer.strip()) and all(citation in answer for citation in citations)

    def _generate_verified_answer(
        self, prompt: str, citations: Iterable[str], requested_cases: Iterable[str]
    ) -> str:
        answer = llm_service.generate_response(prompt, max_tokens=2400)
        if answer.startswith("Error:") or answer.startswith("Error generating response:"):
            return answer
        if not self._has_required_citations(answer, citations):
            logger.warning("Rejected output without required citations: %s", list(requested_cases))
            return (
                "The generated draft did not contain the required source citations, so it "
                "was not shown as verified legal information. Please retry the request."
            )
        return answer

    # ─────────────────────────────────────────────────────────────────────────
    # Source-verified procedural timeline
    # ─────────────────────────────────────────────────────────────────────────

    @classmethod
    def _timeline_date_key(cls, value: str) -> Tuple[int, str]:
        """Return a stable sort key without guessing incomplete dates."""
        clean = re.sub(r"(\d)(?:st|nd|rd|th)\b", r"\1", value or "", flags=re.I)
        clean = re.sub(r"\s+", " ", clean).strip().replace(",", "")
        for pattern in ("%d %B %Y", "%d %b %Y", "%d.%m.%Y", "%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
            try:
                return int(datetime.strptime(clean, pattern).strftime("%Y%m%d")), clean
            except ValueError:
                continue
        return 99999999, clean

    @staticmethod
    def _timeline_court(paragraph: str, fallback: str = "") -> str:
        patterns = (
            r"\bSupreme Court(?: of India)?\b",
            r"\bHigh Court(?: of [A-Z][A-Za-z.& ]+)?\b",
            r"\b(?:[A-Z][A-Za-z.& ]+ )?High Court\b",
            r"\b(?:District|Sessions|Trial|Magistrate(?:'s)?) Court\b",
            r"\b[A-Z][A-Za-z.& ]+ Tribunal\b",
        )
        for pattern in patterns:
            match = re.search(pattern, paragraph)
            if match:
                return re.sub(r"\s+", " ", match.group(0)).strip()
        return fallback or "Court not stated in source"

    @staticmethod
    def _timeline_event_type(paragraph: str) -> str:
        text = paragraph.lower()
        if "review" in text:
            return "Review proceeding"
        if "revision" in text:
            return "Revision proceeding"
        if "appeal" in text:
            return "Appeal proceeding"
        if "writ petition" in text:
            return "Writ petition proceeding"
        if "petition" in text:
            return "Petition proceeding"
        if "suit" in text:
            return "Civil suit proceeding"
        return "Prior procedural order"

    @staticmethod
    def _timeline_outcome(paragraph: str) -> str:
        text = paragraph.lower()
        outcomes = (
            ("dismissed", "Dismissed"),
            ("allowed", "Allowed"),
            ("set aside", "Set aside"),
            ("quashed", "Quashed"),
            ("remand", "Remanded"),
            ("stay", "Stay recorded"),
            ("admitted", "Admitted"),
            ("disposed", "Disposed"),
        )
        for term, label in outcomes:
            if term in text:
                return label
        return "Outcome not stated in the cited passage"

    @classmethod
    def _is_supported_procedural_history(cls, paragraph: str) -> bool:
        """Reject dates that merely belong to a precedent cited in the judgment."""
        text = paragraph.lower()
        if not cls._TIMELINE_DATE_PATTERN.search(paragraph):
            return False
        if not any(marker in text for marker in cls._PROCEDURAL_HISTORY_MARKERS):
            return False
        return any(term in text for term in ("appeal", "petition", "order", "judgment", "judgement", "suit", "revision", "review"))

    @classmethod
    def _procedural_history_events(cls, verified: Dict) -> List[Dict]:
        """Extract only dated procedural history explicitly stated in this judgment.

        These entries deliberately cite the current, verified judgment page. They
        are not represented as independently verified lower-court judgments.
        """
        paragraphs: List[str] = []
        buffer: List[str] = []
        # Indian Kanoon extraction often places a newline in the middle of a
        # printed paragraph. Join only until a sentence boundary so a date,
        # court, and outcome from the same statement remain together without
        # merging the entire judgment into one unreliable event candidate.
        for raw_line in re.split(r"\n+", verified.get("judgement", "")):
            line = re.sub(r"\s+", " ", raw_line).strip()
            if not line:
                continue
            buffer.append(line)
            combined = " ".join(buffer)
            if re.search(r"[.!?]$", line) or len(combined) >= 1200:
                if len(combined) >= 55:
                    paragraphs.append(combined)
                buffer = []
        if buffer:
            combined = " ".join(buffer)
            if len(combined) >= 55:
                paragraphs.append(combined)
        events: List[Dict] = []
        seen = set()
        for position, paragraph in enumerate(paragraphs, start=1):
            if not cls._is_supported_procedural_history(paragraph):
                continue
            date_match = cls._TIMELINE_DATE_PATTERN.search(paragraph)
            if not date_match:
                continue
            date_label = date_match.group(0)
            court = cls._timeline_court(paragraph)
            event_type = cls._timeline_event_type(paragraph)
            # Judgments commonly repeat the same impugned-order date while
            # describing the appeal's result. Keep one source-cited event
            # rather than presenting the same procedural step twice.
            signature = (date_label.casefold(), event_type)
            if signature in seen:
                continue
            seen.add(signature)
            excerpt = paragraph[:700].rstrip()
            events.append({
                "event_id": f"history-{position}",
                "date": date_label,
                "date_sort": cls._timeline_date_key(date_label)[0],
                "court": court,
                "stage": "Procedural history",
                "event_type": event_type,
                "outcome": cls._timeline_outcome(paragraph),
                "description": excerpt,
                "source_url": verified["url"],
                "source_title": verified["case_name"],
                "source_location": f"Paragraph {position}",
                "source_excerpt": excerpt,
                "reference_type": "procedural history stated in the verified judgment",
                "verified": True,
            })
            if len(events) >= cls._MAX_TIMELINE_EVENTS - 1:
                break
        return events

    @classmethod
    def _unavailable_timeline_stages(cls, verified: Dict, history_events: List[Dict]) -> List[Dict]:
        """Make an absence visible rather than filling lower stages with guesses."""
        court = (verified.get("court") or "").lower()
        has_prior_history = bool(history_events)
        if "supreme court" in court:
            message = (
                "The verified judgment contains no dated lower-court procedural history."
                if not has_prior_history else
                "No separate title-verified lower-court judgment was retrieved; listed earlier events are cited to the Supreme Court judgment."
            )
            return [{"stage": "Earlier court orders", "message": message}]
        if "high court" in court:
            message = (
                "The verified judgment contains no dated first-instance procedural history."
                if not has_prior_history else
                "No separate title-verified first-instance order was retrieved; listed earlier events are cited to the High Court judgment."
            )
            return [{"stage": "Earlier court orders", "message": message}]
        return []

    def generate_case_timeline(
        self, case_name: str, selected_url: Optional[str] = None
    ) -> Dict:
        """Return a citation-first procedural timeline for one verified judgment."""
        resolution = self._resolve_title_verified_case(case_name, selected_url)
        if resolution.get("status") == "ambiguous":
            return {
                "case_name": case_name,
                "source_title": "",
                "events": [],
                "unavailable_stages": [],
                "sources": [],
                "message": self._disambiguation_failure([{
                    "requested_case_name": case_name,
                    "candidates": resolution.get("candidates", []),
                }]),
                "metadata": {"case_disambiguations": resolution.get("candidates", [])},
            }
        if resolution.get("status") != "verified":
            return {
                "case_name": case_name,
                "source_title": "",
                "events": [],
                "unavailable_stages": [],
                "sources": [],
                "message": self._verification_failure([case_name]),
                "metadata": {},
            }

        verified = resolution["case"]
        source = {
            "case_name": verified["case_name"],
            "source": verified.get("source", "Indian Kanoon"),
            "url": verified["url"],
            "court": verified.get("court", ""),
            "decision_date": verified.get("decision_date", ""),
            "fetched_live": True,
            "title_verified": True,
        }
        history_events = self._procedural_history_events(verified)
        decision_date = verified.get("decision_date", "")
        decision_event = {
            "event_id": "verified-judgment",
            "date": decision_date or "Date not stated in source title",
            "date_sort": self._timeline_date_key(decision_date)[0],
            "court": verified.get("court") or "Court not stated in source",
            "stage": "Verified judgment",
            "event_type": "Judgment delivered",
            "outcome": "See the cited verified judgment for the final order",
            "description": (
                f"Verified judgment retrieved for {verified['case_name']}. "
                "This entry identifies the judgment currently being summarized; it does not infer an appellate outcome beyond the source text."
            ),
            "source_url": verified["url"],
            "source_title": verified["case_name"],
            "source_location": "Judgment title and source metadata",
            "source_excerpt": verified["case_name"],
            "reference_type": "title-verified judgment",
            "verified": True,
        }
        events = sorted(history_events, key=lambda event: (event["date_sort"], event["event_id"]))
        events.append(decision_event)
        for event in events:
            event.pop("date_sort", None)

        return {
            "case_name": case_name,
            "source_title": verified["case_name"],
            "events": events,
            "unavailable_stages": self._unavailable_timeline_stages(verified, history_events),
            "sources": [source],
            "message": "Every displayed event is tied to the verified judgment source shown below.",
            "metadata": {
                "source_grounded": True,
                "independently_verified_lower_court_orders": 0,
            },
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Core retrieval
    # ─────────────────────────────────────────────────────────────────────────

    def retrieve_context(self, query: str, top_k: int = 5) -> tuple:
        """
        Dynamic RAG pipeline:
        1. Search ChromaDB for cached/ingested documents.
        2. If results are insufficient, fetch live from Indian Kanoon + BareActs.
        3. Store new documents in ChromaDB for future queries.
        4. Return combined context + metadata.
        """
        logger.info(f"[RAG] Querying ChromaDB for: {query!r}")
        query_embedding = embedding_service.generate_embedding(query)
        results = vector_store.search(query_embedding, top_k)

        documents = results["documents"][0] if results["documents"] else []
        metadatas = results["metadatas"][0] if results["metadatas"] else []
        distances = results["distances"][0] if results.get("distances") else []

        logger.info(f"[RAG] ChromaDB returned {len(documents)} documents")

        # Decide whether to fetch from web
        # Trigger if: no docs, or fewer than threshold, or best match has high distance (low relevance)
        needs_web_fetch = (
            len(documents) < self.min_results_threshold
            or not distances
            or (distances and min(distances) > self.min_confidence_threshold)
        )

        if self.enable_dynamic_rag and needs_web_fetch:
            logger.info("[RAG] Triggering Dynamic RAG — fetching from web sources...")
            new_docs, new_metas = self._fetch_external_data(query)

            if new_docs:
                self._expand_knowledge_base(new_docs, new_metas)
                # Merge fresh docs with existing results (fresh first for better relevance)
                documents = new_docs + documents
                metadatas = new_metas + metadatas
                logger.info(f"[RAG] Added {len(new_docs)} web documents to context")
            else:
                logger.warning("[RAG] No web documents retrieved — using ChromaDB results only")
        else:
            logger.info("[RAG] ChromaDB results are sufficient — skipping web fetch")

        context = "\n\n---\n\n".join(documents[:top_k])
        return context, metadatas[:top_k]

    # ─────────────────────────────────────────────────────────────────────────
    # External data fetching
    # ─────────────────────────────────────────────────────────────────────────

    def _fetch_external_data(self, query: str) -> tuple:
        """Fetch from Indian Kanoon AND BareActs Live for any query."""
        all_documents: List[str] = []
        all_metadatas: List[Dict] = []

        # ── Source 1: Indian Kanoon ──────────────────────────────────────────
        try:
            logger.info("[IK] Searching Indian Kanoon...")
            cases = ik_scraper.search_cases(query, max_results=self.max_external_fetch * 3)

            verified_count = 0
            for case in cases:
                # Never add a merely related case to the generic corpus.  This
                # route is also used by evaluation and chat, so it needs the
                # same title check even though Case Brief/Compare use the
                # stronger dedicated path above.
                if not self._title_match_score(query, case.get("name", "")):
                    continue
                case_details = ik_scraper.get_case_details(case["url"])

                page_title = case_details.get("case_name", "")
                if (
                    case_details.get("judgement")
                    and len(case_details["judgement"]) > 100
                    and self._title_match_score(query, page_title)
                ):
                    metadata = {
                        "case_name": page_title,
                        "source": "Indian Kanoon",
                        "url": case["url"],
                        "fetched_live": True,
                        "title_verified": "true",
                    }
                    chunks = document_processor.process_document(
                        case_details["judgement"], metadata
                    )
                    for chunk in chunks[:3]:
                        all_documents.append(chunk["text"])
                        all_metadatas.append(chunk["metadata"])

                    verified_count += 1
                    logger.info(f"[IK] ✓ Title-verified: {page_title}")
                    if verified_count >= self.max_external_fetch:
                        break

        except Exception as e:
            logger.error(f"[IK] Error: {e}")

        # ── Source 2: BareActs Live (always, not just as fallback) ──────────
        try:
            logger.info("[BA] Searching BareActs Live...")
            act_results = bareacts_scraper.search_acts(query, max_results=self.max_external_fetch)

            for act in act_results[:self.max_external_fetch]:
                page_data = bareacts_scraper.get_page_content(act["url"])

                if page_data.get("content") and len(page_data["content"]) > 100:
                    metadata = {
                        "act_name": act["name"],
                        "source": "BareActs Live",
                        "url": act["url"],
                        "fetched_live": True,
                    }
                    chunks = document_processor.process_document(
                        page_data["content"], metadata
                    )
                    for chunk in chunks[:2]:
                        all_documents.append(chunk["text"])
                        all_metadatas.append(chunk["metadata"])

                    logger.info(f"[BA] ✓ Fetched: {act['name']}")

        except Exception as e:
            logger.error(f"[BA] Error: {e}")

        logger.info(f"[RAG] Total web documents fetched: {len(all_documents)}")
        return all_documents, all_metadatas

    def _expand_knowledge_base(self, documents: List[str], metadatas: List[Dict]):
        """Store new documents in ChromaDB (deduplication handled inside vector_store)."""
        try:
            embeddings = embedding_service.generate_embeddings_batch(documents)
            vector_store.add_documents(
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas,
            )
        except Exception as e:
            logger.error(f"[RAG] Error expanding knowledge base: {e}")

    # ─────────────────────────────────────────────────────────────────────────
    # Public API methods
    # ─────────────────────────────────────────────────────────────────────────

    @staticmethod
    def _with_answer_mode(prompt: str, answer_mode: Optional[str]) -> str:
        """Change only presentation, after the existing evidence requirements."""
        return f"{prompt.rstrip()}\n\n{answer_mode_guidance(answer_mode)}"

    @staticmethod
    def _answer_metadata(answer_mode: Optional[str]) -> Dict:
        return {"answer_mode": normalise_answer_mode(answer_mode)}

    def legal_query(
        self,
        query: str,
        selected_url: Optional[str] = None,
        answer_mode: Optional[str] = None,
    ) -> Dict:
        # Search-page case queries must use the same exact-judgment route as
        # Case Brief.  Generic semantic retrieval is not allowed to substitute
        # an Article-related but different judgment.
        if self._is_case_like_query(query):
            context, sources, resolution = self._retrieve_case_context_with_resolution(
                query, selected_url=selected_url
            )
            if resolution.get("status") == "ambiguous":
                ambiguity = {
                    "position": "case",
                    "requested_case_name": query,
                    "candidates": resolution.get("candidates", []),
                }
                return {
                    "answer": self._disambiguation_failure([ambiguity]),
                    "sources": [],
                    "metadata": {"case_disambiguations": [ambiguity]},
                }
            if not context:
                return {"answer": self._verification_failure([query]), "sources": []}
            answer = self._generate_verified_answer(
                self._with_answer_mode(
                    LEGAL_QUERY_PROMPT.format(query=query, context=context), answer_mode
                ),
                ["[Source 1]"],
                [query],
            )
            return {
                "answer": answer,
                "sources": sources,
                "metadata": self._answer_metadata(answer_mode),
            }

        context, sources = self.retrieve_context(query)

        if not context.strip():
            return {
                "answer": (
                    "No verified source was retrieved for this query. AutoCase will not "
                    "generate legal facts without supporting source text."
                ),
                "sources": [],
            }

        answer = llm_service.generate_response(
            self._with_answer_mode(
                LEGAL_QUERY_PROMPT.format(query=query, context=context), answer_mode
            )
        )
        return {
            "answer": answer,
            "sources": sources,
            "metadata": self._answer_metadata(answer_mode),
        }

    def generate_case_brief(self, case_name: str, answer_mode: Optional[str] = None) -> Dict:
        context, sources = self.retrieve_verified_case_context(case_name)
        if not context:
            return {"answer": self._verification_failure([case_name]), "sources": []}
        prompt = self._with_answer_mode(CASE_BRIEF_PROMPT.format(context=context), answer_mode)
        brief = self._generate_verified_answer(prompt, ["[Source 1]"], [case_name])
        return {
            "answer": brief,
            "sources": sources,
            "metadata": self._answer_metadata(answer_mode),
        }

    def compare_cases(
        self,
        case1: str,
        case2: str,
        case1_source_url: Optional[str] = None,
        case2_source_url: Optional[str] = None,
        answer_mode: Optional[str] = None,
    ) -> Dict:
        context1, sources1, resolution1 = self._retrieve_case_context_with_resolution(
            case1, selected_url=case1_source_url
        )
        context2, sources2, resolution2 = self._retrieve_case_context_with_resolution(
            case2, selected_url=case2_source_url
        )
        ambiguities = []
        for position, case_name, resolution in (
            ("case1", case1, resolution1),
            ("case2", case2, resolution2),
        ):
            if resolution.get("status") == "ambiguous":
                ambiguities.append({
                    "position": position,
                    "requested_case_name": case_name,
                    "candidates": resolution.get("candidates", []),
                })
        if ambiguities:
            return {
                "answer": self._disambiguation_failure(ambiguities),
                "sources": sources1 + sources2,
                "metadata": {"case_disambiguations": ambiguities},
            }
        if not context1 or not context2:
            unavailable = []
            if not context1:
                unavailable.append(case1)
            if not context2:
                unavailable.append(case2)
            return {
                "answer": self._verification_failure(unavailable),
                "sources": sources1 + sources2,
            }

        prompt = CASE_COMPARISON_PROMPT.format(
            # Render the source's canonical title rather than preserving a
            # shorthand or a year that did not match the judgment page.
            case1_name=sources1[0]["case_name"],
            case2_name=sources2[0]["case_name"],
            context1=context1,
            context2=context2,
        )
        comparison = self._generate_verified_answer(
            self._with_answer_mode(prompt, answer_mode),
            ["[Case 1 Source 1]", "[Case 2 Source 1]"],
            [case1, case2],
        )
        return {
            "answer": comparison,
            "sources": sources1 + sources2,
            "metadata": self._answer_metadata(answer_mode),
        }

    def chatbot_response(
        self, message: str, history: List[Dict] = None, answer_mode: Optional[str] = None
    ) -> Dict:
        if self._is_case_like_query(message):
            context, sources = self.retrieve_verified_case_context(message)
            if not context:
                return {"answer": self._verification_failure([message]), "sources": []}
            response = self._generate_verified_answer(
                self._with_answer_mode(
                    CHATBOT_PROMPT.format(context=context, question=message), answer_mode
                ),
                ["[Source 1]"],
                [message],
            )
            return {
                "answer": response,
                "sources": sources,
                "metadata": self._answer_metadata(answer_mode),
            }

        context, sources = self.retrieve_context(message)
        if not context.strip():
            return {
                "answer": (
                    "No verified source was retrieved for this question. AutoCase will not "
                    "generate a legal answer without supporting source text."
                ),
                "sources": [],
            }
        prompt = self._with_answer_mode(
            CHATBOT_PROMPT.format(context=context, question=message), answer_mode
        )
        response = llm_service.generate_response(prompt)
        return {
            "answer": response,
            "sources": sources,
            "metadata": self._answer_metadata(answer_mode),
        }


rag_service = RAGService()
