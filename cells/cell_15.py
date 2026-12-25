# ── Single-query demo ───────────────────────────────────────────────────────
_ = vectorless_rag(
    query="What are Spotify's main revenue streams and how are they described in the document?",
    tree=pageindex_tree,
)
