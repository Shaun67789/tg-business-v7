from __future__ import annotations
import logging
from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from telegram.constants import ParseMode

from bot import database as db
from bot.keyboards import back_to_menu_kb, cancel_kb
from bot.states import REDEEM_CODE

logger = logging.getLogger(__name__)

async def redeem_entry(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()

    await query.edit_message_text(
        "🎁 <b>Redeem Code</b>\n\n"
        "If you have a special redeem code for free wallet funds, please type it below:",
        parse_mode=ParseMode.HTML,
        reply_markup=cancel_kb(),
    )
    return REDEEM_CODE

async def redeem_code_received(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    code = update.message.text.strip()
    user = update.effective_user
    
    # Process
    success, msg = await db.use_redeem_code(user.id, code)
    
    await update.message.reply_text(
        msg,
        parse_mode=ParseMode.HTML,
        reply_markup=back_to_menu_kb()
    )
    return ConversationHandler.END
