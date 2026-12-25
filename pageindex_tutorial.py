#!/usr/bin/env python3
"""PageIndex Vectorless RAG tutorial script (configured for local Ollama)."""

from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from pageindex import PageIndexClient

PDF_PATH = Path("./spotify.pdf")
DOC_CACHE_PATH = Path("./.pageindex_doc_id.txt")
POLL_INTERVAL_SEC = 5
MAX_POLL_ATTEMPTS = 120  # ~10 minutes


def init_clients() -> tuple[PageIndexClient, OpenAI, str, str]:
    load_dotenv(override=True)
    pageindex_key = os.getenv("PAGEINDEX_API_KEY")
    if not pageindex_key:
        raise RuntimeError("Missing required environment variable in .env: PAGEINDEX_API_KEY")

    use_ollama = os.getenv("USE_OLLAMA", "true").strip().lower() in {"1", "true", "yes"}
    if use_ollama:
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1").strip()
        model = os.getenv("OLLAMA_MODEL", "gemma:2b").strip()
        openai_client = OpenAI(base_url=base_url, api_key="ollama")
        return PageIndexClient(api_key=pageindex_key), openai_client, model, model

    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key:
        raise RuntimeError("Missing required environment variable in .env: OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL", "gpt-4o").strip()
    openai_client = OpenAI(api_key=openai_key)
    return PageIndexClient(api_key=pageindex_key), openai_client, model, model


def get_or_build_doc_id(pi_client: PageIndexClient, pdf_path: Path) -> str:
    if DOC_CACHE_PATH.exists():
        cached_id = DOC_CACHE_PATH.read_text(encoding="utf-8").strip()
        if cached_id:
            print(f"Reusing cached Document ID: {cached_id}")
            return cached_id

    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path.resolve()}")

    print(f"Uploading: {pdf_path}")
    result = pi_client.submit_document(str(pdf_path))
    doc_id = result["doc_id"]
    DOC_CACHE_PATH.write_text(doc_id + "\n", encoding="utf-8")
    print(f"Uploaded. Document ID cached to {DOC_CACHE_PATH}: {doc_id}")
    return doc_id


def wait_for_tree(pi_client: PageIndexClient, doc_id: str) -> None:
    print("Waiting for tree index to finish building...")
    for attempt in range(1, MAX_POLL_ATTEMPTS + 1):
        status_result = pi_client.get_document(doc_id)
        status = status_result.get("status")
        print(f"  [{attempt}] Status: {status}")

        if status == "completed":
            print("Tree index ready.")
            return
        if status in {"failed", "error"}:
            raise RuntimeError(f"PageIndex processing failed for {doc_id}: {status_result}")

        time.sleep(POLL_INTERVAL_SEC)

    raise TimeoutError(f"Timed out waiting for PageIndex tree for {doc_id}")


def print_tree(nodes: list[dict], indent: int = 0) -> None:
    for node in nodes:
        prefix = "  " * indent + ("└─ " if indent > 0 else "")
        page = node.get("page_index", "?")
        print(f"{prefix}[{node['node_id']}] {node['title']}  (p.{page})")
        if node.get("nodes"):
            print_tree(node["nodes"], indent + 1)


def count_nodes(nodes: list[dict]) -> int:
    return sum(1 + count_nodes(n.get("nodes") or []) for n in nodes)


def _node_excerpt(node: dict, limit: int = 150) -> str:
    text = node.get("summary") or node.get("text") or ""
    return text[:limit]


def _parse_json_loose(raw: str) -> dict:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.DOTALL).strip()
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            return {}
        try:
            parsed = json.loads(match.group(0))
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}


def llm_tree_search(
    openai_client: OpenAI,
    query: str,
    tree: list[dict],
    model: str,
) -> dict:
    def compress(nodes: list[dict]) -> list[dict]:
        out = []
        for n in nodes:
            entry = {
                "node_id": n["node_id"],
                "title": n["title"],
                "page": n.get("page_index", "?"),
                "summary": _node_excerpt(n, limit=120),
            }
            if n.get("nodes"):
                entry["children"] = compress(n["nodes"])
            out.append(entry)
        return out

    prompt = (
        "You are given a query and a document's tree structure (like a Table of Contents).\n"
        "Identify which node IDs most likely contain the answer. Think step-by-step.\n\n"
        f"Query: {query}\n\n"
        f"Document Tree:\n{json.dumps(compress(tree), indent=2)}\n\n"
        'Reply ONLY in JSON: {"thinking": "<reasoning>", "node_list": ["node_id1"]}'
    )

    response = openai_client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content or "{}"
    return _parse_json_loose(content)


def find_nodes_by_ids(tree: list[dict], target_ids: list[str]) -> list[dict]:
    target_set = set(target_ids)
    found: list[dict] = []
    for node in tree:
        if node["node_id"] in target_set:
            found.append(node)
        if node.get("nodes"):
            found.extend(find_nodes_by_ids(node["nodes"], target_ids))
    return found


def generate_answer(
    openai_client: OpenAI,
    query: str,
    nodes: list[dict],
    model: str,
) -> str:
    if not nodes:
        return "No relevant sections found."

    context_parts = [
        f"[Section: '{n['title']}' | Page {n.get('page_index', '?')}]\n"
        f"{n.get('text') or n.get('summary') or 'Content not available.'}"
        for n in nodes
    ]
    context = "\n\n---\n\n".join(context_parts)

    prompt = (
        "Answer the question using ONLY the provided context.\n"
        "Cite the section title and page number after every claim. Be concise and precise.\n\n"
        f"Question: {query}\n\nContext:\n{context}\n\nAnswer:"
    )

    response = openai_client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content or ""


def vectorless_rag(
    openai_client: OpenAI,
    query: str,
    tree: list[dict],
    tree_model: str,
    answer_model: str,
    verbose: bool = True,
) -> str:
    if verbose:
        print("=" * 60)
        print(f"Query: {query}")
        print("=" * 60)

    search = llm_tree_search(openai_client, query, tree, model=tree_model)
    node_ids = search.get("node_list", [])
    nodes = find_nodes_by_ids(tree, node_ids)

    if verbose:
        print(f"Reasoning: {search.get('thinking', '')[:200]}")
        print(f"Node IDs : {node_ids}")
        print(f"Sections : {[n['title'] for n in nodes]}")

    answer = generate_answer(openai_client, query, nodes, model=answer_model)
    if verbose:
        print(f"\nAnswer:\n{answer}")
    return answer


def main() -> int:
    pi_client, openai_client, tree_model, answer_model = init_clients()
    doc_id = get_or_build_doc_id(pi_client, PDF_PATH)
    wait_for_tree(pi_client, doc_id)

    tree_result = pi_client.get_tree(doc_id, node_summary=True)
    pageindex_tree = tree_result.get("result", [])
    print(f"Top-level sections: {len(pageindex_tree)} | Total nodes: {count_nodes(pageindex_tree)}")
    print_tree(pageindex_tree)
    raw_content = response.choices[0].message.content or "{}"
    parsed = _parse_json_loose(raw_content)
    print(f"[DEBUG {model}] raw={raw_content[:300]!r} parsed={parsed}")
    return parsed

    questions = [
        "Summarize the tech stack and microservices architecture.",
        "Which services handle playback, streaming delivery, and ads?",
        "What security, compliance, and analytics features are listed?",
    ]

    for q in questions:
        ans = vectorless_rag(
            openai_client,
            q,
            pageindex_tree,
            tree_model=tree_model,
            answer_model=answer_model,
            verbose=False,
        )
        print(f"\nQ: {q}\nA: {ans[:400]}\n" + "-" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())
