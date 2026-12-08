from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.models import ChatHistory, User
from app.schemas.schemas import ChatMessageOut, ChatRequest
from app.services.chatbot.assistant import answer_feedback_question
from app.services.llm_client import LLMClient, LLMNotConfiguredError, LLMRequestError

router = APIRouter(prefix="/chat", tags=["AI Assistant"])


@router.post("", response_model=ChatMessageOut)
def send_chat_message(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    llm = LLMClient()
    try:
        result = answer_feedback_question(
            db=db,
            user_id=current_user.user_id,
            query=payload.message.strip(),
            scope=payload.scope,
            analysis_ids=payload.analysis_ids,
            language=payload.language,
            llm=llm,
        )
    except LLMNotConfiguredError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "LLM_NOT_CONFIGURED", "message": str(exc)},
        )
    except LLMRequestError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))

    record = ChatHistory(
        user_id=current_user.user_id,
        report_context={"scope": payload.scope, "analysis_ids": payload.analysis_ids, "language": payload.language},
        message=payload.message.strip(),
        response=result["response"],
        sources=result["sources"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.get("/history", response_model=List[ChatMessageOut])
def get_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(ChatHistory)
        .filter(ChatHistory.user_id == current_user.user_id)
        .order_by(ChatHistory.created_at.asc())
        .limit(100)
        .all()
    )


@router.delete("/history", status_code=status.HTTP_204_NO_CONTENT)
def clear_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(ChatHistory).filter(ChatHistory.user_id == current_user.user_id).delete()
    db.commit()
    return None
