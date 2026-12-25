# ── Ask multiple questions in a row ─────────────────────────────────────────
questions = [
    "What are the key risk factors mentioned for Spotify?",
    "How does Spotify describe its competition in the streaming industry?",
    "What does the document say about monthly active users (MAU)?",
    "Summarize Spotify's business model.",
]

for q in questions:
    print(f"\nQ: {q}")
    ans = vectorless_rag(q, pageindex_tree, verbose=False)
    print(f"A: {ans[:400]}...")
    print("-" * 60)
