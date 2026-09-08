import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from app.graph.chat_graph import chat_graph


def test_message(message):
    result = chat_graph.invoke({
        "message": message,
        "intent": "",
        "response": ""
    })

    print("\n==============================")
    print("USER:", message)
    print("INTENT:", result["intent"])
    print("RESPONSE:", result["response"])


test_message("Hi")
test_message("Good morning")
test_message("How can I extend my visa?")
test_message("How much does food cost?")
test_message("Bye")
