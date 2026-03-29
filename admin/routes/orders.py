from fastapi import APIRouter, Request, Query
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from bot import database as db
from admin.routes.auth import is_authenticated
from typing import Optional

router = APIRouter()
templates = Jinja2Templates(directory="admin/templates")


@router.get("/", response_class=HTMLResponse)
async def orders_list(
    request: Request,
    status: Optional[str] = None,
    service: Optional[str] = None,
    search: Optional[str] = None,
    page: int = 0,
):
    if not is_authenticated(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    
    PAGE_SIZE = 20
    orders = await db.list_orders(
        limit=PAGE_SIZE, offset=page * PAGE_SIZE, 
        status=status, service=service, search=search
    )
    total = await db.count_orders(status=status, search=search)
    
    import math
    total_pages = max(1, math.ceil(total / PAGE_SIZE))
    
    return templates.TemplateResponse("orders.html", {
        "request": request,
        "orders": orders,
        "page": page,
        "total_pages": total_pages,
        "total": total,
        "status_filter": status,
        "service_filter": service,
        "search_query": search,
        "current_page": "orders",
    })


@router.post("/{order_id}/status")
async def update_order_status(request: Request, order_id: str):
    if not is_authenticated(request):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    body = await request.json()
    new_status = body.get("status")
    if new_status not in ("pending", "confirmed", "cancelled", "wrong_txn"):
        return JSONResponse({"error": "Invalid status"}, status_code=400)
    order = await db.get_order(order_id)
    if not order:
        return JSONResponse({"error": "Order not found"}, status_code=404)
    
    await db.update_order_status(order_id, new_status)
    
    # Auto-credit wallet when a topup order is confirmed
    if new_status == "confirmed" and order.get("service") == "wallet_topup":
        user_id = order.get("user_id")
        amount = float(order.get("amount_bdt", 0))
        if user_id and amount > 0:
            await db.update_wallet_balance(user_id, amount)
    
    return JSONResponse({"ok": True, "order_id": order_id, "status": new_status})


@router.delete("/{order_id}")
async def delete_order_route(request: Request, order_id: str):
    if not is_authenticated(request):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    success = await db.delete_order(order_id)
    if success:
        return JSONResponse({"ok": True, "message": "Order deleted"})
    return JSONResponse({"error": "Failed to delete order"}, status_code=500)
