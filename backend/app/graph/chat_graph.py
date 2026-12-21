from langgraph.graph import StateGraph, START, END

from app.graph.state import ChatState
from app.graph.nodes import (
    greeting_node,
    capabilities_node,
    goodbye_node,
    thanks_node,
    knowledge_node
)
from app.services.intent_service import IntentService


intent_service = IntentService()


def classify_intent(state):
    intent = intent_service.classify(
        state["message"]
    )

    return {
        "intent": intent
    }


def route_intent(state):
    return state["intent"]


builder = StateGraph(ChatState)

# Add nodes
builder.add_node("classify_intent", classify_intent)
builder.add_node("greeting", greeting_node)
builder.add_node("capabilities", capabilities_node)
builder.add_node("goodbye", goodbye_node)
builder.add_node("thanks", thanks_node)
builder.add_node("knowledge", knowledge_node)

# Start → classifier
builder.add_edge(
    START,
    "classify_intent"
)

# Classifier → appropriate node
builder.add_conditional_edges(
    "classify_intent",
    route_intent,
    {
        "greeting": "greeting",
        "capabilities": "capabilities",
        "goodbye": "goodbye",
        "thanks": "thanks",
        "knowledge": "knowledge"
    }
)

# Finish
builder.add_edge("greeting", END)
builder.add_edge("capabilities", END)
builder.add_edge("goodbye", END)
builder.add_edge("thanks", END)
builder.add_edge("knowledge", END)


chat_graph = builder.compile()
