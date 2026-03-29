from __future__ import annotations
import logging
from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from telegram.constants import ParseMode

from bot import database as db
from bot.keyboards import wallet_topup_kb, cancel_kb, confirm_cancel_kb, back_to_menu_kb, owner_review_kb
from bot.utils import generate_order_id, format_order_summary_user, format_order_summary_owner, notify_owner, notify_log_group
from bot.states import TOPUP_AMOUNT, TOPUP_TXN, TOPUP_CONFIRM

logger = logging.getLogger(__name__)

async def my_wallet_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    user = update.effective_user
    
    balance = await db.get_wallet_balance(user.id)
    text = (
        f"💳 <b>My Wallet</b>\n\n"
        f"💰 <b>Current Balance:</b> ৳{balance:,.2f}\n\n"
        f"You can use this balance to instantly pay for services without sending a new payment every time."
    )
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=wallet_topup_kb()
    )
    return ConversationHandler.END


async def wallet_topup_entry(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()

    payment_note = await db.get_setting("payment_note_wallet", "💰 Send precise amount via Nagad/bKash to top up your wallet.")
    
    await query.edit_message_text(
        f"➕ <b>Add Funds to Wallet</b>\n\n"
        f"{payment_note}\n\n"
        f"<b>Enter the exact amount of BDT you want to add:</b>",
        parse_mode=ParseMode.HTML,
        reply_markup=cancel_kb()
    )
    return TOPUP_AMOUNT


async def topup_amount_received(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text.strip().replace(",", "")
    try:
        amount = float(text)
        if amount < 10:
            raise ValueError
    except ValueError:
        await update.message.reply_text("❌ Minimum top up amount is ৳10. Please enter a valid amount:", reply_markup=cancel_kb())
        return TOPUP_AMOUNT

    ctx.user_data["topup_amount"] = amount
    payment_info = await db.get_setting("nagad_bkash_info", "📲 Nagad/bKash info missing")

    await update.message.reply_text(
        f"💰 <b>Adding: ৳{amount:,.2f}</b>\n\n"
        f"{payment_info}\n\n"
        f"📝 <b>Send EXACTLY ৳{amount:,.2f} and enter your Transaction ID below:</b>",
        parse_mode=ParseMode.HTML,
        reply_markup=cancel_kb()
    )
    return TOPUP_TXN


async def topup_txn_received(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    txn_id = update.message.text.strip()
    if len(txn_id) < 4:
        await update.message.reply_text("❌ Invalid Transaction ID. Try again:", reply_markup=cancel_kb())
        return TOPUP_TXN
    
    ctx.user_data["topup_txn"] = txn_id
    order_id = generate_order_id()
    ctx.user_data["topup_order_id"] = order_id
    
    amount = ctx.user_data["topup_amount"]
    user = update.effective_user
    
    summary = format_order_summary_user("➕ Wallet Topup", user, {"Target": "My Account Wallet"}, txn_id, order_id, amount)
    
    await update.message.reply_text(summary, parse_mode=ParseMode.HTML, reply_markup=confirm_cancel_kb(order_id))
    return TOPUP_CONFIRM


async def topup_place_order(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer("⏳ Processing top-up request...")
    user = update.effective_user
    
    txn_id = ctx.user_data.get("topup_txn", "")
    amount = ctx.user_data.get("topup_amount", 0.0)
    
    # Save the order as 'wallet_topup'
    order = await db.create_order(
        user_id=user.id,
        service="wallet_topup",
        details={"Note": "Wallet Topup"},
        txn_id=txn_id,
        amount_bdt=amount
    )
    
    owner_text = format_order_summary_owner("➕ Wallet Topup", user, {"Target": "Wallet Topup"}, txn_id, order["order_id"], amount)
    await notify_owner(ctx.bot, owner_text, reply_markup=owner_review_kb(order["order_id"]))
    await notify_log_group(ctx.bot, f"📥 NEW WALLET TOPUP\n\n{owner_text}")
    
    await query.edit_message_text(
        f"✅ <b>Topup Request Submitted!</b>\n\n"
        f"🆔 ID: <code>{order['order_id']}</code>\n"
        f"⏳ The amount will be added to your wallet once approved.",
        parse_mode=ParseMode.HTML,
        reply_markup=back_to_menu_kb()
    )
    ctx.user_data.clear()
    return ConversationHandler.END
