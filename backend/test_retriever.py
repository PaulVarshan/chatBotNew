import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from app.ai.retriever import Retriever


retriever = Retriever()

query = "How can I extend my visa?"

results = retriever.retrieve(query, n_results=3)

print(f"Query: {query}")
print(f"Results found: {len(results)}")

for result in results:
    print("\n====================")
    print("Source:", result["source"])
    print("Chunk:", result["chunk_id"])
    print("====================")
    print(result["content"][:500])
