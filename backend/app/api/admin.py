import hmac

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from app.config import settings
from app.services.kb_admin_service import (
    DocumentNotFoundError,
    InvalidFilenameError,
    KBAdminService,
)

router = APIRouter()
admin_service = KBAdminService()


def require_admin(x_admin_password: str | None = Header(default=None)):
    expected = settings.ADMIN_PASSWORD
    if not expected:
        raise HTTPException(
            status_code=503,
            detail="Admin panel is disabled. Set ADMIN_PASSWORD in environment variables.",
        )
    if not x_admin_password or not hmac.compare_digest(x_admin_password, expected):
        raise HTTPException(status_code=401, detail="Invalid admin password.")


class DocumentSaveRequest(BaseModel):
    content: str = Field(min_length=1, max_length=250_000)


class FAQRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)
    answer: str = Field(min_length=2, max_length=10_000)
    category: str = Field(default="General", max_length=80)


@router.post("/verify", dependencies=[Depends(require_admin)])
def verify_admin():
    status = admin_service.get_status()
    return {"ok": True, **status}


@router.get("/status", dependencies=[Depends(require_admin)])
def get_status():
    return admin_service.get_status()


@router.get("/documents", dependencies=[Depends(require_admin)])
def list_documents():
    return {"documents": admin_service.list_documents()}


@router.get("/documents/{filename}", dependencies=[Depends(require_admin)])
def get_document(filename: str):
    try:
        return admin_service.get_document(filename)
    except InvalidFilenameError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except DocumentNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/documents/{filename}", dependencies=[Depends(require_admin)])
def save_document(filename: str, body: DocumentSaveRequest):
    try:
        return admin_service.save_document(filename, body.content)
    except InvalidFilenameError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/documents/{filename}", dependencies=[Depends(require_admin)])
def delete_document(filename: str):
    try:
        return admin_service.delete_document(filename)
    except InvalidFilenameError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except DocumentNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/faqs", dependencies=[Depends(require_admin)])
def list_faqs():
    return {"faqs": admin_service.list_faqs()}


@router.post("/faqs", dependencies=[Depends(require_admin)])
def add_faq(body: FAQRequest):
    return admin_service.add_faq(body.question, body.answer, body.category)


@router.put("/faqs/{faq_id}", dependencies=[Depends(require_admin)])
def update_faq(faq_id: str, body: FAQRequest):
    try:
        return admin_service.update_faq(faq_id, body.question, body.answer, body.category)
    except DocumentNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/faqs/{faq_id}", dependencies=[Depends(require_admin)])
def delete_faq(faq_id: str):
    try:
        return admin_service.delete_faq(faq_id)
    except DocumentNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/reindex", dependencies=[Depends(require_admin)])
def reindex_kb():
    return admin_service.reindex()
