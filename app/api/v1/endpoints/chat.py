from uuid import UUID, uuid4
from fastapi import APIRouter, Depends, HTTPException, Request, status
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from app.core.security import require_internal_api_key
from app.db.checkpointer import resolve_active_thread
from app.schemas.chat import ChatRequest, ChatResponse

router = APIRouter(
    prefix="/chat",
    tags=["Customer Support Chat"],
    dependencies=[Depends(require_internal_api_key)],
)


def _extract_reply_text(content: str | list) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = [
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        ]
        return "".join(parts).strip()
    return str(content).strip()

def _resolve_valid_thread_id(raw_thread_id: str | None) -> str:
    candidate = (raw_thread_id or "").strip()
    if not candidate:
        return str(uuid4())
    try:
        return str(UUID(candidate))
    except ValueError:
        return str(uuid4())

@router.post("", response_model=ChatResponse, status_code=status.HTTP_200_OK)
async def send_chat_message(payload: ChatRequest, request: Request) -> ChatResponse:
    pool = request.app.state.db_pool
    support_agent = request.app.state.support_agent

    raw_thread_id = _resolve_valid_thread_id(payload.thread_id)
    user_id = (payload.user_id or "").strip() or None

    thread_id, expired = await resolve_active_thread(pool, raw_thread_id, user_id)
    if expired:
        thread_id = str(uuid4())
        await resolve_active_thread(pool, thread_id, user_id)

    config: RunnableConfig = {
        "configurable": {
            "thread_id": thread_id,
            "user_id": user_id,
        }
    }

    try:
        result = await support_agent.ainvoke(
            {"messages": [HumanMessage(content=payload.message)]},
            config=config,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Error processing the chat message.",
        ) from exc

    messages = result.get("messages", [])
    last_ai_message = next(
        (msg for msg in reversed(messages) if isinstance(msg, AIMessage)),
        None,
    )

    if not last_ai_message:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Error: The agent did not return a valid response.",
        )

    return ChatResponse(
        thread_id=thread_id,
        reply=_extract_reply_text(last_ai_message.content),
    )