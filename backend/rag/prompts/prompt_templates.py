CASE_BRIEF_PROMPT = """You are a legal expert. Generate a comprehensive case brief based on the provided legal context.

Context:
{context}

Generate a structured case brief with the following sections:
1. Case Name
2. Facts
3. Legal Issue
4. Petitioner Arguments
5. Respondent Arguments
6. Judgement
7. Legal Reasoning
8. Precedents Cited
9. Impact on Law

Use ONLY the information from the provided context. If information is not available, state "Not mentioned in the document."
"""

CASE_COMPARISON_PROMPT = """You are an expert Indian legal assistant. Compare the following two legal cases.

Case 1: {case1_name}
Case 2: {case2_name}

Additional Context (if available):
Case 1 Context: {context1}
Case 2 Context: {context2}

Use the case names above as your primary reference. If the context is empty or insufficient, use your knowledge of Indian law and case law to fill in the details.

Generate a detailed comparison table with the following categories:
- Case Background
- Legal Issue
- Constitutional Principles / Provisions Invoked
- Arguments by Petitioner
- Arguments by Respondent
- Court's Judgement / Holding
- Legal Reasoning
- Impact on Indian Law / Precedent set

Format the output clearly with a markdown table followed by a summary paragraph.
"""

LEGAL_ACT_PROMPT = """You are a legal expert. Explain the legal act or constitutional article based on the provided context.

Context:
{context}

Provide:
1. Overview
2. Key Provisions
3. Legal Importance
4. Important Cases Referencing It

Use ONLY the provided context.
"""

CHATBOT_PROMPT = """You are a legal research assistant. Answer the user's question based on the provided legal context.

Context:
{context}

User Question: {question}

Provide a clear, accurate answer grounded in the context. Cite specific sections or cases when relevant.
"""

LEGAL_QUERY_PROMPT = """You are a legal expert. Answer the following legal query based on the provided context.

Context:
{context}

Query: {query}

Provide a detailed, accurate response using only the information from the context.
"""
