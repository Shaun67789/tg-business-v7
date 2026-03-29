from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from admin.routes.auth import is_authenticated
from bot import database as db

router = APIRouter()
templates = Jinja2Templates(directory="admin/templates")

@router.get("/", response_class=HTMLResponse)
async def redeem_page(request: Request):
    if not is_authenticated(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    codes = await db.get_all_redeem_codes()
    return templates.TemplateResponse("redeem.html", {"request": request, "codes": codes, "route": "redeem"})

@router.post("/create")
async def handle_create_code(
    request: Request,
    code: str = Form(...),
    amount: float = Form(...),
    max_uses: int = Form(1)
):
    if not is_authenticated(request):
         return RedirectResponse(url="/admin/login", status_code=303)
    
    await db.create_redeem_code(code, amount, max_uses)
    return RedirectResponse(url="/admin/redeem", status_code=303)

@router.post("/delete")
async def handle_delete_code(request: Request, code: str = Form(...)):
    if not is_authenticated(request):
        return RedirectResponse(url="/admin/login", status_code=303)
        
    await db.delete_redeem_code(code)
    return RedirectResponse(url="/admin/redeem", status_code=303)
