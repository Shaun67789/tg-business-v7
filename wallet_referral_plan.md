# Project Plan: Wallet System & Advanced Referral Scheme

## 1. Database Schema Overhaul (Current Phase)
- Modify `users` table to include `wallet_balance NUMERIC(12,2) DEFAULT 0.00`.
- Create `referral_claims` table to manage Free Fire reward redemptions.
- Insert new default configuration keys into `settings` (Welcome default 19 BDT, Referral Level 1-4 definitions).
- Provide instructions to the owner to run the `ALTER` SQL scripts on their active Supabase instance so we do not wipe current users.

## 2. Core Bot Logic (`bot/database.py` & `config`)
- Update `upsert_user()` to detect first-time registrations and automatically credit the configured `welcome_bonus`.
- Add `update_wallet_balance(user_id, amount, operation)` function (supporting addition/deduction).
- Add `get_referral_claims(user_id)` and `create_referral_claim(...)`.

## 3. Bot Wallet Feature (Handlers)
- Update `bot/keyboards.py` main menu to show **"💳 My Wallet"** (shows balance, Add Funds button).
- Build **Wallet Topup Flow** (`wallet_topup` conversations) — similar flow to buying stars, asking for amount -> TXN ID -> sending to admin.
- Update **Orders Flow** (Stars, Premium, Views, etc): Instead of blindly giving the Nagad number, ask: "How to pay? [💰 Wallet Balance (৳500)] or [📲 Direct Payment]". 
- If the user chooses Wallet and has enough balance, immediately deduct the balance and put the order in `pending`, notifying the owner that it is pre-paid via wallet.

## 4. Admin Feature Modifications (`admin/routes/*` & HTML)
- When the admin clicks **Confirm** on an order where `service == 'wallet_topup'`, automatically fire a database hook to ADD the `amount_bdt` to the specific user's `wallet_balance`.
- **Admin Dashboard > Users:** Display user's current wallet balance, with the ability for Admin to manually edit/credit/deduct it.
- Enable `{wallet}` template tag in custom Welcome Messages and Payment Notes.

## 5. Free Fire Referral Rewards
- Update "My Referral Link" section to show current total referrals and exactly how many are needed for the next tier (e.g., Level 1: 5 req, Level 2: 25 total).
- If a user meets a tier but hasn't claimed it, show a **🎁 Claim Level X Reward** button.
- Clicking claim asks for their **Free Fire UID**.
- Submitting Free Fire UID sends an alert to the admin and creates a `referral_claims` entry.
- Render all these referral settings dynamically so they can be securely modified from the Admin Panel.

## 6. Redeem Codes System
- Modify `supabase_schema.sql` to include `redeem_codes` and `redeem_uses` tables.
- Add admin endpoints (`admin/routes/redeem.py`) to list, create, and delete redeem codes.
- Create an Admin Dashboard page `templates/redeem.html` for managing codes and tracking exactly how many times each has been used.
- Add a new "🎁 Redeem Code" inline button to the Main Menu.
- Create a conversational handler `redeem_conv` asking for the code.
- Implement `use_redeem_code(user_id, code)` logic to safely check for expiration/usage limits, log the claim, and add the BDT directly to their wallet.
