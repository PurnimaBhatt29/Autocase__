"""
Sample legal data ingestion script with predefined legal content
"""
from rag.ingestion.document_processor import document_processor
from rag.embeddings.embedding_service import embedding_service
from rag.retrieval.vector_store import vector_store

# Sample legal cases and articles
SAMPLE_LEGAL_DATA = [
    {
        "title": "Section 420 IPC - Cheating and dishonestly inducing delivery of property",
        "content": """Section 420 in The Indian Penal Code:
Cheating and dishonestly inducing delivery of property.—Whoever cheats and thereby dishonestly induces the person deceived to deliver any property to any person, or to make, alter or destroy the whole or any part of a valuable security, or anything which is signed or sealed, and which is capable of being converted into a valuable security, shall be punished with imprisonment of either description for a term which may extend to seven years, and shall also be liable to fine.

Key Elements:
1. Cheating as defined in Section 415
2. Dishonest inducement
3. Delivery of property or valuable security
4. Deception of the victim

Landmark Cases:
- State of Maharashtra v. Balakrishna Dattatraya Kumbhar (2013)
- K.N. Mehra v. State of Rajasthan (1957)
- Hridaya Ranjan Prasad Verma v. State of Bihar (2000)

Punishment: Imprisonment up to 7 years and fine.""",
        "source": "Indian Penal Code",
        "url": "https://indiankanoon.org/doc/1436241/"
    },
    {
        "title": "Article 14 - Equality before law",
        "content": """Article 14 of the Constitution of India:
Equality before law.—The State shall not deny to any person equality before the law or the equal protection of the laws within the territory of India.

This article embodies the principle of equality and equal protection. It has two aspects:
1. Equality before law (British concept of Rule of Law)
2. Equal protection of laws (American concept)

Key Principles:
- Prohibits class legislation
- Permits reasonable classification
- Applies to both citizens and non-citizens
- Binding on all authorities - legislative, executive, and judicial

Landmark Cases:
- State of West Bengal v. Anwar Ali Sarkar (1952)
- E.P. Royappa v. State of Tamil Nadu (1974)
- Maneka Gandhi v. Union of India (1978)
- Navtej Singh Johar v. Union of India (2018)

Exceptions:
- President and Governors (Article 361)
- Foreign sovereigns and ambassadors
- Enemy aliens during war""",
        "source": "Constitution of India",
        "url": "https://indiankanoon.org/doc/367586/"
    },
    {
        "title": "Article 21 - Protection of life and personal liberty",
        "content": """Article 21 of the Constitution of India:
Protection of life and personal liberty.—No person shall be deprived of his life or personal liberty except according to procedure established by law.

This is one of the most important fundamental rights. Through judicial interpretation, it has been expanded to include:

Rights Derived from Article 21:
1. Right to live with human dignity
2. Right to privacy
3. Right to shelter
4. Right to clean environment
5. Right to health
6. Right to education
7. Right to speedy trial
8. Right to legal aid
9. Right to food and water
10. Right against solitary confinement

Landmark Cases:
- Maneka Gandhi v. Union of India (1978) - Expanded interpretation
- Francis Coralie Mullin v. Administrator, Union Territory of Delhi (1981)
- Olga Tellis v. Bombay Municipal Corporation (1985)
- Vishaka v. State of Rajasthan (1997)
- K.S. Puttaswamy v. Union of India (2017) - Right to Privacy

The procedure must be:
- Right, just and fair
- Not arbitrary, fanciful or oppressive
- Conform to principles of natural justice""",
        "source": "Constitution of India",
        "url": "https://indiankanoon.org/doc/1199182/"
    },
    {
        "title": "Article 19 - Protection of certain rights regarding freedom of speech, etc.",
        "content": """Article 19(1) of the Constitution of India protects six freedoms:

(a) Freedom of speech and expression
(b) Freedom to assemble peaceably and without arms
(c) Freedom to form associations or unions
(d) Freedom to move freely throughout the territory of India
(e) Freedom to reside and settle in any part of the territory of India
(f) Freedom to practice any profession, or to carry on any occupation, trade or business

Reasonable Restrictions (Article 19(2) to 19(6)):
Can be imposed in the interests of:
- Sovereignty and integrity of India
- Security of the State
- Friendly relations with foreign States
- Public order, decency or morality
- Contempt of court
- Defamation
- Incitement to an offence

Landmark Cases:
- Romesh Thappar v. State of Madras (1950)
- Shreya Singhal v. Union of India (2015) - Section 66A IT Act struck down
- Anuradha Bhasin v. Union of India (2020) - Internet shutdown case
- Common Cause v. Union of India (2018) - Passive euthanasia

Freedom of Press:
- Not explicitly mentioned but included in freedom of speech
- Right to know is part of freedom of speech""",
        "source": "Constitution of India",
        "url": "https://indiankanoon.org/doc/1218090/"
    },
    {
        "title": "Article 32 - Remedies for enforcement of rights conferred by this Part",
        "content": """Article 32 of the Constitution of India:
Right to Constitutional Remedies - Dr. B.R. Ambedkar called it the 'heart and soul' of the Constitution.

Key Features:
1. Guarantees the right to move the Supreme Court for enforcement of Fundamental Rights
2. Supreme Court can issue writs for enforcement
3. This right itself is a Fundamental Right
4. Cannot be suspended except during Emergency (Article 359)

Types of Writs:
1. Habeas Corpus - To produce a person before court
2. Mandamus - Command to perform public duty
3. Prohibition - To prevent lower courts from exceeding jurisdiction
4. Certiorari - To quash orders of lower courts/tribunals
5. Quo Warranto - To inquire into legality of claim to public office

Landmark Cases:
- A.K. Gopalan v. State of Madras (1950)
- Minerva Mills v. Union of India (1980)
- S.P. Gupta v. Union of India (1981)
- Bandhua Mukti Morcha v. Union of India (1984)

Article 32 vs Article 226:
- Article 32: Supreme Court only, only for Fundamental Rights
- Article 226: High Courts, for Fundamental Rights and other legal rights

Public Interest Litigation (PIL):
- Relaxed locus standi under Article 32
- Any public-spirited person can approach court
- Epistolary jurisdiction - even a letter can be treated as writ petition""",
        "source": "Constitution of India",
        "url": "https://indiankanoon.org/doc/981147/"
    },
    {
        "title": "Article 226 - Power of High Courts to issue certain writs",
        "content": """Article 226 of the Constitution of India:
Power of High Courts to issue certain writs.

Key Features:
1. High Courts can issue writs for enforcement of Fundamental Rights AND other legal rights
2. Wider scope than Article 32
3. Can be issued to any person or authority within territorial jurisdiction
4. Discretionary power of High Court

Writs under Article 226:
1. Habeas Corpus
2. Mandamus
3. Prohibition
4. Certiorari
5. Quo Warranto

Differences from Article 32:
- Article 226 has wider scope (includes legal rights)
- Article 226 is discretionary, Article 32 is guaranteed right
- Article 226 applies to High Courts, Article 32 to Supreme Court
- Article 226 can be issued against private persons in some cases

Territorial Jurisdiction:
- Person or authority must be within territorial limits
- Cause of action must arise within territorial limits
- Exception: If part of cause of action arises within jurisdiction

Landmark Cases:
- Dwarkanath v. Income Tax Officer (1965)
- Rashid Ahmed v. Municipal Board (1950)
- T.C. Basappa v. T. Nagappa (1954)
- Whirlpool Corporation v. Registrar of Trade Marks (1998)

Limitations:
- Cannot be issued against private wrongs
- Not available when alternative remedy exists (generally)
- Cannot be issued in contractual matters (generally)
- Laches and delay can be grounds for rejection""",
        "source": "Constitution of India",
        "url": "https://indiankanoon.org/doc/1712542/"
    },
    {
        "title": "Jacob Mathew vs State Of Punjab - Medical Negligence",
        "content": """Jacob Mathew vs State Of Punjab and Another (2005)
Supreme Court of India - Criminal Appeal No. 144 of 2004

Facts:
This case dealt with criminal prosecution of doctors for medical negligence under Section 304-A IPC (causing death by negligence).

Key Issues:
1. When can a doctor be held criminally liable for negligence?
2. What is the standard of care expected from medical professionals?
3. Difference between civil and criminal negligence

Supreme Court Held:
1. For criminal liability, negligence must be gross or of very high degree
2. Simple lack of care or error of judgment is not enough for criminal prosecution
3. The standard is higher than civil negligence (Bolam Test)

Bolam Test:
A doctor is not guilty of negligence if he has acted in accordance with a practice accepted as proper by a responsible body of medical men skilled in that particular art.

Criminal Negligence Requirements:
- Gross negligence or recklessness
- Complete disregard for life and safety of patient
- Conscious indifference to consequences

Protection for Doctors:
- Doctors should not be prosecuted for honest errors of judgment
- Criminal law should be invoked only in cases of gross negligence
- Mere civil negligence is not enough

Relevant Sections:
- Section 304-A IPC: Causing death by negligence
- Section 80 IPC: Accident in doing lawful act
- Section 88 IPC: Act not intended to cause death, done in good faith

This judgment provides significant protection to medical professionals from criminal prosecution for bona fide medical errors.""",
        "source": "Indian Kanoon",
        "url": "https://indiankanoon.org/doc/1279344/"
    },
    {
        "title": "V. Kishan Rao vs Nikhil Super Specialty Hospital - Medical Negligence",
        "content": """V. Kishan Rao vs Nikhil Super Specialty Hospital (2010)
Supreme Court of India - Civil Appeal No. 4178 of 2010

Facts:
Patient died during surgery. Family filed case for medical negligence and deficiency in service under Consumer Protection Act.

Key Issues:
1. Standard of care in medical negligence cases
2. Burden of proof in medical negligence
3. Doctrine of res ipsa loquitur in medical cases

Supreme Court Held:
1. Medical negligence cases require expert evidence
2. Res ipsa loquitur (the thing speaks for itself) can apply in obvious cases
3. Hospitals are vicariously liable for negligence of their staff

Elements of Medical Negligence:
1. Duty of care owed by doctor to patient
2. Breach of that duty
3. Injury caused by the breach
4. Damages resulting from injury

Res Ipsa Loquitur:
Can be applied when:
- Accident is of a kind that doesn't normally occur without negligence
- Instrumentality causing injury was under exclusive control of defendant
- Injury was not due to any voluntary action of plaintiff

Standard of Care:
- Reasonable degree of skill and knowledge
- Ordinary competence in profession
- Not the highest expert skill
- Judged by standards of reasonably competent practitioner

Burden of Proof:
- Initially on plaintiff to prove negligence
- Can shift to defendant in res ipsa loquitur cases
- Expert medical evidence usually required

Consumer Protection Act:
- Medical services are covered under Consumer Protection Act
- Patients are consumers
- Deficiency in service can be claimed
- Faster and cheaper remedy than civil courts

Compensation:
Court can award:
- Actual medical expenses
- Loss of income
- Pain and suffering
- Future medical expenses
- Punitive damages in gross cases""",
        "source": "Indian Kanoon",
        "url": "https://indiankanoon.org/doc/1644544/"
    }
]

