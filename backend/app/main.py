from fastapi import FastAPI

from app.api.chat import router as chat_router

app = FastAPI()


@app.get("/")
def root():
    return {"message": "AIESEC EP Chatbot API is running!"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


app.include_router(chat_router, prefix="/api")