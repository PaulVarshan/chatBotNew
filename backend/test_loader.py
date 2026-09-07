from app.ai.loader import KnowledgeBaseLoader


loader = KnowledgeBaseLoader()

documents = loader.load_documents()

print(f"Loaded {len(documents)} documents")

for document in documents:
    print("\n--------------------")
    print("Source:", document["source"])
    print("Characters:", len(document["content"]))
    print("--------------------")