def ingest_sample_legal_data():
    """Ingest predefined sample legal data into the vector store"""
    print("Starting sample legal data ingestion...")
    
    total_chunks = 0
    
    for doc in SAMPLE_LEGAL_DATA:
        print(f"Processing: {doc['title']}")
        
        metadata = {
            'title': doc['title'],
            'source': doc['source'],
            'url': doc['url']
        }
        
        # Process document into chunks
        chunks = document_processor.process_document(
            doc['content'],
            metadata
        )
        
        # Generate embeddings and add to vector store
        for chunk in chunks:
            try:
                embedding = embedding_service.generate_embedding(chunk['text'])
                vector_store.add_documents(
                    embeddings=[embedding],
                    documents=[chunk['text']],
                    metadatas=[chunk['metadata']]
                )
                total_chunks += 1
            except Exception as e:
                print(f"Error processing chunk: {e}")
        
        print(f"✓ Ingested: {doc['title']}")
    
    print(f"\n{'='*60}")
    print(f"Total chunks ingested: {total_chunks}")
    print(f"Total documents in database: {vector_store.get_collection_count()}")
    print(f"{'='*60}")
    print("Sample legal data ingestion complete!")
    print("\nYou can now:")
    print("1. Search for 'Section 420 IPC cheating'")
    print("2. Query about 'Article 14 equality'")
    print("3. Compare 'Jacob Mathew vs V. Kishan Rao' cases")
    print("4. Ask about 'Article 21 right to privacy'")

if __name__ == "__main__":
    ingest_sample_legal_data()
