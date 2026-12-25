# ── Test Tree Search on a Spotify question ─────────────────────────────────
query = "What are the main revenue sources for Spotify?"

print(f"🔍 Query: {query}\n")
result = llm_tree_search(query, pageindex_tree)

print("🧠 LLM Reasoning:")
print(result.get("thinking", "N/A"))
print()
print("🎯 Selected Node IDs:", result.get("node_list", []))
