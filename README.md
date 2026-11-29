# FacxSuite — Telegram monitor bot

Instagram + Facebook **ban / post / unban** radars, instant checks, subscriptions &
payments, Discord + channel relays, a fully customisable Owner Panel, and **force-join**.

## Deploy on Render
1. Put `facxsuite.py` + `requirements.txt` in a **private** GitHub repo.
2. Render → New → **Web Service** → connect it.
   - Build: `pip install -r requirements.txt`
   - Start: `python facxsuite.py`
3. Deploy. (It binds `$PORT` for a keep-alive page and polls Telegram.)
4. For 24/7, use a paid instance or ping the service URL every few minutes.

Token, owner ID (8404630327), brand (FacxSuite) and force-join (@Fuctuals) are already set.

## First run
- Open the bot → **/admin** → Owner Panel.
  - **Customise** → branding, accent texts, **All settings** (edit `FORCE_JOIN` to add more
    channels/groups, comma-separated), Emojis, Plans & Prices.
  - **Modules** → show/hide features (Story is off; Ban / Unban / Post are on).
  - **Sessions / Proxy / FB Cookie** → add if you want logged-in checks (public mode works without).
  - **Payments** → UPI (Razorpay), crypto (@CryptoBot), wallets, or message-owner.
- `/grant <id> <plan>` · `/revoke <id>` · `/testban @user 3h 12m` · `/testpost <link> 45m`
- Add the bot as **admin** in each force-join channel so it can verify membership.

Everything saves and backs up automatically (Telegram pinned backup + `facxsuite_data.json`).
