import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from app.services.rag_service import RAGService



rag_service = RAGService()

question = "How can I extend my visa?"

response = rag_service.generate_response(question)

print("\n==============================")
print("QUESTION")
print("==============================")
print(question)

print("\n==============================")
print("ANSWER")
print("==============================")
print(response)
