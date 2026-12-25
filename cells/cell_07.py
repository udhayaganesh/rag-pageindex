# ── Fetch the full tree ─────────────────────────────────────────────────────
tree_result    = pi_client.get_tree(doc_id, node_summary=True)
pageindex_tree = tree_result.get("result", [])

print(f"📊 Top-level sections: {len(pageindex_tree)}\n")
print("🌲 First node preview:")
print(json.dumps(pageindex_tree[0] if pageindex_tree else {}, indent=2)[:1000])
