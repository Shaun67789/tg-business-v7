from __future__ import annotations
import logging
from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from telegram.constants import ParseMode

from bot import database as db
from bot.keyboards import back_to_menu_kb, cancel_kb
from bot.utils import notify_log_group
from bot.states import CLAIM_UID

logger = logging.getLogger(__name__)

async def claim_entry(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    
    level = query.data.replace("claim_referral_", "")
    ctx.user_data["claim_level"] = int(level)
    
    # Check reward
    reward_name = await db.get_setting(f"referral_lvl{level}_reward", "Reward")
    ctx.user_data["claim_reward"] = reward_name
    
    await query.edit_message_text(
        f"🎁 <b>Claim Level {level} Reward</b>\n\n"
        f"🏆 <b>Reward:</b> {reward_name}\n\n"
        f"🎮 Please enter your <b>Free Fire UID</b> to receive your reward:",
        parse_mode=ParseMode.HTML,
        reply_markup=cancel_kb()
    )
    return CLAIM_UID

async def claim_uid_received(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    uid = update.message.text.strip()
    user = update.effective_user
    
    if len(uid) < 5:
        await update.message.reply_text("❌ Invalid UID. Please enter a valid Free Fire UID:", reply_markup=cancel_kb())
        return CLAIM_UID
    
    level = ctx.user_data.get("claim_level")
    reward_name = ctx.user_data.get("claim_reward")
    
    # Save claim
    success = await db.create_referral_claim(user.id, level, reward_name, uid)
    
    if success:
        admin_msg = (
            f"🎁 <b>NEW REFERRAL REWARD CLAIM</b>\n\n"
            f"👤 <b>User:</b> @{user.username or 'N/A'} (<code>{user.id}</code>)\n"
            f"🔰 <b>Level:</b> {level}\n"
            f"🏆 <b>Reward:</b> {reward_name}\n"
            f"🎮 <b>Free Fire UID:</b> <code>{uid}</code>\n\n"
            f"<i>Please send the reward manually.</i>"
        )
        await notify_log_group(ctx.bot, admin_msg)
        
        await update.message.reply_text(
            f"✅ <b>Claim Submitted Successfully!</b>\n\n"
            f"Your Free Fire UID: <code>{uid}</code>\n"
            f"Your reward will be sent by the admin soon.",
            parse_mode=ParseMode.HTML,
            reply_markup=back_to_menu_kb()
        )
    else:
        await update.message.reply_text(
            f"❌ Failed to submit claim. You may have already claimed this level.",
            reply_markup=back_to_menu_kb()
        )
        
    ctx.user_data.clear()
    return ConversationHandler.END
