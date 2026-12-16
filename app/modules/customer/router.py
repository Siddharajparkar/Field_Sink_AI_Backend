"""Customer module routes: what the signed-in customer may read about their own account (task 303), and the session
resume after login (task 302). Somebody else's id answers 404, the same as an id that does not exist."""
from fastapi import APIRouter, Depends, HTTPException

from app.core.contract import contract_roles
from app.core.fixtures import cursor_param, limit_param, paginate
from app.core.security import Claims
from app.db.rls import RlsContext
from app.modules.customer.chat_service import ChatService, get_chat_service
from app.modules.customer.service import CustomerService, get_customer_service

router = APIRouter(tags=["customer"])
SERVICE = Depends(get_customer_service)

ASSETS_ROLES = contract_roles("listCustomerAssets")
ASSET_ROLES = contract_roles("getCustomerAsset")
TICKET_ROLES = contract_roles("getCustomerTicket")
CONTACTS_ROLES = contract_roles("listCustomerContacts")
RESUME_ROLES = contract_roles("resumeChat")


@router.get("/customer/assets", operation_id="listCustomerAssets")
def list_customer_assets(claims: Claims = Depends(ASSETS_ROLES), limit: int = Depends(limit_param),
                         cursor: str | None = Depends(cursor_param), service: CustomerService = SERVICE):
    return paginate(service.assets(RlsContext.from_claims(claims)), limit, cursor)


@router.get("/customer/assets/{id}", operation_id="getCustomerAsset")
def get_customer_asset(id: str, claims: Claims = Depends(ASSET_ROLES), service: CustomerService = SERVICE):
    asset = service.asset(RlsContext.from_claims(claims), id)
    if asset is None:
        raise HTTPException(404, f"Asset not found: {id}")
    return asset


@router.get("/customer/tickets/{id}", operation_id="getCustomerTicket")
def get_customer_ticket(id: str, claims: Claims = Depends(TICKET_ROLES), service: CustomerService = SERVICE):
    ticket = service.ticket(RlsContext.from_claims(claims), id)
    if ticket is None:
        raise HTTPException(404, f"Ticket not found: {id}")
    return ticket


@router.get("/customer/contacts", operation_id="listCustomerContacts")
def list_customer_contacts(claims: Claims = Depends(CONTACTS_ROLES), limit: int = Depends(limit_param),
                           cursor: str | None = Depends(cursor_param), service: CustomerService = SERVICE):
    return paginate(service.contacts(RlsContext.from_claims(claims)), limit, cursor)


@router.get("/chat/resume", operation_id="resumeChat")
def resume_chat(claims: Claims = Depends(RESUME_ROLES), chat: ChatService = Depends(get_chat_service)):
    return chat.resume(RlsContext.from_claims(claims))
