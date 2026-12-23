from fastapi import APIRouter

router = APIRouter()


@router.post("/conversations")
def start_conversation(body: dict):
    return {"conversation_id": "test", "messages": [{"text": "Hi"}]}
