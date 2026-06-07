"""
Ground-truth evaluation dataset for AutoCase.

Each entry contains:
  - query          : the question sent to the RAG pipeline
  - ground_truth   : the expected correct answer (for RAGAS context recall)
  - relevant_keywords : keywords that MUST appear in retrieved chunks
                        (used to build pseudo-relevant IDs for MRR / Recall@K)
  - category       : topic category for grouped reporting
"""

EVAL_DATASET = [
    # ── Constitutional Articles ──────────────────────────────────────────────
    {
        "id": "q01",
        "query": "What is Article 21 right to life and personal liberty?",
        "ground_truth": (
            "Article 21 of the Indian Constitution states that no person shall be deprived of "
            "their life or personal liberty except according to procedure established by law. "
            "It has been interpreted broadly by the Supreme Court to include the right to live "
            "with dignity, right to privacy, right to health, right to education, right to a "
            "clean environment, and right to speedy trial. Key cases include Maneka Gandhi v. "
            "Union of India (1978) and K.S. Puttaswamy v. Union of India (2017)."
        ),
        "relevant_keywords": ["Article 21", "right to life", "personal liberty", "Maneka Gandhi"],
        "category": "constitutional",
    },
    {
        "id": "q02",
        "query": "Explain Article 14 equality before law",
        "ground_truth": (
            "Article 14 guarantees equality before law and equal protection of laws to all "
            "persons within the territory of India. It prohibits class legislation but permits "
            "reasonable classification. The article has two aspects: equality before law "
            "(British concept) and equal protection of laws (American concept). Landmark cases "
            "include State of West Bengal v. Anwar Ali Sarkar (1952) and E.P. Royappa v. "
            "State of Tamil Nadu (1974)."
        ),
        "relevant_keywords": ["Article 14", "equality", "equal protection", "classification"],
        "category": "constitutional",
    },
    {
        "id": "q03",
        "query": "What is Article 32 right to constitutional remedies and writ jurisdiction?",
        "ground_truth": (
            "Article 32 is called the 'heart and soul' of the Constitution by Dr. B.R. Ambedkar. "
            "It gives every citizen the right to move the Supreme Court for enforcement of "
            "fundamental rights. The Supreme Court can issue writs — habeas corpus, mandamus, "
            "prohibition, certiorari, and quo warranto. Unlike Article 226, Article 32 is a "
            "guaranteed fundamental right and applies only to the Supreme Court."
        ),
        "relevant_keywords": ["Article 32", "writ", "habeas corpus", "fundamental rights", "Supreme Court"],
        "category": "constitutional",
    },
    {
        "id": "q04",
        "query": "What does Article 19 freedom of speech and expression protect?",
        "ground_truth": (
            "Article 19(1) protects six freedoms including speech and expression, peaceful assembly, "
            "forming associations, free movement, residence, and profession. Reasonable restrictions "
            "can be imposed under Articles 19(2)-(6) in the interests of sovereignty, security, "
            "public order, decency, and morality. Key cases: Shreya Singhal v. Union of India (2015) "
            "struck down Section 66A of the IT Act."
        ),
        "relevant_keywords": ["Article 19", "freedom of speech", "expression", "restrictions", "Shreya Singhal"],
        "category": "constitutional",
    },

    # ── Landmark Cases ───────────────────────────────────────────────────────
    {
        "id": "q05",
        "query": "Kesavananda Bharati case basic structure doctrine",
        "ground_truth": (
            "Kesavananda Bharati v. State of Kerala (1973) is a 13-judge bench decision that "
            "established the basic structure doctrine. The Supreme Court held that while Parliament "
            "can amend the Constitution under Article 368, it cannot alter the basic structure. "
            "Basic structure includes supremacy of the Constitution, republican and democratic "
            "form of government, secular character, separation of powers, and federal character."
        ),
        "relevant_keywords": ["Kesavananda", "basic structure", "Article 368", "Parliament", "amendment"],
        "category": "landmark_cases",
    },
    {
        "id": "q06",
        "query": "K.S. Puttaswamy v Union of India right to privacy judgment",
        "ground_truth": (
            "K.S. Puttaswamy v. Union of India (2017) is a 9-judge bench decision that unanimously "
            "declared the right to privacy as a fundamental right under Article 21 of the "
            "Constitution. The Court held that privacy is intrinsic to life and liberty and "
            "encompasses decisional autonomy, bodily integrity, and informational privacy. "
            "This judgment overruled earlier decisions in M.P. Sharma and Kharak Singh."
        ),
        "relevant_keywords": ["Puttaswamy", "privacy", "Article 21", "fundamental right", "Aadhaar"],
        "category": "landmark_cases",
    },
    {
        "id": "q07",
        "query": "Maneka Gandhi v Union of India 1978 judgment",
        "ground_truth": (
            "Maneka Gandhi v. Union of India (1978) is a landmark case that broadly interpreted "
            "Article 21. The Supreme Court held that the procedure established by law must be "
            "right, just, and fair — not arbitrary or oppressive. The case overruled A.K. Gopalan "
            "and established that Articles 14, 19, and 21 are not mutually exclusive and must be "
            "read together. It expanded the scope of personal liberty significantly."
        ),
        "relevant_keywords": ["Maneka Gandhi", "Article 21", "procedure established by law", "personal liberty"],
        "category": "landmark_cases",
    },

    # ── Criminal Law ─────────────────────────────────────────────────────────
    {
        "id": "q08",
        "query": "Section 302 IPC punishment for murder",
        "ground_truth": (
            "Section 302 of the Indian Penal Code prescribes punishment for murder. Whoever "
            "commits murder shall be punished with death, or imprisonment for life, and shall "
            "also be liable to fine. Murder is defined under Section 300 IPC. The rarest of rare "
            "doctrine (Bachan Singh v. State of Punjab, 1980) governs when the death penalty "
            "should be awarded."
        ),
        "relevant_keywords": ["Section 302", "IPC", "murder", "death penalty", "imprisonment for life"],
        "category": "criminal_law",
    },
    {
        "id": "q09",
        "query": "Section 420 IPC cheating and dishonestly inducing delivery of property",
        "ground_truth": (
            "Section 420 IPC deals with cheating and dishonestly inducing delivery of property. "
            "It requires: (1) cheating as per Section 415, (2) dishonest inducement, and "
            "(3) delivery of property or valuable security. Punishment is imprisonment up to "
            "7 years and fine. Key elements are deception, dishonest inducement, and actual "
            "delivery of property."
        ),
        "relevant_keywords": ["Section 420", "IPC", "cheating", "dishonestly", "property", "7 years"],
        "category": "criminal_law",
    },
    {
        "id": "q10",
        "query": "Section 482 CrPC inherent powers of High Court to quash FIR",
        "ground_truth": (
            "Section 482 CrPC preserves the inherent powers of the High Court to make orders "
            "necessary to give effect to any order under the Code, prevent abuse of process, "
            "or otherwise secure the ends of justice. The High Court can quash an FIR under "
            "Section 482 if the allegations do not disclose a cognizable offence, the FIR is "
            "filed with malicious intent, or continuing proceedings would be oppressive."
        ),
        "relevant_keywords": ["Section 482", "CrPC", "inherent powers", "High Court", "quash", "FIR"],
        "category": "criminal_law",
    },
]
