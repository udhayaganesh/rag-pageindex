# ── Wait for tree to finish building ────────────────────────────────────────
# PageIndex builds the tree asynchronously — polling every 5s is fine.
print("⏳ Building tree index for spotify.pdf ...")

while True:
    status_result = pi_client.get_document(doc_id)
    status = status_result.get("status")
    print(f"   Status: {status}")

    if status == "completed":
        print("\n✅ Tree index ready!")
        break
    elif status == "failed":
        print("\n❌ Processing failed.")
        break

    time.sleep(5)
