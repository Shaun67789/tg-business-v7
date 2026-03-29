from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from admin.routes.auth import is_authenticated
from bot import database as db

router = APIRouter()
templates = Jinja2Templates(directory="admin/templates")

@router.get("/", response_class=HTMLResponse)
async def claims_page(request: Request, page: int = 1):
    if not is_authenticated(request):
        return RedirectResponse(url="/admin/login", status_code=303)
        
    limit = 50
    offset = (page - 1) * limit
    claims = await db.get_all_referral_claims(limit=limit, offset=offset)
    
    return templates.TemplateResponse("claims.html", {
        "request": request, 
        "claims": claims, 
        "page": page,
        "route": "claims"
    })

@router.post("/update")
async def update_claim_status(
    request: Request,
    claim_id: str = Form(...),
    status: str = Form(...) # pending, confirmed, rejected
):
    if not is_authenticated(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    
    await db.update_referral_claim_status(claim_id, status)
    return RedirectResponse(url="/admin/claims", status_code=303)
