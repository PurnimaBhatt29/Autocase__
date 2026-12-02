"""Regression tests for exact, source-grounded case retrieval.

Run from backend with:
    python -m evaluation.test_verified_case_retrieval_unit
"""

import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.rag_service import RAGService


def test_title_match_accepts_normal_title_variants_but_rejects_related_cases():
    assert RAGService._title_match_score(
        "Naz Foundation v. Govt of NCT of Delhi",
        "Naz Foundation vs Government Of Nct Of Delhi And Others on 2 July, 2009",
    )
    assert not RAGService._title_match_score(
        "Bachan Singh v. State of Punjab",
        "S.R. Bommai vs Union Of India on 11 March, 1994",
    )


def test_title_match_requires_requested_year_when_one_is_supplied():
    assert not RAGService._title_match_score(
        "Maneka Gandhi v. Union of India 1978",
        "Maneka Gandhi vs Union Of India on 30 January, 1977",
    )
    assert RAGService._title_match_score(
        "Maneka Gandhi v. Union of India 1978",
        "Maneka Gandhi vs Union Of India on 25 January, 1978",
    )


def test_legal_acronym_and_source_abbreviation_normalise_to_the_same_title():
    canonical = RAGService._expand_legal_abbreviations("NALSA v. Union of India")
    assert canonical == "national legal services authority v. Union of India"
    assert RAGService._title_match_score(
        canonical,
        "National Legal Ser.Auth. vs Union Of India & Ors on 15 April, 2014",
    )


def test_party_abbreviation_expands_for_source_discovery():
    variants = RAGService._identity_queries(
        "Internet and Mobile Association of India vs RBI"
    )
    assert any("reserve bank of india" in variant.lower() for variant in variants)


def test_sole_substantive_judgment_is_preferred_over_daily_orders():
    service = RAGService()
    final_title = "Internet And Mobile Association Of India vs Reserve Bank Of India on 4 March, 2020"
    daily_title = "Internet And Mobile Association Of India vs Reserve Bank Of India on 22 January, 2020"
    candidates = [
        {
            "name": final_title,
            "url": "https://indiankanoon.org/doc/12397485/",
            "court": "Supreme Court of India",
        },
        {
            "name": daily_title,
            "url": "https://indiankanoon.org/doc/188078692/",
            "court": "Supreme Court - Daily Orders",
        },
    ]

    def details(url):
        title = next(item["name"] for item in candidates if item["url"] == url)
        return {
            "case_name": title,
            "judgement": "Verified judgment text. " * 40,
            "source": "Indian Kanoon",
        }

    with patch("services.rag_service.ik_scraper.search_cases", return_value=candidates), patch(
        "services.rag_service.ik_scraper.get_case_details", side_effect=details
    ):
        resolution = service._resolve_title_verified_case(
            "Internet and Mobile Association of India vs RBI"
        )

    assert resolution["status"] == "verified"
    assert resolution["case"]["case_name"] == final_title


def test_search_returns_safe_choices_for_genuinely_ambiguous_cases():
    service = RAGService()
    resolution = {
        "status": "ambiguous",
        "candidates": [{
            "case_name": "Example v State on 1 January, 2020",
            "url": "https://indiankanoon.org/doc/2020/",
            "court": "Supreme Court of India",
            "decision_date": "1 January, 2020",
        }],
    }
    with patch.object(service, "_retrieve_case_context_with_resolution", return_value=("", [], resolution)):
        result = service.legal_query("Example v State")

    assert "Select the court and decision date" in result["answer"]
    assert result["metadata"]["case_disambiguations"][0]["candidates"] == resolution["candidates"]


def test_wrong_user_year_does_not_replace_the_verified_decision_year():
    source_title = "K. M. Nanavati vs State Of Maharashtra on 24 November, 1961"
    assert not RAGService._requested_year_matches_source(
        "K.M. Nanavati v. State of Maharashtra (1959)", source_title
    )
    assert RAGService._title_match_score(
        "K.M. Nanavati v. State of Maharashtra (1959)",
        source_title,
        require_year_match=False,
    )


def test_page_title_mismatch_is_rejected_even_when_search_result_looks_correct():
    service = RAGService()
    with patch(
        "services.rag_service.ik_scraper.search_cases",
        return_value=[{
            "name": "Bachan Singh vs State Of Punjab on 9 May, 1980",
            "url": "https://indiankanoon.org/doc/expected/",
        }],
    ), patch(
        "services.rag_service.ik_scraper.get_case_details",
        return_value={
            "case_name": "S.R. Bommai vs Union Of India on 11 March, 1994",
            "judgement": "Verified-looking but wrong judgment. " * 30,
            "source": "Indian Kanoon",
        },
    ):
        assert service._find_title_verified_case("Bachan Singh v. State of Punjab") is None


