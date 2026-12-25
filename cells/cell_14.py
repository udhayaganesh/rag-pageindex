# ── The complete Vectorless RAG pipeline ────────────────────────────────────
def vectorless_rag(query: str, tree: list, verbose: bool = True) -> str:
    if verbose:
        print("=" * 60)
        print(f"🔍 Query: {query}")
        print("=" * 60)

    # 1️⃣  Tree Search
    search   = llm_tree_search(query, tree)
    node_ids = search.get("node_list", [])

    if verbose:
        print(f"\n🧠 Reasoning: {search.get('thinking','')[:200]}...")
        print(f"🎯 Node IDs : {node_ids}")

    # 2️⃣  Retrieve
    nodes = find_nodes_by_ids(tree, node_ids)
    if verbose:
        print(f"📄 Sections : {[n['title'] for n in nodes]}")

    # 3️⃣  Generate
    answer = generate_answer(query, nodes)
    if verbose:
        print(f"\n📝 Answer:\n{answer}")
    return answer
