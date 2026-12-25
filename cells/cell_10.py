# ── The core Tree Search function ───────────────────────────────────────────
def llm_tree_search(query: str, tree: list, model: str = "gpt-4o") -> dict:
    """
    Sends query + compressed tree to the LLM.
    LLM reasons about which node_ids contain the answer.
    """
    def compress(nodes):
        out = []
        for n in nodes:
            entry = {
                "node_id": n["node_id"],
                "title":   n["title"],
                "page":    n.get("page_index", "?"),
                "summary": n.get("text", "")[:150],
            }
            if n.get("nodes"):
                entry["children"] = compress(n["nodes"])
            out.append(entry)
        return out

    compressed = compress(tree)

    prompt = f"""You are given a query and a document's tree structure (like a Table of Contents).
Identify which node IDs most likely contain the answer.
Think step-by-step.

Query: {query}

Document Tree:
{json.dumps(compressed, indent=2)}

Reply ONLY in this JSON format:
{{
  "thinking": "<your reasoning>",
  "node_list": ["node_id1", "node_id2"]
}}"""

    response = openai_client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
    )
    return json.loads(response.choices[0].message.content)