def test_similar_party_names_require_explicit_judgment_selection():
    service = RAGService()
    candidates = [
        {
            "name": "Hussainara Khatoon & Ors vs Home Secretary, State Of Bihar on 12 February, 1979",
            "url": "https://indiankanoon.org/doc/1979/",
            "court": "Supreme Court of India",
        },
        {
            "name": "Hussainara Khatoon vs State Of Bihar, The Full Bench on 13 March, 2012",
            "url": "https://indiankanoon.org/doc/2012/",
            "court": "Delhi District Court",
        },
    ]

    def details(url):
        title = next(item["name"] for item in candidates if item["url"] == url)
        return {
            "case_name": title,
            "judgement": "Verified judgment text. " * 40,
            "source": "Indian Kanoon",
        }

    with patch("services.rag_service.ik_scraper.search_cases", return_value=candidates), patch(
        "services.rag_service.ik_scraper.get_case_details", side_effect=details
    ):
        resolution = service._resolve_title_verified_case(
            "Hussainara Khatoon v. State of Bihar"
        )

    assert resolution["status"] == "ambiguous"
    assert {candidate["court"] for candidate in resolution["candidates"]} == {
        "Supreme Court of India", "Delhi District Court"
    }


def test_explicit_indian_kanoon_choice_resolves_an_ambiguous_case():
    service = RAGService()
    title = "Hussainara Khatoon & Ors vs Home Secretary, State Of Bihar on 12 February, 1979"
    with patch(
        "services.rag_service.ik_scraper.get_case_details",
        return_value={
            "case_name": title,
            "judgement": "Verified judgment text. " * 40,
            "source": "Indian Kanoon",
        },
    ):
        resolution = service._resolve_title_verified_case(
            "Hussainara Khatoon v. State of Bihar",
            "https://indiankanoon.org/doc/1979/",
        )

    assert resolution["status"] == "verified"
    assert resolution["case"]["case_name"] == title


def test_verified_context_contains_only_the_confirmed_judgment():
    service = RAGService()
    verified = {
        "case_name": "Naz Foundation vs Government Of Nct Of Delhi on 2 July, 2009",
        "url": "https://indiankanoon.org/doc/100472805/",
        "judgement": ("Naz Foundation verified judgment text. " * 50),
        "source": "Indian Kanoon",
        "title_match_score": 1.0,
    }
    with patch.object(service, "_find_title_verified_case", return_value=verified), patch.object(
        service, "_expand_knowledge_base"
    ) as cache:
        context, sources = service.retrieve_verified_case_context(
            "Naz Foundation v. Government of NCT of Delhi"
        )

    assert "Naz Foundation verified judgment text" in context
    assert "S.R. Bommai" not in context
    assert len(sources) == 1
    assert sources[0]["title_verified"] is True
    cache.assert_called_once()


def test_case_query_with_trailing_topic_verifies_fetched_judgment():
    service = RAGService()
    title = "Kesavananda Bharati Sripadagalvaru ... vs State Of Kerala And Anr on 24 April, 1973"
    candidates = [{
        "name": title,
        "url": "https://indiankanoon.org/doc/257876/",
        "court": "Supreme Court of India",
    }]
    with patch("services.rag_service.ik_scraper.search_cases", return_value=candidates), patch(
        "services.rag_service.ik_scraper.get_case_details",
        return_value={
            "case_name": title,
            "judgement": "Basic structure doctrine judgment text. " * 30,
            "source": "Indian Kanoon",
        },
    ):
        resolution = service._resolve_title_verified_case(
            "Kesavananda Bharati case basic structure doctrine"
        )

    assert resolution["status"] == "verified"
    assert resolution["case"]["case_name"] == title


if __name__ == "__main__":
    test_title_match_accepts_normal_title_variants_but_rejects_related_cases()
    test_title_match_requires_requested_year_when_one_is_supplied()
    test_legal_acronym_and_source_abbreviation_normalise_to_the_same_title()
    test_party_abbreviation_expands_for_source_discovery()
    test_sole_substantive_judgment_is_preferred_over_daily_orders()
    test_search_returns_safe_choices_for_genuinely_ambiguous_cases()
    test_wrong_user_year_does_not_replace_the_verified_decision_year()
    test_page_title_mismatch_is_rejected_even_when_search_result_looks_correct()
    test_similar_party_names_require_explicit_judgment_selection()
    test_explicit_indian_kanoon_choice_resolves_an_ambiguous_case()
    test_verified_context_contains_only_the_confirmed_judgment()
    test_case_query_with_trailing_topic_verifies_fetched_judgment()
    print("Verified case retrieval tests passed")
