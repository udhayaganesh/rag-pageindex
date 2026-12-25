# ── Upload spotify.pdf ──────────────────────────────────────────────────────
PDF_PATH = "./spotify.pdf"

print(f"📤 Uploading: {PDF_PATH}")
result = pi_client.submit_document(PDF_PATH)
doc_id = result["doc_id"]

print("✅ Uploaded!")
print(f"📋 Document ID: {doc_id}")
print("   (Save this — the index is cached and reusable)")
