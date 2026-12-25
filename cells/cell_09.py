# ── How many retrievable sections do we have? ───────────────────────────────
def count_nodes(nodes):
    total = len(nodes)
    for n in nodes:
        if n.get("nodes"):
            total += count_nodes(n["nodes"])
    return total

print(f"🔢 Total nodes: {count_nodes(pageindex_tree)}")
print("   Each node = one retrievable 'chunk' — but semantically meaningful.")
