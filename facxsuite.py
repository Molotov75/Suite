"""
╔══════════════════════════════════════════════════════════════════════╗
║                    FACXSUITE  ·  TELEGRAM  SUITE                     ║
║     Instagram + Facebook Ban Radar · subscriptions · premium UI     ║
║        Account bans · Post / Reel removals · Story deletions         ║
╚══════════════════════════════════════════════════════════════════════╝

SETUP
  1. @BotFather → /newbot → copy the token.
  2. Put TELEGRAM_TOKEN and OWNER_IDS (your Telegram user ID — send /id to the bot) below,
     or in Render → Environment (env values win).
  3. Render: Web Service · Build: pip install -r requirements.txt · Start: python facxsuite.py
  4. Open the bot → /admin → add Instagram sessions (only Story Radar truly needs one), proxy,
     Facebook cookie, who may use it.  Everything is saved and backed up automatically.

COMMANDS
  /check <account or post link>   instant status card
  /banwatch <account>             alert when an Instagram / Facebook account goes down
  /postwatch <post / reel link>   alert when an Instagram / Facebook post is removed
  /storywatch <story link | @user> alert when an Instagram story is deleted before 24 h
  /radars                         your radars here (stop buttons)
  /stop <target>                  stop a radar
  /plans  /myplan                 subscription plans · your plan
  /testban @user 3h 12m           owner: preview a ban alert (real account data, marked TEST ALERT)
  /testpost <link> 45m            owner: preview a post-removed alert (marked TEST ALERT)
  /admin                          Owner Panel   ·   /grant <id> <plan>  ·  /revoke <id>
  /allowgroup (in a group)        everyone in that group can use it for free

SUBSCRIPTIONS
  Owner Panel → Payments: switch each method ON/OFF — UPI/card (Razorpay, automatic), crypto
  (@CryptoBot, automatic), your own crypto wallets (buyer sends TXID, you approve) and
  "message the owner". Buyers pick a method; automatic ones activate the plan within seconds. Prices, durations, radar limits and the plans text: Owner Panel → Plans & Prices.
"""
import os, re, io, gc, sys, json, time, math, random, base64, hashlib, signal, logging, threading, traceback
import urllib.parse
from urllib.parse import quote as urlquote
from html import escape as _esc
from threading import Thread
from concurrent.futures import ThreadPoolExecutor

import requests
from flask import Flask

try:
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
except ImportError:
    Image = ImageDraw = ImageFont = ImageFilter = None

# ═══════════════════════════════════════════════════════════════════════
#  CONFIG
# ═══════════════════════════════════════════════════════════════════════
CONFIG = {
    # Subscription plan emojis
    "EMOJI_DIAMOND":  "5427168083074628963",
    "EMOJI_BRONZE":   "5453902265922376865",
    "EMOJI_SILVER":   "5447203607294265305",
    "EMOJI_GOLD":     "5440539497383087970",
    "EMOJI_LIFETIME": "6123148919003159149",
    "EMOJI_BOLT":     "5398106427384429828",
    "EMOJI_THUMB":    "5337080053119336309",
    "EMOJI_ROBOT":    "5870531058755178453",
    "EMOJI_BTN_PLANS": "5427168083074628963",
    "EMOJI_BTN_BRONZE": "5453902265922376865", "EMOJI_BTN_SILVER": "5447203607294265305",
    "EMOJI_BTN_GOLD": "5440539497383087970", "EMOJI_BTN_LIFETIME": "6123148919003159149",

    "TELEGRAM_TOKEN": "9296227004:AAEcB6Jt5Zsn6H7BU12ms0Cx2BNVs1a0Xt0",
    "OWNER_IDS": "8404630327",            # owner Telegram user ID(s), comma-separated
    "BRAND": "FacxSuite",
    "TIMEZONE": "+05:30 IST",             # India time

    # Instagram / Facebook access (also settable in /admin)
    "IG_SESSIONID": "", "IG_SESSIONID_2": "", "IG_SESSIONID_3": "",
    "PROXY_URL": "",
    "FB_COOKIE": "",
    "SESSION_ROTATE": "1",
    "SESSION_MODE": "public",             # "public" = logged-out checks first, sessions only as last resort · "never" · "normal"
    "IG_API_URL": "", "IG_API_KEY": "", "IG_API_KEY_HEADER": "x-rapidapi-key", "IG_API_HOST": "",

    # Radar tuning
    "CHECK_INTERVAL": "40000",            # ms between checks of one target (30–120 s)
    "IG_BUDGET_PM": "30",                 # background checks per minute, all radars together
    "IG_GAP": "500", "IG_CACHE_MS": "10000", "IG_CONCURRENCY": "3",
    "DATA_DIR": ".",
    "BUTTON_STYLES": "1",                 # coloured buttons (primary / success / danger)
    "MODULES_OFF": "story",               # story watch hidden; ban / post / unban stay on — toggle any in Owner Panel → Modules
    "FORCE_JOIN": "@Fuctuals",            # channels/groups users must join first — add more, comma-separated, in Owner Panel → All settings
    "FORCE_JOIN_TEXT": "",                # optional custom join message (HTML) — blank uses the default

    # Subscriptions
    "PAYMENT_CONTACT": "",                # where buyers pay you: "@yourusername" or a t.me link
    "PAY_UPI": "1",                       # 1/0 — UPI / card via Razorpay (automatic)
    "PAY_CRYPTO": "1",                    # 1/0 — crypto via @CryptoBot (automatic)
    "PAY_WALLET": "0",                    # 1/0 — your own wallet addresses, buyer sends TXID, you approve
    "PAY_MANUAL": "1",                    # 1/0 — "message the owner" + one-tap Activate
    "CRYPTOBOT_TOKEN": "",                # @CryptoBot → Crypto Pay → Create App → API token
    "CRYPTOBOT_TESTNET": "0",
    "CRYPTOBOT_ASSETS": "USDT,TON,BTC,ETH,LTC,BNB,TRX,USDC",
    "RAZORPAY_KEY_ID": "",                # rzp_live_… or rzp_test_…  (or set in Owner Panel → Payments)
    "RAZORPAY_KEY_SECRET": "",
    "FREE_CHECKS_PER_DAY": "0",           # /check uses per day for people without a plan (0 = none — everything is locked)

    # Premium emoji (custom emoji IDs) — change any of them in /admin → Emojis
    "EMOJI_INSTAGRAM": "5319160079465857105",
    "EMOJI_ONLINE":    "5416081784641168838",
    "EMOJI_BACK":      "5224607267797606837",
    "EMOJI_DEAD":      "5904542823167824187",
    "EMOJI_POSTS":     "5282843764451195532",
    "EMOJI_FOLLOWERS": "5282843764451195532",
    "EMOJI_FOLLOWING": "5870903672937911120",
    "EMOJI_WATCH":     "5893102202817352158",
    "EMOJI_STORY":     "5854710508065658472",
    "EMOJI_TAT":       "5893376775781617954",
    "EMOJI_SELECT":    "6332266646102614208",
    "EMOJI_TRACK":     "5440660757194744323",
    "EMOJI_VERIFIED":  "5084979757905347540",
    "EMOJI_CROWN": "", "EMOJI_SPARKLE": "", "EMOJI_BELL": "", "EMOJI_CHART": "", "EMOJI_LIST": "",
    "EMOJI_WARN": "", "EMOJI_CROSS": "", "EMOJI_CLOCK": "", "EMOJI_LINK": "", "EMOJI_USER": "",
    "EMOJI_SHIELD": "", "EMOJI_ROCKET": "", "EMOJI_GEAR": "", "EMOJI_SEARCH": "", "EMOJI_TRASH": "",
    "EMOJI_BAN": "", "EMOJI_LOADING": "", "EMOJI_TARGET": "", "EMOJI_HOME": "",
    "EMOJI_BTN_CHECK":   "5386367538735104399",
    "EMOJI_BTN_STATS":   "5341715473882955310",
    "EMOJI_BTN_UNBAN":   "5206607081334906820",
    "EMOJI_BTN_BAN":     "5240241223632954241",
    "EMOJI_BTN_LIST":    "5282843764451195532",
    "EMOJI_BTN_WEBHOOK": "5458603043203327669",
    "EMOJI_BTN_HELP":    "5395695537687123235",
    "EMOJI_BTN_PROFILE": "5319160079465857105",
    "EMOJI_BTN_REFRESH": "5402186569006210455",
    "EMOJI_BTN_SHARE":   "5402186569006210455",
    "EMOJI_BTN_MENU":    "5406745015365943482",
    "EMOJI_BTN_VERIFY":  "5084979757905347540",
    "EMOJI_BTN_POST":    "5282843764451195532",
    "EMOJI_BTN_STORY":   "5854710508065658472",
    "EMOJI_BTN_STOP": "", "EMOJI_BTN_BACK": "", "EMOJI_BTN_CANCEL": "", "EMOJI_BTN_JOIN": "",
    "EMOJI_BTN_ADMIN": "", "EMOJI_BTN_TEST": "", "EMOJI_BTN_SUPPORT": "", "EMOJI_BTN_LINK": "",
}
S = {}


def cfg(k):
    if k in S and S[k] is not None:
        return str(S[k])
    v = os.environ.get(k)
    return str(v) if v not in (None, "") else str(CONFIG.get(k, ""))


def cfg_int(k, d):
    try:
        return int(float(cfg(k)))
    except Exception:
        return d


TOKEN = (os.environ.get("TELEGRAM_TOKEN") or CONFIG["TELEGRAM_TOKEN"]).strip()
API = "https://api.telegram.org/bot%s/" % TOKEN
DATA_FILE = os.path.join(cfg("DATA_DIR") or ".", "facxsuite_data.json")
BRAND = BOT_NAME = cfg("BRAND") or "FacxSuite"
BOT_USERNAME = ""
CHECK_INTERVAL, IG_GAP, IG_CACHE = 40.0, 0.5, 10.0
PROXY_URL, PROXIES = "", None
IG_API_URL = IG_API_KEY = IG_API_HOST = ""
IG_API_KEY_HEADER = "x-rapidapi-key"
OWNER_IDS = []
IG_SESSIONIDS = []
SESSION_MODE = "public"
BUTTON_STYLES = True
LOCK = threading.RLock()
DB = {"names": {}}
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")

EMOJI_FALLBACK = {
    "STORY": "📸", "INSTAGRAM": "📸", "ONLINE": "🟢", "BACK": "🎉", "DEAD": "💀", "POSTS": "🖼", "FOLLOWERS": "👥",
    "FOLLOWING": "➕", "WATCH": "👀", "TAT": "⏱", "SELECT": "👇", "TRACK": "📡", "VERIFIED": "✅",
    "CROWN": "👑", "SPARKLE": "✨", "BELL": "🔔", "CHART": "📊", "LIST": "📋", "WARN": "⚠️", "CROSS": "❌",
    "CLOCK": "🕒", "LINK": "🔗", "USER": "👤", "SHIELD": "🛡", "ROCKET": "🚀", "GEAR": "⚙️", "SEARCH": "🔍",
    "TRASH": "🗑", "BAN": "🚫", "DIAMOND": "💎", "LOADING": "⏳", "TARGET": "🎯", "HOME": "🏠", "FACEBOOK": "📘",
    "TEST": "🧪", "BRONZE": "🥉", "SILVER": "🥈", "GOLD": "🥇", "LIFETIME": "💠", "BOLT": "⚡️", "THUMB": "👍", "ROBOT": "🤖",
}


def who_set(_):
    return ""


# ═══════════════════════════════════════════════════════════════════════
#  RADAR ENGINE  (Instagram + Facebook lookups, stories, cards, Telegram API)
# ═══════════════════════════════════════════════════════════════════════
log = logging.getLogger("facxsuite").info

IG_CONCURRENCY = max(1, cfg_int("IG_CONCURRENCY", 3))

_sid_idx = [0]

_SESS_OK = threading.local()

LAST_RESORT = {}

class use_session:
    """with use_session(): ...  — lets the code inside use an Instagram session even in no-session mode."""
    def __enter__(self):
        self.prev = getattr(_SESS_OK, "on", False)
        _SESS_OK.on = True

    def __exit__(self, *a):
        _SESS_OK.on = self.prev

def sessions_allowed():
    return SESSION_MODE == "normal" or getattr(_SESS_OK, "on", False)

app = Flask(__name__)

def run():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

TG = requests.Session()

class TgError(Exception):
    def __init__(self, desc, code=0):
        Exception.__init__(self, desc)
        self.code = code

def tg(method, files=None, timeout=40, **params):
    data = {}
    for k, v in params.items():
        if v is None:
            continue
        if isinstance(v, bool):
            data[k] = "true" if v else "false"
        elif isinstance(v, (dict, list)):
            data[k] = json.dumps(v, ensure_ascii=False)
        else:
            data[k] = v
    for attempt in range(3):
        try:
            r = TG.post(API + method, data=data, files=files, timeout=timeout)
            j = r.json()
        except (requests.RequestException, ValueError) as e:
            if attempt == 2:
                raise TgError(str(e))
            time.sleep(1.5)
            continue
        if j.get("ok"):
            return j.get("result")
        ra = (j.get("parameters") or {}).get("retry_after")
        if j.get("error_code") == 429 and ra and attempt < 2:
            time.sleep(min(ra, 30) + 0.2)
            continue
        raise TgError(j.get("description", "unknown error"), j.get("error_code", 0))

def safe(fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:
        log("tg: %s" % e)
        return None

def send(chat_id, text, kb=None, **extra):
    return tg("sendMessage", chat_id=chat_id, text=text, parse_mode="HTML", reply_markup=kb,
              link_preview_options={"is_disabled": True}, **extra)

def show_text(chat_id, text, kb=None, query=None):
    """Edit the button's message in place when possible, else send a new one."""
    m = query and query.get("message")
    if m and not m.get("photo") and not m.get("animation"):
        try:
            return tg("editMessageText", chat_id=chat_id, message_id=m["message_id"], text=text,
                      parse_mode="HTML", reply_markup=kb, link_preview_options={"is_disabled": True})
        except TgError as e:
            if "not modified" in str(e).lower():
                return None
    return send(chat_id, text, kb)

def delete_msg(chat_id, mid):
    safe(tg, "deleteMessage", chat_id=chat_id, message_id=mid)

def esc(t):
    return _esc(str(t), quote=False)

def E(name):
    fb = EMOJI_FALLBACK.get(name, "")
    i = cfg("EMOJI_" + name).strip()
    return '<tg-emoji emoji-id="%s">%s</tg-emoji>' % (i, fb) if i.isdigit() else fb

def tg_fmt(text):
    """Plain text with {{NAME}} tokens -> escaped HTML with emojis."""
    return re.sub(r"\{\{(\w+)\}\}", lambda m: E(m.group(1)), esc(text))

def bt(key, label, fb="", style=None, cb=None, url=None):
    """Inline button with premium emoji icon + optional colour (primary/success/danger)."""
    i = cfg("EMOJI_BTN_" + key).strip()
    b = {"text": label, "icon_custom_emoji_id": i} if i.isdigit() else {"text": (fb + " " if fb else "") + label}
    if style and BUTTON_STYLES:
        b["style"] = style
    if cb:
        b["callback_data"] = cb
    if url:
        b["url"] = url
    return b

LINE = "━━━━━━━━━━━━━━━━━━━━"

def H(emoji, title):
    return "%s <b>%s</b>\n%s" % (E(emoji), title.replace("&", "&amp;"), LINE)

def Q(body):
    return "<blockquote>%s</blockquote>" % body

def num_fmt(n):
    try:
        return "{:,}".format(int(n))
    except Exception:
        return str(n)

def clean_user(text):
    f = clean_fb(text)
    if f:
        return f
    u = re.sub(r"^https?://(www\.)?instagram\.com/", "", str(text or "").strip(), flags=re.I)
    u = re.split(r"[/?#\s]", u)[0]
    u = re.sub(r"^@", "", u).lower()
    return u if re.fullmatch(r"[a-z0-9._]{1,30}", u) else ""

def clean_post_url(text):
    m = re.search(r"instagram\.com/(p|reel|reels)/([A-Za-z0-9_-]+)", str(text or ""), re.I)
    if not m:
        return clean_fb_post(text)
    return "https://www.instagram.com/%s/%s/" % ("p" if m.group(1).lower() == "p" else "reel", m.group(2))

def ig_url(u):
    return fb_url(u) if is_fb(u) else "https://www.instagram.com/%s/" % u

FB_HOST_RE = r"(?:https?://)?(?:(?:www|m|mbasic|web|business)\.)?(?:facebook|fb)\.com/"

FB_RESERVED = {"profile.php", "people", "pages", "pg", "groups", "watch", "reel", "reels", "share", "story.php", "permalink.php",
               "photo", "photo.php", "photos", "videos", "events", "marketplace", "login", "login.php", "home.php", "gaming", "hashtag"}

def is_fb(u):
    return str(u or "").startswith("fb:")

def fb_slug(u):
    return str(u)[3:] if is_fb(u) else str(u)

def clean_fb(text):
    t = str(text or "").strip()
    m = re.match(r"^fb\s*[:/ ]\s*@?([A-Za-z0-9.]{3,60})$", t, re.I)                 # "fb zuck" / "fb:zuck"
    if m:
        return "fb:" + m.group(1).lower()
    m = re.match(FB_HOST_RE + r"(.*)$", t, re.I)
    if not m:
        return ""
    rest = m.group(1)
    q = re.search(r"[?&]id=(\d{5,20})", rest)
    if rest.lower().startswith("profile.php") and q:
        return "fb:id." + q.group(1)
    pm = re.match(r"people/[^/]+/(\d{5,20})", rest, re.I) or re.match(r"(?:pages|pg)/(?:[^/]+/)?(\d{5,20})", rest, re.I)
    if pm:
        return "fb:id." + pm.group(1)
    seg = re.split(r"[/?#]", rest)[0]
    if seg.lower() in FB_RESERVED or not re.fullmatch(r"[A-Za-z0-9.]{3,60}", seg or ""):
        return ""
    if re.search(r"/(posts|videos|photos|reel|permalink)/", "/" + rest, re.I):           # that's a post link, not a profile
        return ""
    return "fb:" + seg.lower()

def fb_url(u):
    s = fb_slug(u)
    return "https://www.facebook.com/profile.php?id=%s" % s[3:] if s.startswith("id.") else "https://www.facebook.com/%s" % s

def fb_name(u):
    s = fb_slug(u)
    return "ID " + s[3:] if s.startswith("id.") else s

def handle(u):
    """How a target is written in messages: @name (Instagram) or fb/name (Facebook)."""
    return ("fb/" + fb_name(u)) if is_fb(u) else "@" + str(u)

def platform(u):
    return "Facebook" if is_fb(u) else "Instagram"

FB_POST_RES = [r"/groups/[^/]+/(?:posts|permalink)/(\d{5,})", r"/(?:[A-Za-z0-9.]+)/(?:posts|videos)/(?:[^/?#]+/)?([A-Za-z0-9]{5,})",
               r"/reels?/(\d{5,})", r"/watch/?\?v=(\d{5,})", r"[?&]story_fbid=([A-Za-z0-9]{5,})", r"[?&]fbid=(\d{5,})",
               r"/share/(?:[a-z]/)?([A-Za-z0-9]{5,})", r"/videos/(\d{5,})", r"/photos/(?:[^/?#]+/)?(\d{5,})", r"/permalink/(\d{5,})"]

def clean_fb_post(text):
    t = str(text or "").strip()
    w = re.match(r"(?:https?://)?fb\.watch/([A-Za-z0-9_-]{4,})", t, re.I)
    if w:
        return "https://fb.watch/%s/" % w.group(1)
    m = re.match(FB_HOST_RE + r"(\S+)$", t, re.I)
    if not m:
        return ""
    rest = "/" + m.group(1)
    for rx in FB_POST_RES:
        if re.search(rx, rest, re.I):
            keep = re.sub(r"[?&](?!(?:story_fbid|id|v|fbid)=)[^=&]+=[^&]*", "", rest.split("#")[0])
            keep = re.sub(r"^([^?]*)&", r"\1?", keep)
            return "https://www.facebook.com" + keep
    return ""

def post_code(url):
    """Short id used in buttons / stop commands."""
    m = re.search(r"instagram\.com/(?:p|reel)/([A-Za-z0-9_-]+)", url)
    if m:
        return m.group(1)
    for rx in [r"fb\.watch/([A-Za-z0-9_-]+)"] + FB_POST_RES:
        m = re.search(rx, url, re.I)
        if m:
            return m.group(1)[-24:]
    return hashlib.md5(url.encode()).hexdigest()[:12]

_api_skip_until = [0.0]

UA_POOL = [
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36",
]

PREVIEW_UA = "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)"

MOBILE_UA = "Instagram 275.0.0.27.98 Android (33/13; 420dpi; 1080x2340; Google; Pixel 7; panther; tensor; en_US; 458229237)"

SID_DEAD = {}

SID_STRIKES = {}

_rr = [0]

_sid_lock = threading.Lock()

def rotate_on():
    return cfg("SESSION_ROTATE") != "0" and len(IG_SESSIONIDS) > 1

def live_sids():
    now = time.time()
    live = [x for x in IG_SESSIONIDS if SID_DEAD.get(x, 0) < now]
    return live or list(IG_SESSIONIDS)

def current_sid():
    if not IG_SESSIONIDS:
        return ""
    if rotate_on():                              # round-robin: every request uses the next live session
        with _sid_lock:
            live = live_sids()
            sid = live[_rr[0] % len(live)]
            _rr[0] += 1
            return sid
    sid = IG_SESSIONIDS[_sid_idx[0] % len(IG_SESSIONIDS)]
    if SID_DEAD.get(sid, 0) > time.time():       # failover mode: skip a dead one
        live = live_sids()
        if live and live[0] in IG_SESSIONIDS:
            _sid_idx[0] = IG_SESSIONIDS.index(live[0])
            sid = live[0]
    return sid

def sid_feedback(sid, res, url):
    """Marks a session dead after 2 login-wall answers in a row on the API (skipped for 20 min)."""
    if not sid or "/api/v1/" not in url:
        return
    if res.status_code == 200:
        SID_STRIKES.pop(sid, None)
        SID_DEAD.pop(sid, None)
    elif res.status_code in (401, 403) or (300 <= res.status_code < 400 and re.search(r"login|challenge", res.headers.get("location", ""), re.I)):
        SID_STRIKES[sid] = SID_STRIKES.get(sid, 0) + 1
        if SID_STRIKES[sid] >= 2 and SID_DEAD.get(sid, 0) < time.time():
            SID_DEAD[sid] = time.time() + 1200
            log("[IG_SESSIONID] #%d looks expired — skipped for 20 min" % (IG_SESSIONIDS.index(sid) + 1 if sid in IG_SESSIONIDS else 0))

def rotate_sid(reason):
    if len(IG_SESSIONIDS) <= 1:
        return False
    if rotate_on():
        return True                              # rotation already moves on; dead ones are skipped by sid_feedback
    SID_DEAD[IG_SESSIONIDS[_sid_idx[0] % len(IG_SESSIONIDS)]] = time.time() + 1200
    _sid_idx[0] = (_sid_idx[0] + 1) % len(IG_SESSIONIDS)
    log("[IG_SESSIONID] switched to #%d/%d (%s)" % (_sid_idx[0] + 1, len(IG_SESSIONIDS), reason))
    return True

_CSRF = "".join(random.choice("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") for _ in range(32))

LAST_IG = {}

IG_TIMEOUT = 8

SRC_BAD = {}

PRIMARY_SRCS = ("api-web", "api-app", "html-public", "html", "embed")

def src_ok(name):
    name = _sk(name)
    if SRC_BAD.get(name, 0) < time.time():
        return True
    if SESSION_MODE != "normal":
        return False                                     # cooling down = wait, don't hammer
    # if EVERY primary source is cooling down, try them anyway (maybe the proxy/session was just fixed)
    return all(SRC_BAD.get(p, 0) > time.time() for p in PRIMARY_SRCS)

def ig_get(url, headers, timeout, session=True):
    timeout = min(timeout, IG_TIMEOUT)
    h = {"Accept-Language": "en-US,en;q=0.9"}
    h.update(headers)
    sid = current_sid() if (session and sessions_allowed()) else ""
    if sid:
        uid = urllib_unquote(sid).split(":")[0]
        h["Cookie"] = "sessionid=%s; ds_user_id=%s; csrftoken=%s; ig_nrcb=1" % (sid, uid, _CSRF)
        h.setdefault("X-CSRFToken", _CSRF)
    else:
        h["Cookie"] = "csrftoken=%s; ig_nrcb=1" % _CSRF
    res = requests.get(url, headers=h, timeout=timeout, allow_redirects=False, proxies=PROXIES)
    sid_feedback(sid, res, url)
    return res

SRC_STRIKES = {}

def _sk(name):
    """Logged-in requests in no-session mode get their own cool-down (a 429 on public pages doesn't block the last resort)."""
    return name + "+s" if (SESSION_MODE != "normal" and getattr(_SESS_OK, "on", False)) else name

def _note(src, res_or_err):
    src = _sk(src)
    code = res_or_err if isinstance(res_or_err, str) else str(res_or_err.status_code)
    LAST_IG[src] = (time.strftime("%H:%M:%S"), code)
    if code in ("200", "404"):
        SRC_BAD.pop(src, None)
        SRC_STRIKES.pop(src, None)
    elif code == "429":
        k = SRC_STRIKES[src] = SRC_STRIKES.get(src, 0) + 1
        SRC_BAD[src] = time.time() + min(1800, 300 * 2 ** (k - 1))     # 5 → 10 → 20 → 30 min
    elif code in ("401", "403") or code.startswith("3"):
        SRC_BAD[src] = time.time() + 300
    elif code.startswith("error"):
        SRC_BAD[src] = time.time() + 120

def ig_result(banned, username, method, **extra):
    r = {"banned": banned, "followers": "N/A", "following": "N/A", "posts": "N/A", "fullName": username,
         "avatar": "", "verified": None, "method": method, "latestPostUrl": "", "pk": ""}
    r.update(extra)
    return r

def is_login_redirect(res):
    return 300 <= res.status_code < 400 and re.search(r"login|challenge|accounts", res.headers.get("location", ""), re.I)

def _pick(obj, keys):
    for k in keys:
        v = obj
        for part in k.split("."):
            v = v.get(part) if isinstance(v, dict) else None
        if v is not None:
            return v
    return None

def try_custom_api(username):
    if not IG_API_URL:
        return None
    try:
        url = IG_API_URL.replace("{username}", urlquote(username)) if "{username}" in IG_API_URL else \
            IG_API_URL + ("&" if "?" in IG_API_URL else "?") + "username=" + urlquote(username)
        h = {"Accept": "application/json"}
        if IG_API_KEY:
            h[IG_API_KEY_HEADER] = IG_API_KEY
        if IG_API_HOST:
            h["x-rapidapi-host"] = IG_API_HOST
        res = requests.get(url, headers=h, timeout=12)
        if res.status_code == 404:
            return ig_result(True, username, "custom-api")
        if not res.ok:
            return None
        j = res.json()
        user = j.get("user") or (j.get("data") or {}).get("user") or j.get("data") or j.get("result") or j.get("profile") or j
        if not isinstance(user, dict):
            return None
        msg = str(user.get("message") or j.get("message") or j.get("error") or "")
        if user.get("exists") is False or user.get("found") is False or re.search(r"not ?found|no such user|does ?n.?t exist", msg, re.I):
            return ig_result(True, username, "custom-api")
        fw = _pick(user, ["follower_count", "followers", "followers_count", "edge_followed_by.count"])
        fg = _pick(user, ["following_count", "following", "edge_follow.count"])
        ps = _pick(user, ["media_count", "posts", "posts_count", "edge_owner_to_timeline_media.count"])
        if fw is None and fg is None and ps is None and not user.get("full_name") and not user.get("username"):
            return None
        ver = _pick(user, ["is_verified", "verified", "isVerified"])
        return ig_result(False, username, "custom-api",
                         followers=num_fmt(fw) if fw is not None else "N/A",
                         following=num_fmt(fg) if fg is not None else "N/A",
                         posts=num_fmt(ps) if ps is not None else "N/A",
                         fullName=user.get("full_name") or user.get("fullName") or username,
                         avatar=user.get("profile_pic_url_hd") or user.get("profile_pic_url") or user.get("avatar") or "",
                         verified=bool(ver) if ver is not None else None)
    except Exception as e:
        log("[custom IG API] %s" % e)
        return None

def latest_post_url(user):
    """Newest post (by time — pinned posts are listed first, so don't just take [0])."""
    try:
        edges = user["edge_owner_to_timeline_media"]["edges"]
        node = max((e["node"] for e in edges), key=lambda n: n.get("taken_at_timestamp") or 0)
        vid = node.get("is_video") or node.get("product_type") == "clips"
        return "https://www.instagram.com/%s/%s/" % ("reel" if vid else "p", node["shortcode"])
    except Exception:
        return ""

def parse_api_user(user, username):
    g = lambda a: (user.get(a) or {}).get("count") if isinstance(user.get(a), dict) else None
    return ig_result(False, username, "api",
                     followers=num_fmt(g("edge_followed_by") or user.get("follower_count") or 0),
                     following=num_fmt(g("edge_follow") or user.get("following_count") or 0),
                     posts=num_fmt(g("edge_owner_to_timeline_media") or user.get("media_count") or 0),
                     fullName=user.get("full_name") or username,
                     avatar=_best_pic(user)[0] or "",
                     avatar_w=_best_pic(user)[1],
                     verified=bool(user.get("is_verified")),
                     pk=str(user.get("id") or user.get("pk") or ""),
                     latestPostUrl=latest_post_url(user))

def WEB_HEADERS():
    return {"User-Agent": UA_POOL[1], "X-IG-App-ID": "936619743392459", "X-ASBD-ID": "129477", "X-IG-WWW-Claim": "0",
            "X-Requested-With": "XMLHttpRequest", "Accept": "*/*", "Referer": "https://www.instagram.com/",
            "Origin": "https://www.instagram.com", "Sec-Fetch-Site": "same-origin", "Sec-Fetch-Mode": "cors", "Sec-Fetch-Dest": "empty"}

def APP_HEADERS():
    return {"User-Agent": MOBILE_UA, "X-IG-App-ID": "567067343352427", "X-IG-Capabilities": "3brTvw==",
            "X-IG-Connection-Type": "WIFI", "X-IG-App-Locale": "en_US", "Accept": "*/*"}

PK_CACHE = {}

def remember_pk(username, pk):
    if pk and str(pk).isdigit():
        PK_CACHE[username] = str(pk)
        if len(PK_CACHE) > 5000:
            PK_CACHE.pop(next(iter(PK_CACHE)))

def try_api(username, retry=0):
    if not IG_SESSIONIDS and time.time() < _api_skip_until[0]:
        return None
    walls = 0
    for src, host, hdr in (("api-web", "https://www.instagram.com", WEB_HEADERS), ("api-app", "https://i.instagram.com", APP_HEADERS)):
        if not src_ok(src):
            continue
        try:
            h = hdr()
            h["Referer"] = "https://www.instagram.com/%s/" % username
            res = ig_get(host + "/api/v1/users/web_profile_info/?username=" + urlquote(username), h, 12)
            _note(src, res)
            if res.status_code == 200:
                try:
                    j = res.json()
                except ValueError:
                    j = None
                user = ((j or {}).get("data") or {}).get("user") if isinstance(j, dict) else None
                if user:
                    r = parse_api_user(user, username)
                    remember_pk(username, r.get("pk"))
                    return r
                # Instagram answers a real lookup with "user": null when the account is banned / deleted
                if isinstance(j, dict) and "data" in j and j.get("status", "ok") == "ok" and not j.get("require_login"):
                    log("IG %s: user is null -> account banned / not found" % src)
                    return ig_result(True, username, "api")
                log("IG %s 200 but no user" % src)
            elif res.status_code == 404:
                return ig_result(True, username, "api")
            else:
                if res.status_code in (401, 403) or is_login_redirect(res):
                    walls += 1
                log("IG %s %s - blocked/rate-limited, not a ban" % (src, res.status_code))
        except Exception as e:
            _note(src, "error: %s" % str(e)[:60])
            log("IG %s error: %s" % (src, e))
    if walls == 2:
        if IG_SESSIONIDS and sessions_allowed():
            log("IG_SESSIONID #%d looks expired/invalid." % (_sid_idx[0] + 1))
            if retry < len(IG_SESSIONIDS) - 1 and rotate_sid("expired on check"):
                return try_api(username, retry + 1)
        else:
            _api_skip_until[0] = time.time() + 90
    return None

def try_user_info(pk):
    """Mobile-app endpoint by numeric id — very reliable for the blue tick when a session is set."""
    if not pk or not current_sid() or not sessions_allowed():
        return None
    for src, host, hdr in (("info-app", "https://i.instagram.com", APP_HEADERS), ("info-web", "https://www.instagram.com", WEB_HEADERS)):
        if not src_ok(src):
            continue
        try:
            res = ig_get(host + "/api/v1/users/%s/info/" % pk, hdr(), 12)
            _note(src, res)
            if res.status_code == 200:
                u = res.json().get("user")
                if u:
                    return u
        except Exception as e:
            _note(src, "error: %s" % str(e)[:60])
    return None

def try_topsearch(username):
    """Instagram search: gives the TARGET's verified tick, photo, name and id. Can't prove a ban."""
    if not src_ok("search"):
        return None
    try:
        res = ig_get("https://www.instagram.com/web/search/topsearch/?context=blended&include_reel=false&query=" + urlquote(username),
                     WEB_HEADERS(), 12)
        _note("search", res)
        if res.status_code != 200:
            return None
        for item in res.json().get("users") or []:
            u = item.get("user") or {}
            if (u.get("username") or "").lower() == username:
                remember_pk(username, u.get("pk") or u.get("pk_id"))
                return u
    except Exception as e:
        _note("search", "error: %s" % str(e)[:60])
        log("IG search error: %s" % e)
    return None

HD_PIC = {}

def _pic_w(url):
    """Best guess of a photo's width from its CDN url (s150x150 / s320x320 ...)."""
    m = re.search(r"[/_]s(\d{2,4})x\1", url or "")
    return int(m.group(1)) if m else (320 if url else 0)

def _best_pic(u):
    hd = u.get("hd_profile_pic_url_info")
    if isinstance(hd, dict) and hd.get("url"):
        return hd["url"], int(hd.get("width") or 1080)
    vers = [v for v in (u.get("hd_profile_pic_versions") or []) if isinstance(v, dict) and v.get("url")]
    if vers:
        v = max(vers, key=lambda v: v.get("width") or 0)
        return v["url"], int(v.get("width") or 640)
    for k, w in (("profile_pic_url_hd", 320), ("profile_pic_url", 150)):
        if u.get(k):
            return u[k], max(_pic_w(u[k]) if re.search(r"[/_]s\d+x\d+", u[k]) else 0, w)
    return None, 0

def _set_pic(res, url, w, username=None):
    cur = res.get("avatar_w") or (_pic_w(res.get("avatar")) if res.get("avatar") else 0)
    if url and w > cur:
        res["avatar"], res["avatar_w"] = url, w
        if username and w >= 640:
            HD_PIC[username] = (url, w, time.time())

def _user_info_with_session(pk):
    with use_session():
        return try_user_info(pk)

def hd_photo(res, username, wait=4.5):
    """Make sure a card gets the 1080px photo: cache -> user-info by id (needs a session)."""
    if is_fb(username):
        return res
    try:
        hit = HD_PIC.get(username)
        if hit and time.time() - hit[2] < 6 * 3600:
            _set_pic(res, hit[0], hit[1])
        if (res.get("avatar_w") or _pic_w(res.get("avatar"))) >= 640 or res.get("banned") is not False:
            return res
        pk = res.get("pk") or PK_CACHE.get(username)
        if not pk:
            u = try_topsearch(username)
            pk = u and (u.get("pk") or u.get("pk_id"))
        if pk and current_sid() and SESSION_MODE != "never":
            f = PAR.submit(_user_info_with_session, pk)
            u = f.result(timeout=wait)
            if u:
                _set_pic(res, *_best_pic(u), username=username)
        log("card photo @%s: %spx" % (username, res.get("avatar_w") or _pic_w(res.get("avatar"))))
    except Exception as e:
        log("hd photo @%s: %s" % (username, e))
    return res

def _apply_user(res, u, username):
    if u.get("is_verified") is not None:
        res["verified"] = bool(u["is_verified"])
    _set_pic(res, *_best_pic(u), username=username)
    if u.get("full_name") and res.get("fullName") in (None, "", username):
        res["fullName"] = u["full_name"]
    for src, dst in (("follower_count", "followers"), ("following_count", "following"), ("media_count", "posts")):
        if u.get(src) is not None and (res.get(dst) in ("N/A", None) or re.search(r"[KMB]$", str(res.get(dst)))):
            res[dst] = num_fmt(u[src])
    pk = u.get("pk") or u.get("pk_id") or u.get("id")
    if pk:
        res["pk"] = str(pk)
        remember_pk(username, pk)
    return res

PAR = ThreadPoolExecutor(max_workers=16, thread_name_prefix="ig")

def enrich(res, username, fast=False):
    """Fills in the blue tick / photo / exact counts — extra sources run at the SAME time, 6 s max."""
    if not res or res.get("banned") is not False:
        return res
    if SESSION_MODE != "normal" and not fast and username not in W.get("verify", {}):
        return res                                      # background radar: live/banned is all it needs
    hit = HD_PIC.get(username)
    if hit and time.time() - hit[2] < 6 * 3600:
        _set_pic(res, hit[0], hit[1])
    hd_ok = (res.get("avatar_w") or 0) >= 640
    if res.get("method") == "api" and res.get("avatar") and res.get("verified") is not None and hd_ok:
        return res
    from concurrent.futures import wait
    pk = res.get("pk") or PK_CACHE.get(username)
    futs = {PAR.submit(try_topsearch, username): "search"}
    if pk:
        futs[PAR.submit(try_user_info, pk)] = "info"
    pre = res.pop("_embed", None)
    if res.get("method") != "embed" and not pre:
        futs[PAR.submit(try_embed, username)] = "embed"
    done, _ = wait(futs, timeout=2.5 if fast else 6)      # someone is waiting -> don't hold the card for extras
    got = {futs[f]: f.result() for f in done if not f.exception() and f.result()}
    if pre:
        got["embed"] = pre
    for k in ("search", "info"):
        if got.get(k):
            _apply_user(res, got[k], username)
    if not fast and not pk and res.get("verified") is None and res.get("pk"):      # id learned from search -> one more quick lookup
        info = try_user_info(res["pk"])
        if info:
            _apply_user(res, info, username)
    e = got.get("embed")
    if e:
        if res.get("verified") is None and e.get("verified") is not None:
            res["verified"] = e["verified"]
        if not res.get("avatar") and e.get("avatar"):
            res["avatar"] = e["avatar"]
        if e.get("pk") and not res.get("pk"):
            res["pk"] = e["pk"]
        for k in ("followers", "posts"):                        # exact numbers instead of "685M"
            if e.get(k) not in (None, "N/A") and (res.get(k) in (None, "N/A") or re.search(r"[KMB]$", str(res.get(k)))):
                res[k] = e[k]
    return res

def _target_window(html, username):
    """Text around the TARGET's own JSON — a logged-in page also contains the viewer's account."""
    chunks = []
    for m in re.finditer(r'"username":\s*"%s"' % re.escape(username), html, re.I):
        chunks.append(html[max(0, m.start() - 4000):m.end() + 4000])
    return "\n".join(chunks)

def try_html_once(username, ua, session=True):
    try:
        res = ig_get("https://www.instagram.com/%s/" % username, {
            "User-Agent": ua, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Sec-Fetch-Mode": "navigate"}, 15, session=session)
        _note("html" if session else "html-public", res)
        if res.status_code == 404:
            return ig_result(True, username, "html")
        if res.status_code != 200:
            return None
        html = res.text
        if ("Sorry, this page isn" in html or "this page isn&#39;t available" in html.lower() or "this page isn't available" in html.lower()
                or re.search(r"<title>\s*Page Not Found", html, re.I) or '"pageID":"httpErrorPage"' in html):
            return ig_result(True, username, "html")
        meta = lambda prop: (re.search(r'<meta[^>]+property="%s"[^>]+content="([^"]*)"' % prop, html, re.I) or
                             re.search(r'<meta[^>]+content="([^"]*)"[^>]+property="%s"' % prop, html, re.I))
        og = meta("og:description")
        og_desc = og.group(1).strip() if og else ""
        if len(og_desc) <= 5:
            return None
        win = _target_window(html, username)      # only the target's own data

        def grab(pats):
            for p in pats:
                m = re.search(p, win)
                if m:
                    return m.group(1)
            return None
        fw = grab([r'"edge_followed_by":\s*\{\s*"count":\s*(\d+)', r'"follower_count":\s*(\d+)'])
        fg = grab([r'"edge_follow":\s*\{\s*"count":\s*(\d+)', r'"following_count":\s*(\d+)'])
        ps = grab([r'"edge_owner_to_timeline_media":\s*\{\s*"count":\s*(\d+)', r'"media_count":\s*(\d+)'])
        followers, following, posts = (num_fmt(fw) if fw else "N/A"), (num_fmt(fg) if fg else "N/A"), (num_fmt(ps) if ps else "N/A")
        a = re.search(r"([\d.,]+\s?[KMB]?)\s+Followers", og_desc, re.I)
        b = re.search(r"([\d.,]+\s?[KMB]?)\s+Following", og_desc, re.I)
        c = re.search(r"([\d.,]+\s?[KMB]?)\s+Posts", og_desc, re.I)
        if followers == "N/A" and a:
            followers = a.group(1).replace(" ", "")
        if following == "N/A" and b:
            following = b.group(1).replace(" ", "")
        if posts == "N/A" and c:
            posts = c.group(1).replace(" ", "")
        full_name = username
        ot = meta("og:title")
        tm = ot and re.match(r"^(.*?)\s*\(@", ot.group(1))
        if tm and tm.group(1).strip():
            full_name = _esc_unescape(tm.group(1).strip())
        # og:image is ALWAYS the target's photo (the first "profile_pic_url" may be the logged-in viewer's)
        ogi = meta("og:image") or re.search(r'<meta[^>]+name="twitter:image"[^>]+content="([^"]*)"', html, re.I)
        pkm = (re.search(r'"profilePage_(\d+)"', html) or re.search(r'"profile_id":"?(\d+)', html) or
               re.search(r'instagram://user\?id=(\d+)', html) or re.search(r'"(?:id|pk)":"(\d{3,20})"', win))
        if pkm:
            remember_pk(username, pkm.group(1))
        pic = re.search(r'"profile_pic_url_hd":"(https:[^"]+)"', win)
        avatar = (pic.group(1).replace("\\/", "/").replace("\\u0026", "&") if pic else
                  (_esc_unescape(ogi.group(1)) if ogi else ""))
        vm = grab([r'"is_verified":\s*(true|false)'])
        return ig_result(False, username, "html", followers=followers, following=following, posts=posts,
                         fullName=full_name, avatar=avatar, verified=(vm == "true") if vm else None,
                         pk=PK_CACHE.get(username, ""))
    except Exception as e:
        log("IG html error: %s" % e)
        return None

def _esc_unescape(s):
    import html as _h
    return _h.unescape(s)

def try_html(username):
    for ua, sess in ((PREVIEW_UA, False), (PREVIEW_UA, True), (random.choice(UA_POOL), True)):
        if sess and not sessions_allowed():
            continue
        if not sess and SESSION_MODE != "normal" and getattr(_SESS_OK, "on", False):
            continue                                     # last resort = logged-in only (public was already tried)
        if sess and not current_sid():
            continue
        if not src_ok("html" if sess else "html-public"):
            continue
        r = try_html_once(username, ua, sess)
        if r:
            return r
    return None

def try_embed(username):
    last_resort = SESSION_MODE != "normal" and getattr(_SESS_OK, "on", False)
    for sess in ((True,) if last_resort else (False, True) if sessions_allowed() else (False,)):
        if not src_ok("embed"):
            break
        try:
            res = ig_get("https://www.instagram.com/%s/embed/" % username,
                         {"User-Agent": UA_POOL[1], "Accept": "text/html,application/xhtml+xml,*/*;q=0.8"}, 12, session=sess)
            _note("embed", res)
            if res.status_code != 200:
                continue
            html = res.text.replace('\\"', '"').replace("\\/", "/")
            if not re.search(r'"username"\s*:\s*"%s"' % re.escape(username), html, re.I):
                continue
            win = _target_window(html, username) or html
            m = re.search(r'"followers_count"\s*:\s*(\d+)', win) or re.search(r'"edge_followed_by"\s*:\s*\{\s*"count"\s*:\s*(\d+)', win)
            if not m:
                continue
            pm = re.search(r'(?:"edge_owner_to_timeline_media"\s*:\s*\{\s*"count"|"media_count"|"posts_count")\s*:\s*(\d+)', win)
            nm = re.search(r'"full_name"\s*:\s*"([^"]*)"', win)
            pic = re.search(r'"profile_pic_url(?:_hd)?"\s*:\s*"(https:[^"]+)"', win)
            vm = re.search(r'"is_verified"\s*:\s*(true|false)', win)
            idm = re.search(r'"(?:id|pk)"\s*:\s*"?(\d{3,20})', win)
            if idm:
                remember_pk(username, idm.group(1))
            name = nm.group(1) if nm else ""
            try:
                name = json.loads('"%s"' % name) if name else name
            except Exception:
                pass
            return ig_result(False, username, "embed", followers=num_fmt(m.group(1)),
                             posts=num_fmt(pm.group(1)) if pm else "N/A", fullName=name or username,
                             avatar=pic.group(1).replace("\\u0026", "&") if pic else "",
                             verified=(vm.group(1) == "true") if vm else None, pk=PK_CACHE.get(username, ""))
        except Exception as e:
            _note("embed", "error: %s" % str(e)[:60])
            log("IG embed error: %s" % e)
    return None

SC_ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"

def shortcode_to_id(sc):
    n = 0
    for ch in sc[:11]:
        n = n * 64 + SC_ALPHA.index(ch)
    return n

def post_from_item(it):
    vid = it.get("media_type") == 2 or it.get("product_type") == "clips"
    try:
        thumb = it["image_versions2"]["candidates"][0]["url"]
    except Exception:
        try:
            thumb = it["carousel_media"][0]["image_versions2"]["candidates"][0]["url"]
        except Exception:
            thumb = ""
    u = it.get("user") or it.get("owner") or {}
    cap = it.get("caption") or {}
    views = it.get("play_count") or it.get("ig_play_count") or it.get("view_count") or it.get("video_view_count")
    meta = {"owner": u.get("username", ""), "thumb": thumb,
            "likes": num_fmt(it["like_count"]) if it.get("like_count") is not None else "N/A",
            "comments": num_fmt(it["comment_count"]) if it.get("comment_count") is not None else "N/A",
            "views": num_fmt(views) if views is not None else "N/A",
            "caption": ((cap.get("text") if isinstance(cap, dict) else str(cap or "")) or "")[:500],
            "taken_at": it.get("taken_at") or 0, "duration": it.get("video_duration") or 0}
    return {"url": "https://www.instagram.com/%s/%s/" % ("reel" if vid else "p", it.get("code")),
            "owner": meta["owner"], "thumb": thumb, "meta": meta}

def post_api(post_url):
    """Media-info API: the most reliable way to tell 'live' from 'removed'. None = can't tell."""
    m = re.search(r"/(?:p|reel)/([A-Za-z0-9_-]+)", post_url)
    if not m or not current_sid():
        return None
    try:
        mid = shortcode_to_id(m.group(1))
    except ValueError:
        return None
    for host, ua in (("https://i.instagram.com", MOBILE_UA), ("https://www.instagram.com", None)):
        try:
            h = WEB_HEADERS()
            if ua:
                h["User-Agent"] = ua
            res = ig_get(host + "/api/v1/media/%d/info/" % mid, h, 12)
            body = res.text[:400].lower()
            if res.status_code == 200:
                items = res.json().get("items") or []
                if items:
                    p = post_from_item(items[0])
                    return {"alive": True, "owner": p["owner"], "thumb": p["thumb"], "meta": p["meta"]}
            elif res.status_code in (400, 404) and re.search(r"not found|unavailable|deleted|does not exist|invalid media", body):
                return {"alive": False}
            else:
                log("IG media %s (%s) - can't tell" % (res.status_code, host))
        except Exception as e:
            log("IG media error: %s" % e)
    return None

_MONTHS = {m: i + 1 for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                            "September", "October", "November", "December"])}

def post_html(post_url):
    last = {"alive": None}
    for sess in (False, True):
        if sess and (not current_sid() or not sessions_allowed()):
            break
        try:
            res = ig_get(post_url, {"User-Agent": PREVIEW_UA, "Accept": "text/html,application/xhtml+xml,*/*;q=0.8"}, 15, session=sess)
            _note("post-html", res)
            if res.status_code == 404:
                return {"alive": False}
            if res.status_code != 200:
                continue
            html = res.text
            if "Sorry, this page isn" in html or "Page Not Found" in html:
                return {"alive": False}
            od = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]*)"', html, re.I)
            if not od or len(od.group(1)) <= 5:
                continue
            desc = _esc_unescape(od.group(1))
            oi = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]*)"', html, re.I)
            # "117 likes, 0 comments - davps_dehradun on November 8, 2026: "caption...""
            m = re.match(r'\s*([\d.,]+[KMB]?)\s+likes?,\s*([\d.,]+[KMB]?)\s+comments?\s*-\s*([A-Za-z0-9._]{1,30})\s+on\s+([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})\s*:?\s*(.*)$', desc, re.S)
            meta = {"thumb": _esc_unescape(oi.group(1)) if oi else ""}
            owner = ""
            if m:
                owner = m.group(3)
                meta.update(likes=m.group(1), comments=m.group(2), owner=owner,
                            caption=m.group(7).strip().strip('"').strip("“”")[:500])
                try:
                    import calendar
                    meta["taken_at"] = calendar.timegm((int(m.group(6)), _MONTHS.get(m.group(4), 1), int(m.group(5)), 12, 0, 0))
                except Exception:
                    pass
            else:
                ow = re.search(r"-\s*([A-Za-z0-9._]{1,30})\s+on\s+", desc)
                owner = ow.group(1) if ow else ""
                meta["owner"] = owner
            vc = re.search(r'"(?:video_view_count|play_count)":\s*(\d+)', html)
            if vc:
                meta["views"] = num_fmt(vc.group(1))
            dur = re.search(r'"video_duration":\s*([\d.]+)', html)
            if dur:
                meta["duration"] = float(dur.group(1))
            return {"alive": True, "thumb": meta["thumb"], "owner": owner, "meta": meta}
        except Exception as e:
            _note("post-html", "error: %s" % str(e)[:60])
            log("IG post check error: %s" % e)
    return last

FB_CRAWLER = "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)"

FB_DESKTOP = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

FB_GONE = ("content isn't available", "content isn&#039;t available", "content isn\\u2019t available", "content isn’t available",
           "this page isn't available", "this page isn&#039;t available", "page isn’t available", "the link you followed may be broken",
           "page may have been removed", "this content is no longer available", "page not found")

FB_GENERIC = ("facebook", "log in or sign up", "log into facebook", "facebook – log in or sign up", "error", "content not found")

def fb_cookie():
    c = cfg("FB_COOKIE").strip()
    if c and "=" not in c:
        return ""
    return c

def fb_fetch(url, logged_in=False):
    h = {"User-Agent": FB_DESKTOP if logged_in else FB_CRAWLER, "Accept": "text/html,application/xhtml+xml",
         "Accept-Language": "en-US,en;q=0.9", "Sec-Fetch-Mode": "navigate"}
    if logged_in:
        h["Cookie"] = fb_cookie()
    r = requests.get(url, headers=h, timeout=12, proxies=PROXIES, allow_redirects=True)
    LAST_IG["fb-login" if logged_in else "fb-public"] = (time.strftime("%H:%M:%S"), str(r.status_code))
    return r

def _og(html, prop):
    m = (re.search(r'<meta[^>]+property="%s"[^>]+content="([^"]*)"' % re.escape(prop), html, re.I) or
         re.search(r'<meta[^>]+content="([^"]*)"[^>]+property="%s"' % re.escape(prop), html, re.I))
    return _esc_unescape(m.group(1)) if m else ""

def _fb_count(text, *words):
    for w in words:
        m = re.search(r"([\d][\d,.]*\s?[KkMmBb]?)\s+(?:%s)\b" % w, text or "")
        if m:
            return m.group(1).replace(" ", "").upper()
    return "N/A"

def _fb_page_state(r, want=None):
    """True = gone, False = live, None = can't tell (login wall / block)."""
    html = r.text or ""
    low = html[:400000].lower()
    final = r.url or ""
    if re.search(r"/(login|checkpoint)(\.php|/)", final) and r.status_code != 404:
        return None, html
    title = _og(html, "og:title").strip()
    live = bool(title and title.lower() not in FB_GENERIC and
                (re.search(r'fb://(profile|page|group|post|video)|al:android:url|"userID":"\d|"pageID":"\d|og:url', html, re.I)))
    if not live and re.search(r'"profilePicLarge"|"profile_header_renderer"|"ProfileCometHeader|"__isProfile":"(User|Page)"', html):
        live = True
    if live:
        return False, html
    if r.status_code == 404 or any(g in low for g in FB_GONE):
        return True, html
    return None, html

def _jun(x):
    return (x or "").replace("\\/", "/").replace("\\u0026", "&").replace("\\u0025", "%").replace("\\u003d", "=").replace("&amp;", "&")

def _fb_num(v):
    try:
        return "{:,}".format(int(v))
    except Exception:
        return "N/A"

def fb_pic(html, pid=""):
    """Profile photo: biggest one in the page JSON, then og:image, then the public picture endpoint."""
    for rx in (r'"profilePicLarge":\{"uri":"([^"]+)"', r'"profilePic(?:320|240|160)":\{"uri":"([^"]+)"',
               r'"profile_picture_for_sticky_bar":\{"uri":"([^"]+)"', r'"profilePhoto":\{"url":"([^"]+)"',
               r'"profile_picture":\{"uri":"([^"]+)"'):
        m = re.search(rx, html)
        if m and "rsrc.php" not in m.group(1):
            return _jun(m.group(1))
    og = _og(html, "og:image")
    if og and "rsrc.php" not in og:
        return og
    if pid:
        try:
            r = requests.get("https://graph.facebook.com/%s/picture?width=720&height=720&redirect=false" % pid, timeout=8, proxies=PROXIES)
            u = ((r.json() or {}).get("data") or {})
            if u.get("url") and not u.get("is_silhouette"):
                return u["url"]
        except Exception:
            pass
    return ""

def fb_counts(html, desc):
    """(followers, likes, following) from og:description or the page JSON."""
    txt = desc + " " + _jun(html[:3000000])
    fol = _fb_count(desc, "followers", "follower")
    likes = _fb_count(desc, "likes", "like")
    m = re.search(r'"follower_count":(\d+)', html) or re.search(r'"followers_count":(\d+)', html)
    if fol == "N/A" and m:
        fol = _fb_num(m.group(1))
    m = re.search(r'"global_likers_count":(\d+)', html)
    if likes == "N/A" and m:
        likes = _fb_num(m.group(1))
    if fol == "N/A":
        m = re.search(r'"text":"([\d][\d,.]*\s?[KkMmBb]?) followers"', txt)
        fol = m.group(1).replace(" ", "").upper() if m else "N/A"
    if likes == "N/A":
        m = re.search(r'"text":"([\d][\d,.]*\s?[KkMmBb]?) likes"', txt)
        likes = m.group(1).replace(" ", "").upper() if m else "N/A"
    m = re.search(r'"text":"([\d][\d,.]*\s?[KkMmBb]?) following"', txt)
    following = m.group(1).replace(" ", "").upper() if m else "N/A"
    return fol, likes, following

def fb_profile_once(key, logged_in=False):
    url = fb_url(key)
    try:
        r = fb_fetch(url, logged_in)
    except Exception as e:
        log("FB fetch error: %s" % e)
        return None
    gone, html = _fb_page_state(r)
    if gone is None:
        return None
    if gone:
        return ig_result(True, key, "fb", platform="fb", fullName=fb_name(key))
    tm = re.search(r"<title[^>]*>([^<]+)</title>", html)
    name = re.sub(r"\s*[|\-–]\s*Facebook\s*$", "", _og(html, "og:title") or _esc_unescape(tm.group(1) if tm else "")).strip()
    if not name or name.lower() in FB_GENERIC:
        name = fb_name(key)
    desc = _og(html, "og:description") or _og(html, "description")
    pid = (re.search(r"fb://(?:profile|page)/(?:\?id=)?(\d+)", html) or re.search(r'"(?:userID|pageID|profile_owner)":"?(\d{5,})', html))
    pid = pid.group(1) if pid else (fb_slug(key)[3:] if fb_slug(key).startswith("id.") else "")
    fol, likes, following = fb_counts(html, desc)
    page = bool(re.search(r"fb://page|\blikes\b|global_likers_count|\"delegate_page\"", desc + html[:400000], re.I)) and likes != "N/A"
    return ig_result(False, key, "fb", platform="fb", fullName=name, avatar=fb_pic(html, pid),
                     followers=fol, following=likes if page else following, second="Likes" if page else "Following",
                     posts=_fb_count(desc, "talking about this", "were here"), kind="Page" if page else "Profile",
                     pk=pid, desc=card_text(desc)[:200])

def fb_check_raw(key, rounds=1):
    for rnd in range(rounds):
        if rnd:
            time.sleep(2 + random.random() * 2)
        r = fb_profile_once(key)
        if r is None and fb_cookie():
            r = fb_profile_once(key, True)
        if r is not None:
            if r.get("banned") is True and fb_cookie():                  # double-check "gone" while logged in
                r2 = fb_profile_once(key, True)
                if r2 is not None:
                    return r2
            if r.get("banned") is False and fb_cookie() and (not r.get("avatar") or "N/A" in (r.get("followers"), r.get("following"))):
                r2 = fb_profile_once(key, True)                            # public page was thin -> fill photo / counts while logged in
                if r2 and r2.get("banned") is False:
                    for k_ in ("avatar", "followers", "following", "pk"):
                        if r.get(k_) in (None, "", "N/A") and r2.get(k_) not in (None, "", "N/A"):
                            r[k_] = r2[k_]
                    if r.get("following") == r2.get("following"):
                        r["second"], r["kind"] = r2.get("second"), r2.get("kind") if r.get("kind") != "Page" else "Page"
            return r
    return ig_result(None, key, "blocked", platform="fb", fullName=fb_name(key))

def fb_post_check(url):
    """Same shape as check_post_alive(): {'alive', 'owner', 'thumb', 'meta'}."""
    for logged in ([False, True] if fb_cookie() else [False]):
        try:
            r = fb_fetch(url, logged)
        except Exception as e:
            log("FB post error: %s" % e)
            continue
        gone, html = _fb_page_state(r)
        if gone is None:
            continue
        if gone:
            if not logged and fb_cookie():
                continue                                                   # confirm with the login cookie first
            return {"alive": False}
        title = _og(html, "og:title")
        desc = _og(html, "og:description")
        both = title + " · " + desc
        owner = ""
        om = re.search(r"facebook\.com/([A-Za-z0-9.]{3,60})/(?:posts|videos)/", r.url or url)
        if om and om.group(1).lower() not in FB_RESERVED:
            owner = om.group(1)
        else:
            owner = re.sub(r"\s*[|\-–].*$", "", title).strip()[:40]
        cap = re.sub(r"\s*(?:[·|,]\s*)?[\d][\d,.]*\s?[KkMmBb]?\s+(?:reactions?|likes?|comments?|views?|plays?|shares?)\b\.?", "", desc or title).strip(" ·|,.")
        meta = {"caption": cap or title, "owner": owner, "thumb": _og(html, "og:image"),
                "likes": _fb_count(both, "reactions", "reaction", "likes", "like"),
                "comments": _fb_count(both, "comments", "comment"),
                "views": _fb_count(both, "views", "plays", "view"), "platform": "fb"}
        return {"alive": True, "owner": owner, "thumb": meta["thumb"], "meta": meta}
    return {"alive": None}

def check_post_alive(post_url):
    """{'alive': True/False/None, 'thumb', 'owner'} — None = blocked, can't tell."""
    if "instagram.com" not in post_url:
        return fb_post_check(post_url)
    if SESSION_MODE != "normal":
        r = post_html(post_url)
        if r.get("alive") is not None or SESSION_MODE == "never":
            return r
        with use_session():
            r2 = post_api(post_url)
        return r2 if r2 is not None else r
    r = post_api(post_url)
    if r is not None:
        return r
    return post_html(post_url)

def _race(username, fast=False):
    """Runs the main sources at the same time. Live profile wins as soon as it arrives
    (API answer preferred); 'banned' is only returned if no source sees the profile alive."""
    from concurrent.futures import wait, FIRST_COMPLETED
    allow = getattr(_SESS_OK, "on", False)              # carry "may use a session" into the worker threads

    def go(fn):
        def run():
            _SESS_OK.on = allow
            try:
                return fn(username)
            finally:
                _SESS_OK.on = False
        return PAR.submit(run)
    futs = {go(try_api): 0, go(try_html): 1, go(try_embed): 2}
    best, banned, deadline, grace, side = None, None, time.time() + 22, None, {}
    api_alive = src_ok("api-web") or src_ok("api-app")
    pending_f = set(futs)
    while pending_f and time.time() < deadline:
        tmo = max(0.05, (grace or deadline) - time.time())
        done, pending_f = wait(pending_f, timeout=tmo, return_when=FIRST_COMPLETED)
        for f in done:
            r = None if f.exception() else f.result()
            if not r:
                continue
            if r.get("banned") is False:
                if r.get("method") == "embed":
                    side["embed"] = r
                if r.get("method") == "api":
                    return r
                if best is None or futs[f] < best[0]:
                    best = (futs[f], r)
                    if not api_alive:
                        grace = time.time()                      # API is cooling down — don't wait for it
                    else:
                        grace = grace or time.time() + (0.8 if fast else 1.5)   # give the API a moment for the full profile
            elif r.get("banned") is True:
                banned = r
        if grace and time.time() >= grace:
            break
    if best:
        r = best[1]
        if side.get("embed") and r is not side["embed"]:
            r["_embed"] = side["embed"]                         # reuse — enrich() won't ask the embed page again
        return r
    return banned

def _public_chain(username):
    """No-session mode: one logged-out source at a time, cheapest first; stop at the first clear 'live'.
    'Banned' needs a second source to agree (or be the only one that answered)."""
    banned = None
    for name, fn in (("html-public", lambda: try_html_once(username, PREVIEW_UA, False)),
                     ("api", lambda: try_api(username)),
                     ("embed", lambda: try_embed(username))):
        if name == "html-public" and not src_ok("html-public"):
            continue
        if name == "api" and not (src_ok("api-web") or src_ok("api-app")):
            continue
        if name == "embed" and not src_ok("embed"):
            continue
        try:
            r = fn()
        except Exception as e:
            log("public %s error: %s" % (name, e))
            r = None
        if not r:
            continue
        if r.get("banned") is False:
            return r
        if r.get("banned") is True:
            if banned:
                return banned                           # two sources agree
            banned = r
        time.sleep(IG_GAP)
    return banned

def public_cooling():
    """Seconds until a logged-out source is usable again (0 = ready)."""
    now = time.time()
    waits = [SRC_BAD.get(n, 0) - now for n in ("html-public", "api-web", "api-app", "embed")]
    return 0 if min(waits) <= 0 else int(min(waits))

def check_ig_raw(username, rounds):
    if is_fb(username):
        return fb_check_raw(username, rounds)
    fast = rounds == 1
    if SESSION_MODE != "normal":
        r = try_custom_api(username)
        if r:
            return enrich(r, username, fast)
        for rnd in range(rounds):
            if rnd:
                time.sleep(2 + random.random() * 2)
            r = _public_chain(username)
            if r:
                return enrich(r, username, fast)
            if public_cooling():
                break                                   # Instagram asked us to slow down — don't push
        # last resort: a session — always for a person waiting, at most every 10 min per account for radars
        if SESSION_MODE == "public" and IG_SESSIONIDS and (fast or time.time() - LAST_RESORT.get(username, 0) > 600):
            LAST_RESORT[username] = time.time()
            with use_session():
                r = _race(username, fast)
            if r:
                return enrich(r, username, fast)
        return ig_result(None, username, "blocked")                                    # a person is waiting (background radars use 3 rounds)
    r = try_custom_api(username)
    if r:
        return enrich(r, username, fast)
    for rnd in range(rounds):
        if rnd:
            time.sleep(2 + random.random() * 2)
        r = _race(username, fast)
        if r:
            return enrich(r, username, fast)
    return ig_result(None, username, "blocked")

_sem_all = threading.BoundedSemaphore(IG_CONCURRENCY)

_sem_bg = threading.BoundedSemaphore(max(1, IG_CONCURRENCY - 1))

_inflight, _cache, _if_lock = {}, {}, threading.Lock()

def _run_check(username, low):
    if low:
        _sem_bg.acquire()
    _sem_all.acquire()
    try:
        return check_ig_raw(username, 3 if low else 1)
    finally:
        def rel():
            time.sleep(IG_GAP)
            _sem_all.release()
            if low:
                _sem_bg.release()
        threading.Thread(target=rel, daemon=True).start()

def check_ig(username, low=False, fresh=False):
    if fresh:
        return _run_check(username, low)
    with _if_lock:
        c = _cache.get(username)
        if c and time.time() - c[0] < IG_CACHE:
            return c[1]
        job = _inflight.get(username)
        owner = job is None
        if owner:
            job = {"ev": threading.Event(), "res": None}
            _inflight[username] = job
    if not owner:
        job["ev"].wait(180)
        return job["res"] or ig_result(None, username, "blocked")
    try:
        res = _run_check(username, low)
        job["res"] = res
        if res.get("banned") is not None:
            with _if_lock:
                _cache[username] = (time.time(), res)
                if len(_cache) > 500:
                    _cache.pop(next(iter(_cache)))
        return res
    finally:
        with _if_lock:
            _inflight.pop(username, None)
        job["ev"].set()

STATUS = {
    "active":                {"emoji": "ONLINE",   "label": "Account Active",     "theme": "green", "icon": "check", "sub": "ACCOUNT STATUS"},
    "recovered":             {"emoji": "BACK",     "label": "Account Recovered",  "theme": "green", "icon": "check", "sub": "UNBAN ALERT"},
    "banned":                {"emoji": "DEAD",     "label": "Account Banned",     "theme": "red",   "icon": "cross", "sub": "ACCOUNT STATUS"},
    "watching_unban":        {"emoji": "WATCH",    "label": "Awaiting Unban",     "theme": "amber", "icon": "dot",   "sub": "UNBAN WATCH"},
    "watching_ban":          {"emoji": "TARGET",   "label": "Account Active",     "theme": "green", "icon": "check", "sub": "BAN WATCH"},
    "error":                 {"emoji": "WARN",     "label": "Could Not Check",    "theme": "gray",  "icon": "warn",  "sub": "ACCOUNT STATUS"},
    "verified":              {"emoji": "VERIFIED", "label": "Meta Verified",      "theme": "blue",  "icon": "badge", "sub": "VERIFICATION ALERT"},
    "already_verified":      {"emoji": "VERIFIED", "label": "Already Verified",   "theme": "blue",  "icon": "badge", "sub": "VERIFICATION WATCH"},
    "watching_verification": {"emoji": "WATCH",    "label": "Not Verified Yet",   "theme": "amber", "icon": "dot",   "sub": "VERIFICATION WATCH"},
    "post_active":           {"emoji": "ONLINE",   "label": "Post Active",        "theme": "green", "icon": "check", "sub": "POST STATUS"},
    "post_removed":          {"emoji": "TRASH",    "label": "Post Removed",       "theme": "red",   "icon": "cross", "sub": "POST STATUS"},
}

FONT_DIR = os.path.join(cfg("DATA_DIR") or ".", "fonts")

_SYS = {
    "regular":  ["/usr/share/fonts/opentype/inter/Inter-Regular.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "arial.ttf"],
    "medium":   ["/usr/share/fonts/opentype/inter/Inter-Medium.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "arial.ttf"],
    "semibold": ["/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "arialbd.ttf"],
    "bold":     ["/usr/share/fonts/opentype/inter/Inter-Bold.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", "arialbd.ttf"],
    "black":    ["/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "arialbd.ttf"],
}

_FONT_CACHE = {}

def font(size, weight="regular"):
    key = (size, weight)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    f = None
    for p in [os.path.join(FONT_DIR, "Inter-%s.ttf" % weight)] + _SYS.get(weight, _SYS["regular"]):
        try:
            f = ImageFont.truetype(p, size)
            break
        except Exception:
            continue
    if f is None:
        try:
            f = ImageFont.load_default(size=size)
        except Exception:
            f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f

_IMG_CACHE = {}

def download_image(url):
    if url.startswith("data:"):
        return base64.b64decode(url.split(",", 1)[1])
    hit = _IMG_CACHE.get(url)
    if hit:
        return hit
    r = requests.get(url, timeout=6, proxies=PROXIES, headers={
        "User-Agent": UA_POOL[3], "Accept": "image/avif,image/webp,image/*,*/*;q=0.8",
        "Referer": "https://www.facebook.com/" if re.search(r"fbcdn|facebook|fbsbx", url) else "https://www.instagram.com/"})
    r.raise_for_status()
    _IMG_CACHE[url] = r.content                              # same photo for Telegram card, Discord card, rescans
    if len(_IMG_CACHE) > 40:
        _IMG_CACHE.pop(next(iter(_IMG_CACHE)))
    return r.content

_EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\U0001F900-\U0001F9FF☀-➿⬀-⯿←-⇿︎️‍⃣"
                       "\U000E0000-\U000E007F〰〽㊗㊙]")

def card_text(s):
    """Strips emoji (Pillow can't draw colour emoji) and squashes whitespace."""
    return re.sub(r"\s+", " ", _EMOJI_RE.sub("", str(s or ""))).strip()

def compact_num(v):
    s = str(v if v is not None else "N/A").strip()
    if not re.fullmatch(r"[\d,]+", s):
        return s
    n = int(s.replace(",", ""))
    if n >= 1000000000:
        return ("%.1fB" % (n / 1e9)).replace(".0B", "B")
    if n >= 1000000:
        return ("%.1fM" % (n / 1e6)).replace(".0M", "M")
    if n >= 100000:
        return ("%.1fK" % (n / 1e3)).replace(".0K", "K")
    return "{:,}".format(n)

def tz_now(ts=None):
    """Formatted time in the configured zone (TIMEZONE like '+05:30 IST')."""
    raw = (cfg("TIMEZONE") or "+05:00 PKT").strip()
    m = re.match(r"([+-])(\d{1,2}):?(\d{2})\s*(.*)", raw)
    off, label = (0, "UTC")
    if m:
        off = (int(m.group(2)) * 3600 + int(m.group(3)) * 60) * (1 if m.group(1) == "+" else -1)
        label = m.group(4) or "UTC%s" % raw.split()[0]
    t = time.gmtime((ts or time.time()) + off)
    return time.strftime("%d %b %Y · %H:%M:%S", t) + " " + label

def tz_date(ts):
    raw = (cfg("TIMEZONE") or "+05:00 PKT").strip()
    m = re.match(r"([+-])(\d{1,2}):?(\d{2})", raw)
    off = ((int(m.group(2)) * 3600 + int(m.group(3)) * 60) * (1 if m.group(1) == "+" else -1)) if m else 0
    return time.strftime("%d %b %Y", time.gmtime(ts + off))

def make_ticket(*parts):
    import zlib
    n = zlib.crc32("|".join(map(str, parts)).encode()) & 0xFFFFFF
    a = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    s = ""
    for _ in range(5):
        s += a[n % len(a)]
        n //= len(a)
    return "#FS-" + s

def short_dur(sec):
    sec = int(max(0, sec))
    d, h, m = sec // 86400, (sec % 86400) // 3600, (sec % 3600) // 60
    if d:
        return "%dd %dh" % (d, h)
    if h:
        return "%dh %dm" % (h, m)
    return "%dm" % m

def _fit(d, text, f, max_w):
    if d.textlength(text, font=f) <= max_w:
        return text
    while len(text) > 1 and d.textlength(text + "…", font=f) > max_w:
        text = text[:-1]
    return text.rstrip() + "…"

def _spaced(d, xy, text, f, fill, spacing):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill, anchor="lm")
        x += d.textlength(ch, font=f) + spacing
    return x

def _badge(d, cx, cy, r, fill="#0095f6"):
    pts = []
    for i in range(121):
        a = i / 120.0 * math.pi * 2
        rad = r * (0.92 + 0.08 * math.cos(a * 8))
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    d.polygon(pts, fill=fill)
    d.line([(cx - r * .40, cy + r * .02), (cx - r * .11, cy + r * .32), (cx + r * .44, cy - r * .28)],
           fill="#ffffff", width=max(2, int(r * .17)), joint="curve")

RADAR_HEAD = {   # headline + stamp per card type
    "active": ("Account is Live", "LIVE"), "recovered": ("Account Recovered", "RECOVERED"),
    "banned": ("Account Banned", "BANNED"), "watching_unban": ("Unban Radar On", "WATCHING"),
    "watching_ban": ("Ban Radar On", "WATCHING"), "error": ("Status Unclear", "UNCLEAR"),
    "verified": ("Meta Verified", "VERIFIED"), "already_verified": ("Already Verified", "VERIFIED"),
    "watching_verification": ("Tick Radar On", "WATCHING"), "post_active": ("Post is Live", "LIVE"),
    "post_removed": ("Post Removed", "REMOVED"),
}

def _radar_sub(sub):
    return (sub or "").replace("WATCH", "RADAR").replace("ACCOUNT STATUS", "ACCOUNT SCAN").replace(" STATUS", " SCAN")

OBS_ACC = {"green": (52, 211, 153), "red": (244, 63, 94), "amber": (251, 176, 60), "blue": (96, 165, 250),
           "cyan": (45, 212, 191), "purple": (139, 132, 250), "gray": (161, 161, 170)}

def _smooth(lo, hi):
    """0..255 ramp -> smoothstep curve between lo and hi (0..1)."""
    def f(v):
        t = min(1.0, max(0.0, (v / 255.0 - lo) / (hi - lo)))
        return int(255 * t * t * (3 - 2 * t))
    return f

OUT_K = 0.8

RENDER_SEM = threading.Semaphore(1)

def render_card_raw(username, data, typ, ctx=None):
    with RENDER_SEM:
        try:
            return _render_card_raw(username, data, typ, ctx)
        finally:
            gc.collect()

def _render_card_raw(username, data, typ, ctx=None):
    """FacxSuite Obsidian card: dark editorial layout, photo bleeding in from the right."""
    if Image is None:
        raise RuntimeError("Pillow not installed")
    from PIL import ImageFilter, ImageOps, ImageEnhance
    ctx = ctx or {}
    st = STATUS.get(typ, STATUS["active"])
    acc = OBS_ACC.get(st["theme"], OBS_ACC["green"])
    if typ.startswith("watching"):
        acc = OBS_ACC["purple"]
    post = ctx.get("kind") == "post"
    gone = typ in ("banned", "post_removed")
    head = ctx.get("label") or RADAR_HEAD.get(typ, ("Account Scan",))[0]
    W, H, Z = 1600, 900, 2

    def Q(v):
        return int(round(v * Z))

    def F(sz, w="medium"):
        return font(Q(sz), w)

    # ── photo (full resolution, not the square thumb) ──
    photo = None
    src = ctx.get("photo") or data.get("avatar")
    if src:
        try:
            raw = src if isinstance(src, (bytes, bytearray)) else download_image(src)
            photo = Image.open(io.BytesIO(raw)).convert("RGB")
            src_px = min(photo.size)                               # < 640 -> never stretch it full-bleed
            if gone:
                photo = ImageOps.grayscale(photo).convert("RGB")
        except Exception as e:
            log("photo load failed: %s" % e)

    img = Image.new("RGB", (Q(W), Q(H)), (9, 9, 12))
    # ambient light: blurred photo colours + accent bloom
    amb = Image.new("RGBA", (W // 10, H // 10), (0, 0, 0, 0))
    if photo:
        p = ImageOps.fit(photo, amb.size).convert("RGBA")
        p.putalpha(64)
        amb.alpha_composite(p)
    ad = ImageDraw.Draw(amb, "RGBA")
    ad.ellipse([-34, -44, 70, 50], fill=acc + (74,))
    ad.ellipse([50, 52, 150, 124], fill=acc + (30,))
    amb = amb.filter(ImageFilter.GaussianBlur(15)).resize(img.size, Image.BICUBIC)
    img.paste(amb.convert("RGB"), (0, 0), amb.split()[3])

    # right side: full-bleed photo with a smooth fade into the dark
    PX = 860
    pw, ph_ = Q(W - PX), Q(H)
    portrait = None
    tall = bool(photo and post and photo.height > photo.width * 1.25)        # stories / vertical reels
    if photo and (src_px < 640 or tall):
        # small photo: soft-focus backdrop + a sharp portrait at (near) its real size
        from PIL import ImageChops
        bk = ImageOps.fit(photo, (pw // 16, ph_ // 16), Image.BILINEAR).filter(ImageFilter.GaussianBlur(3))
        bk = ImageEnhance.Brightness(bk.resize((pw, ph_), Image.BICUBIC)).enhance(0.55)
        ramp = Image.linear_gradient("L").rotate(90, expand=True).resize((pw, ph_))
        img.paste(bk, (Q(PX), 0), ramp.point(_smooth(0.0, 0.7)).point(lambda v: v * 200 // 255))
        side = min(380, max(200, int(src_px / OUT_K)))             # never shown bigger than the real photo
        bw = bh = side
        if tall:                                                   # 9:16 frame, as tall as the card allows
            bh = min(560, max(360, int(photo.height / OUT_K)))
            bw = int(bh * photo.width / photo.height)
        cxp, cyp = W - 330, 400
        gl = Image.new("L", img.size, 0)
        ImageDraw.Draw(gl).ellipse([Q(cxp - bw / 2 - 30), Q(cyp - bh / 2 - 30), Q(cxp + bw / 2 + 30), Q(cyp + bh / 2 + 30)], fill=150)
        img.paste(acc, (0, 0) + img.size, gl.filter(ImageFilter.GaussianBlur(Q(40))))
        dd = ImageDraw.Draw(img, "RGBA")
        r0, r1 = side / 2 + 14, side / 2 + 5
        if post:                                                   # posts: rounded frame (square, or tall for stories)
            rad = min(bw, bh) / 7
            dd.rounded_rectangle([Q(cxp - bw / 2 - 14), Q(cyp - bh / 2 - 14), Q(cxp + bw / 2 + 14), Q(cyp + bh / 2 + 14)], radius=Q(rad + 14), outline=acc + (230,), width=Q(3))
            dd.rounded_rectangle([Q(cxp - bw / 2 - 5), Q(cyp - bh / 2 - 5), Q(cxp + bw / 2 + 5), Q(cyp + bh / 2 + 5)], radius=Q(rad + 5), fill=(9, 9, 12))
        else:
            dd.ellipse([Q(cxp - r0), Q(cyp - r0), Q(cxp + r0), Q(cyp + r0)], outline=acc + (230,), width=Q(3))
            dd.ellipse([Q(cxp - r1), Q(cyp - r1), Q(cxp + r1), Q(cyp + r1)], fill=(9, 9, 12))
        portrait = (cxp, cyp, bw, bh)                               # pasted after the final resize: 1 resample only
    elif photo:
        ph = ImageOps.fit(photo, (pw, ph_), Image.LANCZOS, centering=(0.5, 0.38))
        ph = ImageEnhance.Brightness(ImageEnhance.Contrast(ph).enhance(1.04)).enhance(0.86)
        ramp = Image.linear_gradient("L").rotate(90, expand=True).resize((pw, ph_))
        mx = ramp.point(_smooth(0.0, 0.55))                         # fade in from the left edge
        my = Image.linear_gradient("L").resize((pw, ph_)).point(lambda v: int(255 - _smooth(0.55, 1.0)(v) * 0.85))
        from PIL import ImageChops
        img.paste(ph, (Q(PX), 0), ImageChops.multiply(mx, my.convert("L")))
    else:
        mono = Image.new("L", img.size, 0)                         # faint monogram when there is no photo
        ImageDraw.Draw(mono).text((Q(W - 270), Q(440)), (card_text(data.get("fullName") or username) or "?")[:1].upper(),
                                  font=F(520, "black"), fill=255, anchor="mm")
        img.paste(acc, (0, 0) + img.size, mono.point(lambda v: v * 16 // 255))

    # film grain on the background only (text stays crisp)
    g = Image.effect_noise((Q(W) // 2, Q(H) // 2), 46).resize(img.size, Image.NEAREST).convert("RGB")
    img = Image.blend(img, g, 0.03)

    d = ImageDraw.Draw(img, "RGBA")
    X = 96

    def caps(xy, text, sz, fill, track=3, w="semibold", right=False):
        fn = F(sz, w)
        tw = sum(d.textlength(c, font=fn) for c in text) + Q(track) * (len(text) - 1)
        x, y = xy
        if right:
            x -= tw
        _spaced(d, (x, y), text, fn, fill, Q(track))
        return tw

    # header: brand + alert type
    d.ellipse([Q(X), Q(66), Q(X + 13), Q(79)], fill=acc)
    caps((Q(X + 28), Q(67)), card_text(BRAND).upper()[:18], 19, (255, 255, 255, 235), 5, "bold")
    fbk = is_fb(username) or ctx.get("platform") == "fb"
    hdr = _radar_sub(ctx.get("sub") or st["sub"]).upper()
    if fbk and "FACEBOOK" not in hdr:
        hdr = "FACEBOOK · " + hdr
    caps((Q(W - X), Q(67)), hdr, 17, (255, 255, 255, 125), 4, "semibold", right=True)

    # status pill with glowing dot
    sy = 226
    lab = card_text(head).upper()
    lw = sum(d.textlength(c, font=F(17, "bold")) for c in lab) + Q(3) * (len(lab) - 1)
    d.rounded_rectangle([Q(X), Q(sy - 23), Q(X + 70) + lw - Q(16), Q(sy + 23)], radius=Q(23),
                        fill=acc + (34,), outline=acc + (120,), width=Q(1.5))
    gl = Image.new("L", img.size, 0)
    ImageDraw.Draw(gl).ellipse([Q(X + 14), Q(sy - 12), Q(X + 38), Q(sy + 12)], fill=210)
    img.paste(acc, (0, 0) + img.size, gl.filter(ImageFilter.GaussianBlur(Q(7))))
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([Q(X + 20), Q(sy - 6), Q(X + 32), Q(sy + 6)], fill=acc)
    caps((Q(X + 46), Q(sy - 2)), lab, 17, acc + (255,), 3, "bold")

    # name / title
    tick = (typ in ("verified", "already_verified") or data.get("verified") is True) and not post
    name = card_text(ctx.get("title") if post else (data.get("fullName") or username)) or username
    if fbk and not post and name == username:
        name = fb_name(username)
    maxw = Q(PX - X - 40)
    sz = 92
    while d.textlength(name, font=F(sz, "bold")) > maxw - (Q(56) if tick else 0) and sz > 50:
        sz -= 4
    name = _fit(d, name, F(sz, "bold"), maxw - (Q(56) if tick else 0))
    d.text((Q(X - 4), Q(352)), name, font=F(sz, "bold"), fill=(255, 255, 255), anchor="ls")
    if tick:
        _badge(d, Q(X) + d.textlength(name, font=F(sz, "bold")) + Q(30), Q(352 - sz * 0.36), Q(20))

    # crisp mini avatar + handle
    hy = 404
    hx = X
    if photo:
        s = Q(46)
        av = ImageOps.fit(photo, (s, s), Image.LANCZOS)
        m = Image.new("L", (s, s), 0)
        (ImageDraw.Draw(m).rounded_rectangle([0, 0, s - 1, s - 1], radius=Q(12), fill=255) if post
         else ImageDraw.Draw(m).ellipse([0, 0, s - 1, s - 1], fill=255))
        d.ellipse([Q(hx - 3), Q(hy - 26), Q(hx + 49), Q(hy + 26)], outline=acc + (200,), width=Q(2)) if not post else None
        img.paste(av, (Q(hx), Q(hy - 23)), m)
        d = ImageDraw.Draw(img, "RGBA")
        hx += 66
    if post:
        au = ctx.get("author") or username
        hnd = au if (fbk and " " in au) else "@" + au
    else:
        hnd = ("facebook.com/" + fb_slug(username).replace("id.", "profile.php?id=")) if fbk else "@" + username
    d.text((Q(hx), Q(hy)), _fit(d, hnd, F(32, "regular"), maxw - Q(hx - X)), font=F(32, "regular"), fill=(255, 255, 255, 150), anchor="lm")
    if post:
        cap = card_text(ctx.get("caption") or "")
        if cap:
            d.text((Q(X), Q(470)), _fit(d, cap, F(22, "regular"), maxw), font=F(22, "regular"), fill=(255, 255, 255, 100), anchor="ls")
        if ctx.get("code"):
            caps((Q(W - X), Q(102)), ctx["code"], 14, (255, 255, 255, 80), 2, "medium", right=True)

    # stats
    stats = ctx.get("stats") or ([(data.get("followers"), "Followers"), (data.get("following"), data.get("second") or "Likes"), (data.get("kind") or "Profile", "Type")]
                                 if fbk else [(data.get("posts"), "Posts"), (data.get("followers"), "Followers"), (data.get("following"), "Following")])
    yy, x = 594, X
    for i, (v, l) in enumerate(stats):
        num = compact_num(v)
        if i:
            d.line([(Q(x - 44), Q(yy - 60)), (Q(x - 44), Q(yy + 16))], fill=(255, 255, 255, 34), width=Q(1))
        d.text((Q(x), Q(yy)), num, font=F(64, "semibold"), fill=(255, 255, 255), anchor="ls")
        caps((Q(x), Q(yy + 22)), str(l).upper(), 14, (255, 255, 255, 115), 3, "semibold")
        x += max(d.textlength(num, font=F(64, "semibold")) / Z, 120) + 88

    # footer meta
    fy = 742
    d.line([(Q(X), Q(fy)), (Q(W - X), Q(fy))], fill=(255, 255, 255, 30), width=Q(1))
    meta = []
    if ctx.get("since"):
        meta.append(("MONITORING", short_dur(time.time() - ctx["since"]), True))
    elif ctx.get("tat"):
        meta.append(("TURNAROUND", ctx["tat"], True))
    elif ctx.get("took"):
        t = ctx["took"]
        meta.append(("WATCHED", t.split("·", 1)[1].strip(), True) if t.startswith("Watched") else ("RESULT", t, True))
    if ctx.get("by"):
        meta.append(("REQUESTED BY", card_text(ctx["by"]), False))
    ref = (ctx.get("ticket") or make_ticket(username, typ)).replace("#", "")
    meta += [("REFERENCE", ref, False), ("TIMESTAMP", tz_now(), False)]
    meta = meta[-4:] if len(meta) > 4 else meta
    colw = (W - 2 * X) / 4.0
    for i, (k, v, hi) in enumerate(meta):
        mx = X + colw * i
        caps((Q(mx), Q(fy + 34)), k, 13, (255, 255, 255, 105), 3, "semibold")
        lim = (W - X - mx) if i == len(meta) - 1 else colw - 24
        d.text((Q(mx), Q(fy + 96)), _fit(d, v, F(25, "medium"), Q(lim)), font=F(25, "medium"),
               fill=acc if hi else (255, 255, 255, 230), anchor="ls")

    # downscale straight to Telegram's own size (1280 px) so Telegram never resizes it again
    OW, OH = int(W * OUT_K), int(H * OUT_K)
    out = img.resize((OW, OH), Image.LANCZOS)
    if portrait:
        cxp, cyp, bw, bh = portrait
        nw, nh = int(round(bw * OUT_K)), int(round(bh * OUT_K))
        por = ImageOps.fit(photo, (nw, nh), Image.LANCZOS)
        if nw > photo.width:
            por = por.filter(ImageFilter.UnsharpMask(radius=1.0, percent=50, threshold=1))
        m = Image.new("L", (nw * 4, nh * 4), 0)
        (ImageDraw.Draw(m).rounded_rectangle([0, 0, nw * 4 - 1, nh * 4 - 1], radius=min(nw, nh) * 4 // 7, fill=255) if post
         else ImageDraw.Draw(m).ellipse([0, 0, nw * 4 - 1, nh * 4 - 1], fill=255))
        out.paste(por, (int(round(cxp * OUT_K - nw / 2)), int(round(cyp * OUT_K - nh / 2))), m.resize((nw, nh), Image.LANCZOS))
    W, H = OW, OH
    ImageDraw.Draw(out, "RGBA").rounded_rectangle([0, 0, W - 1, H - 1], radius=32, outline=(255, 255, 255, 24), width=2)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, H - 1], radius=32, fill=255)
    bg = Image.new("RGB", (W, H), (0, 0, 0))
    bg.paste(out, (0, 0), mask)
    buf = io.BytesIO()
    bg.save(buf, "JPEG", quality=95, subsampling=0, optimize=True)
    return buf.getvalue()

def post_ctx(url, meta, typ, chat_id=None, since=None, watched=None):
    meta = meta or {}
    kind = "Reel" if "/reel/" in url else "Post"
    code = post_code(url)
    fbp = "instagram.com" not in url
    raw = (meta.get("caption") or "").strip()
    cap = card_text(raw)
    title = ""
    for seg in re.split(r"(?:%s)+|\n|(?<=[.!?])\s" % _EMOJI_RE.pattern, raw):
        seg = card_text(seg)
        if len(seg) >= 3:
            title = seg[:60]
            break
    if title and cap.startswith(title):
        cap = cap[len(title):].strip(" -–—:|")
    title = title or "%s by @%s" % (kind, meta.get("owner") or "unknown")
    right = []
    if meta.get("taken_at"):
        right.append("Posted " + tz_date(meta["taken_at"]))
    if meta.get("duration"):
        dsec = int(float(meta["duration"]))
        right.append("Duration %d:%02d" % (dsec // 60, dsec % 60))
    ctx = {"kind": "post", "sub": ("FACEBOOK " if fbp else "") + kind.upper() + " STATUS", "platform": "fb" if fbp else "ig", "label": kind + (" Removed" if typ == "post_removed" else " Active"),
           "title": title, "author": meta.get("owner") or "unknown", "code": code, "caption": cap,
           "stats": [(meta.get("likes", "N/A"), "LIKES"), (meta.get("comments", "N/A"), "COMMENTS"), (meta.get("views", "N/A"), "VIEWS")],
           "footer_right": " · ".join(right) or "Powered by " + BRAND,
           "ticket": make_ticket(code, chat_id or ""), "by_label": "Watch"}
    if chat_id is not None:
        ctx["by"] = who_set(chat_id)
    if since:
        ctx["since"] = since
    if watched:
        ctx["took"] = "Watched · " + watched
    return ctx

def mask(v):
    v = str(v or "")
    if not v:
        return ""
    return v[:6] + "••••" + v[-4:] if len(v) > 14 else "••••••"

def mask_sid(sid):
    acct = urllib_unquote(sid).split(":")[0]
    return "acct %s · %s" % (acct if acct.isdigit() else "?", mask(sid))

def urllib_unquote(s):
    from urllib.parse import unquote
    return unquote(s)

def thumb_b64(src):
    """Small JPEG copy of the post picture, kept so the 'removed' card still has it after Instagram deletes it."""
    try:
        raw = download_image(src)
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        im.thumbnail((420, 760) if im.height > im.width * 1.25 else (420, 420))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=82)
        return base64.b64encode(buf.getvalue()).decode()
    except Exception as e:
        log("thumb save failed: %s" % e)
        return ""

STORY_RE = re.compile(r"instagram\.com/stories/([A-Za-z0-9._]{1,30})/(\d{6,25})", re.I)

def clean_story_url(text):
    m = STORY_RE.search(str(text or ""))
    return (m.group(1).lower(), m.group(2)) if m else None

def story_url(user, pk):
    return "https://www.instagram.com/stories/%s/%s/" % (user, pk)

def ig_user_pk(username):
    pk = PK_CACHE.get(username)
    if pk:
        return str(pk)
    r = check_ig(username)
    if r.get("pk"):
        return str(r["pk"])
    u = try_topsearch(username)
    return str(u.get("pk") or u.get("pk_id")) if u and (u.get("pk") or u.get("pk_id")) else ""

def fetch_stories(user_pk):
    """List of story items (may be empty), or None if Instagram didn't answer."""
    if not user_pk or not current_sid():
        return None
    for host, hdr in (("https://i.instagram.com", APP_HEADERS), ("https://www.instagram.com", WEB_HEADERS)):
        try:
            with use_session():
                res = ig_get(host + "/api/v1/feed/reels_media/?reel_ids=%s" % user_pk, hdr(), 12)
            _note("stories", res)
            if res.status_code != 200:
                continue
            j = res.json()
            reel = (j.get("reels") or {}).get(str(user_pk)) or next(iter(j.get("reels_media") or []), None) or {}
            return list(reel.get("items") or [])
        except Exception as e:
            _note("stories", "error: %s" % str(e)[:60])
    return None

def story_media_alive(story_pk):
    """Second opinion by media id: True / False / None."""
    try:
        with use_session():
            res = ig_get("https://i.instagram.com/api/v1/media/%s/info/" % story_pk, APP_HEADERS(), 12)
        _note("story-media", res)
        if res.status_code == 200 and (res.json().get("items") or []):
            return True
        if res.status_code in (400, 404) and re.search(r"not found|unavailable|does not exist", res.text, re.I):
            return False
    except Exception as e:
        _note("story-media", "error: %s" % str(e)[:60])
    return None

def story_meta(item, user, user_pk):
    taken = int(item.get("taken_at") or time.time())
    cands = ((item.get("image_versions2") or {}).get("candidates") or [])
    best = max(cands, key=lambda c: c.get("width") or 0) if cands else {}
    return {"story_pk": str(item.get("pk") or str(item.get("id", "")).split("_")[0]), "user_pk": str(user_pk), "owner": user,
            "taken": taken, "expires": int(item.get("expiring_at") or taken + 86400), "thumb": best.get("url", ""),
            "kind": "Video" if item.get("media_type") == 2 else "Photo",
            "duration": int(float(item.get("video_duration") or 0))}

# ═══════════════════════════════════════════════════════════════════════
#  SETTINGS
# ═══════════════════════════════════════════════════════════════════════
def apply_settings():
    global BRAND, BOT_NAME, OWNER_IDS, CHECK_INTERVAL, IG_GAP, IG_CACHE, PROXY_URL, PROXIES, SESSION_MODE, BUTTON_STYLES
    global IG_API_URL, IG_API_KEY, IG_API_KEY_HEADER, IG_API_HOST
    BRAND = BOT_NAME = cfg("BRAND") or "FacxSuite"
    OWNER_IDS = [x.strip() for x in (os.environ.get("OWNER_IDS") or CONFIG["OWNER_IDS"]).split(",") if x.strip()]
    CHECK_INTERVAL = min(120, max(30, cfg_int("CHECK_INTERVAL", 40000) / 1000.0))
    IG_GAP = cfg_int("IG_GAP", 500) / 1000.0
    IG_CACHE = cfg_int("IG_CACHE_MS", 10000) / 1000.0
    PROXY_URL = cfg("PROXY_URL").strip()
    PROXIES = {"http": PROXY_URL, "https": PROXY_URL} if PROXY_URL else None
    SESSION_MODE = cfg("SESSION_MODE") if cfg("SESSION_MODE") in ("public", "never", "normal") else "public"
    BUTTON_STYLES = cfg("BUTTON_STYLES") != "0"
    IG_API_URL, IG_API_KEY = cfg("IG_API_URL").strip(), cfg("IG_API_KEY").strip()
    IG_API_KEY_HEADER, IG_API_HOST = (cfg("IG_API_KEY_HEADER") or "x-rapidapi-key").strip(), cfg("IG_API_HOST").strip()
    if isinstance(S.get("IG_SESSIONIDS"), list):
        sids = [x for x in S["IG_SESSIONIDS"] if x]
    else:
        sids = [x.strip() for x in cfg("IG_SESSIONID").split(",") if x.strip()]
        sids += [cfg("IG_SESSIONID_%d" % i).strip() for i in range(2, 10) if cfg("IG_SESSIONID_%d" % i).strip()]
    IG_SESSIONIDS[:] = sids
    SRC_BAD.clear()
    if _sid_idx[0] >= len(IG_SESSIONIDS):
        _sid_idx[0] = 0
    refresh_plans()


def set_s(key, val):
    with LOCK:
        if val is None:
            S.pop(key, None)
        else:
            S[key] = val
    apply_settings()
    save_soon()


# ═══════════════════════════════════════════════════════════════════════
#  STORAGE  ·  local file + pinned auto-backup in your DM (survives Render restarts)
# ═══════════════════════════════════════════════════════════════════════
# W[type][key] = {"chats": {chat_id: {"by": user_id, "name": "@name", "since": ts}}, "info": {}, "meta": {},
#                 "thumb_b64": "", "unknown": bool, "next": ts, "busy": bool}
W = {"ban": {}, "post": {}, "story": {}, "unban": {}}
STATS = {"bans": 0, "unbans": 0, "posts": 0, "stories": 0, "checks": 0}
_dirty = threading.Event()
CLOUD = {"pending": None, "last": 0.0, "msg": None, "hash": "", "lock": threading.Lock()}


def snapshot():
    with LOCK:
        return {"settings": S, "stats": STATS, "saved_at": time.time(), "names": DB["names"], "subs": SUBS, "users": USERS, "dest": DEST, "pending_pay": PENDING, "paid": PAID, "wreq": WREQ,
                "watches": {t: {k: {x: v for x, v in e.items() if x not in ("busy", "next")} for k, e in m.items()} for t, m in W.items()}}


def write_db():
    blob = json.dumps(snapshot(), ensure_ascii=False)
    try:
        os.makedirs(os.path.dirname(DATA_FILE) or ".", exist_ok=True)
        tmp = DATA_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(blob)
        os.replace(tmp, DATA_FILE)
    except Exception as e:
        log("Could not save: %s" % e)
    CLOUD["pending"] = blob
    return blob


def save_soon():
    _dirty.set()


def saver_loop():
    while True:
        _dirty.wait()
        time.sleep(1)
        _dirty.clear()
        write_db()


def restore(saved):
    with LOCK:
        S.clear()
        S.update(saved.get("settings") or {})
        STATS.update(saved.get("stats") or {})
        DB["names"].update(saved.get("names") or {})
        SUBS.clear(); SUBS.update(saved.get("subs") or {})
        USERS.clear(); USERS.update(saved.get("users") or {})
        DEST.clear(); DEST.update(saved.get("dest") or {})
        PENDING.clear(); PENDING.update(saved.get("pending_pay") or {})
        PAID.clear(); PAID.update(saved.get("paid") or {})
        WREQ.clear(); WREQ.update(saved.get("wreq") or {})
        for t, m in (saved.get("watches") or {}).items():
            if t in W:
                W[t].clear()
                for k, e in m.items():
                    if e.get("chats"):
                        e["busy"], e["next"] = False, time.time() + random.random() * 40
                        W[t][k] = e
    apply_settings()


def cloud_upload(blob):
    if not OWNER_IDS or not blob:
        return
    h = hashlib.md5(blob.encode("utf-8")).hexdigest()
    with CLOUD["lock"]:
        if h == CLOUD["hash"]:
            return
        cap = "🗄 %s auto-backup · %s\nKeep this pinned — the bot restores from it after every restart." % (BRAND, tz_now())
        files = {"document": ("facxsuite_data.json", blob.encode("utf-8"), "application/json")}
        try:
            if not CLOUD["msg"]:
                raise TgError("none")
            tg("editMessageMedia", files=files, chat_id=OWNER_IDS[0], message_id=CLOUD["msg"],
               media={"type": "document", "media": "attach://document", "caption": cap})
        except Exception:
            try:
                m = tg("sendDocument", files=files, chat_id=OWNER_IDS[0], caption=cap, disable_notification=True)
                CLOUD["msg"] = m["message_id"]
                safe(tg, "pinChatMessage", chat_id=OWNER_IDS[0], message_id=m["message_id"], disable_notification=True)
            except Exception as e:
                log("Backup failed: %s" % e)
                return
        CLOUD["hash"], CLOUD["last"] = h, time.time()


def cloud_loop():
    while True:
        time.sleep(5)
        blob = CLOUD.get("pending")
        if blob and time.time() - CLOUD["last"] >= 30:
            CLOUD["pending"] = None
            cloud_upload(blob)


def cloud_load():
    if not OWNER_IDS:
        return None
    try:
        pm = (tg("getChat", chat_id=OWNER_IDS[0]) or {}).get("pinned_message") or {}
        doc = pm.get("document") or {}
        if not str(doc.get("file_name", "")).startswith("facxsuite_data"):
            return None
        f = tg("getFile", file_id=doc["file_id"])
        raw = requests.get("https://api.telegram.org/file/bot%s/%s" % (TOKEN, f["file_path"]), timeout=30).content
        CLOUD["msg"] = pm["message_id"]
        return json.loads(raw.decode("utf-8"))
    except Exception as e:
        log("Backup restore skipped: %s" % e)
        return None


def load_db():
    local = None
    try:
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, encoding="utf-8") as f:
                local = json.load(f)
    except Exception as e:
        log("Could not read data: %s" % e)
    cloud = cloud_load()
    pick = cloud if cloud and (not local or float(cloud.get("saved_at") or 0) > float(local.get("saved_at") or 0)) else local
    if pick:
        restore(pick)
        log("Restored %d radar(s)%s" % (sum(len(m) for m in W.values()), " from the pinned backup" if pick is cloud else ""))


def flush_and_exit(*_):
    try:
        blob = write_db()
        t = threading.Thread(target=cloud_upload, args=(blob,), daemon=True)
        t.start()
        t.join(8)
    finally:
        os._exit(0)


# ═══════════════════════════════════════════════════════════════════════
#  UI KIT  (premium emoji everywhere)
# ═══════════════════════════════════════════════════════════════════════
def kv(label, value):
    return "%s <b>%s:</b> %s" % (E("SELECT"), esc(label), esc(value))


def note(kind, text):
    return {"ok": E("VERIFIED"), "err": E("CROSS"), "warn": E("WARN"), "info": E("SPARKLE")}.get(kind, "") + " " + text


def FOOT():
    return "%s <i>%s · %s · %s</i>" % (E("ROBOT"), esc(BRAND), esc(ptext("PLANS_FOOTER")), esc(tz_now()))


def HOME():
    return bt("MENU", "Home", "🏠", cb="home")


def at(key):
    return "<b>%s</b>" % esc(handle(key))


def pw(key):
    return "Facebook" if is_fb(key) or (str(key).startswith("http") and "instagram.com" not in str(key)) else "Instagram"


def is_owner(uid):
    return str(uid) in OWNER_IDS


def is_group(chat_id):
    return str(chat_id).startswith("-")


def allowed(chat_id, uid):
    """May talk to the bot at all (radars additionally need a plan)."""
    return str(uid) not in (S.get("BLOCKED") or [])


def can_radar(chat_id, uid):
    lvl, pid, slots = access_of(chat_id, uid)
    if lvl in ("none", "blocked"):
        return False, "Radars are for subscribers."
    if radars_of(uid) >= slots:
        return False, "Your plan's radar limit (%d) is reached — stop one or upgrade." % slots
    return True, ""


def private_text():
    return (H("SHIELD", BRAND.upper()) + "\n\n" + Q(E("BAN") + " <b>This radar is private.</b>\nAsk the owner for access — they'll need your ID: send /id") +
            "\n\n" + FOOT())


def send_card(chat_id, png, caption, kb=None, name="card.jpg"):
    try:
        return tg("sendPhoto", files={"photo": (name, png, "image/jpeg")}, chat_id=chat_id, caption=caption, parse_mode="HTML", reply_markup=kb)
    except Exception as e:
        log("card send failed: %s" % e)
        return safe(send, chat_id, caption, kb)


def processing(chat_id, label):
    m = safe(send, chat_id, E("LOADING") + " <i>radar sweeping</i> <b>%s</b> <i>…</i>" % esc(label))
    return lambda: m and delete_msg(chat_id, m["message_id"])


def has_access(chat_id, uid):
    return access_of(chat_id, uid)[0] in ("owner", "plan", "comp")


def proof_line():
    """Real numbers only."""
    bits = []
    if STATS.get("bans"):
        bits.append("%s <b>%d</b> bans caught" % (E("DEAD"), STATS["bans"]))
    if STATS.get("posts"):
        bits.append("%s <b>%d</b> removed posts caught" % (E("TRASH"), STATS["posts"]))
    if STATS.get("stories"):
        bits.append("%s <b>%d</b> deleted stories caught" % (E("STORY"), STATS["stories"]))
    n = sum(1 for m in W.values() for e in m.values())
    if n:
        bits.append("%s <b>%d</b> targets on radar right now" % (E("TRACK"), n))
    return "\n".join(bits)


def price_hook():
    """'Plans from <cheapest> — or <lifetime> once' from the live (editable) plans."""
    lp = live_plans()
    if not lp:
        return ""
    first = lp[0]
    life = next((p for p in lp if not p["days"]), None)
    t = "%s <b>Plans from %s / %s</b>" % (E(first["emoji"]), esc(first["price"]), esc(first["per"].lower()))
    if life and life is not first:
        t += " — or <b>%s once</b>, yours forever." % esc(life["price"])
    return t


def locked_home_text():
    perks = [E("TARGET") + " <b>Ban Radar</b> — pinged the second an Instagram / Facebook account goes down",
             E("POSTS") + " <b>Post Radar</b> — know the moment a post or reel gets removed",
             E("STORY") + " <b>Story Radar</b> — catch stories deleted before their 24 h",
             E("SEARCH") + " <b>Instant checks</b> — live or banned, with a full status card",
             E("TAT") + " <b>Turnaround times</b> + last-seen followers on every alert",
             E("LINK") + " <b>Your Discord + Telegram channels</b> — alerts auto-posted there too"]
    proof = proof_line()
    return (H("DIAMOND", BRAND.upper()) + "\n\n" +
            Q("\n".join(perks)) + "\n\n" +
            (Q(proof) + "\n\n" if proof else "") +
            price_hook() + "\n" +
            notice_line() + FOOT())


def locked_kb():
    return {"inline_keyboard": [[bt("PLANS", "Unlock — see plans", "💎", "success", cb="plans")],
                                [bt("WATCH", "See a sample alert", "👀", "primary", cb="sample")],
                                [bt("SEARCH", "Check 🔒", "🔍", cb="locked"), bt("BAN", "Ban Radar 🔒", "🎯", cb="locked")],
                                [bt("POST", "Post Radar 🔒", "🗂", cb="locked"), bt("STORY", "Story Radar 🔒", "📸", cb="locked")],
                                [bt("USER", "My Plan", "👤", cb="myplan"), bt("HELP", "Help", "❓", cb="help")]]}


def teaser(chat_id, uid, target=None, q=None, what="check"):
    """Someone without a plan tried something: show what they'd get, never the result."""
    key = clean_user(target) if target else None
    url = clean_post_url(target) if target else None
    if url:
        hook = "%s <b>Ready to watch that %s</b> — unlock to see if it's still up, and get pinged the moment it's removed." % (E("POSTS"), "reel" if "/reel" in url else "post")
    elif key:
        hook = "%s <b>Ready to scan %s</b> on %s — unlock to see if it's live or banned, and get pinged the second it goes down." % (E("SEARCH"), esc(handle(key)), pw(key))
    else:
        hook = {"ban": E("TARGET") + " <b>Ban Radar is for members</b> — get pinged the second an account goes down.",
                "post": E("POSTS") + " <b>Post Radar is for members</b> — know the moment a post or reel is removed.",
                "story": E("STORY") + " <b>Story Radar is for members</b> — catch stories deleted before 24 h."}.get(what, E("SEARCH") + " <b>Checks are for members.</b>")
    proof = proof_line()
    txt = (E("BAN") + " <b>LOCKED</b>\n\n" + Q(hook) + "\n\n" + (Q(proof) + "\n\n" if proof else "") +
           price_hook() + "\n\n" + FOOT())
    kb = {"inline_keyboard": [[bt("PLANS", "Unlock now", "💎", "success", cb="plans")],
                              [bt("WATCH", "See a sample alert", "👀", "primary", cb="sample")], [HOME()]]}
    return show_text(chat_id, txt, kb, q)


def parse_tat(text):
    """'3h 12m' · '3h12m' · '45m' · '2d 4h' · '90' (minutes) -> '3h 12m' style, or ''."""
    t = (text or "").strip().lower()
    if not t:
        return ""
    if t.isdigit():
        return short_dur(int(t) * 60)
    secs = 0
    for n, u in re.findall(r"(\d+)\s*(d|h|m|s)", t):
        secs += int(n) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[u]
    return short_dur(secs) if secs else ""


def test_ban(chat_id, by, arg):
    """Owner tool: real account data on a card clearly marked TEST ALERT (preview / delivery test)."""
    parts = arg.split(None, 1)
    key = clean_user(parts[0]) if parts else ""
    if not key:
        return send(chat_id, note("err", "Use <code>/testban @username [3h 12m]</code> (Instagram or Facebook)."))
    tat = parse_tat(parts[1] if len(parts) > 1 else "") or "1h 0m"
    done = processing(chat_id, handle(key))
    try:
        r = check_ig(key, False, True)
        r = hd_photo(dict(r), key)
        info = {k: r.get(k) for k in ("fullName", "followers", "following", "posts", "avatar", "verified", "kind", "second", "platform") if r.get(k) not in (None, "")}
        png = render_card_raw(key, info, "banned", {"label": "Test Alert", "sub": "TEST ALERT", "tat": tat, "by": by})
        lines = [E("BAN") + " <b>%s account banned / taken down</b>" % pw(key), E("TAT") + " <b>Turnaround:</b> " + esc(tat)]
        if info.get("followers") not in (None, "N/A"):
            lines.append(E("FOLLOWERS") + " <b>Last seen:</b> %s followers" % esc(info["followers"]))
        cap = ("%s <b>TEST ALERT</b> <i>(not a real ban — preview of the ban alert)</i>\n%s <b>ACCOUNT DOWN</b> — <a href=\"%s\">%s</a>\n\n%s\n\n%s" %
               (E("TEST"), E("DEAD"), ig_url(key), esc(handle(key)), Q("\n".join(lines)), FOOT()))
        send_card(chat_id, png, cap, {"inline_keyboard": [[open_btn(key)]]})
    finally:
        done()


def test_post(chat_id, by, arg):
    parts = arg.split(None, 1)
    url = clean_post_url(parts[0]) if parts else ""
    if not url:
        return send(chat_id, note("err", "Use <code>/testpost &lt;post or reel link&gt; [45m]</code>."))
    tat = parse_tat(parts[1] if len(parts) > 1 else "") or "1h 0m"
    done = processing(chat_id, url[:40])
    try:
        chk = check_post_alive(url)
        meta = dict(chk.get("meta") or {})
        if chk.get("owner"):
            meta.setdefault("owner", chk["owner"])
        ctx = post_ctx(url, meta, "post_removed", None)
        ctx.pop("since", None)
        ctx.update({"label": "Test Alert", "sub": "TEST ALERT", "tat": tat, "by": by})
        thumb = meta.get("thumb") or chk.get("thumb")
        if thumb:
            ctx["photo"] = thumb
        png = render_card_raw(ctx["author"], {}, "post_removed", ctx)
        kind = "Reel" if "/reel" in url else "Post"
        lines = [E("CROSS") + " <b>Status:</b> removed / unavailable", E("USER") + " <b>By:</b> " + esc(meta.get("owner") or "unknown"),
                 E("TAT") + " <b>Turnaround:</b> " + esc(tat),
                 E("CHART") + " <b>Last seen:</b> %s likes · %s comments · %s views" % (esc(meta.get("likes", "N/A")), esc(meta.get("comments", "N/A")), esc(meta.get("views", "N/A")))]
        cap = ("%s <b>TEST ALERT</b> <i>(not a real removal — preview of the post alert)</i>\n%s <b>%s %s REMOVED</b> — <a href=\"%s\">link</a>\n\n%s\n\n%s" %
               (E("TEST"), E("TRASH"), pw(url).upper(), kind.upper(), url, Q("\n".join(lines)), FOOT()))
        send_card(chat_id, png, cap, {"inline_keyboard": [[bt("POST", "Open " + kind, "↗", "primary", url=url)]]})
    finally:
        done()


def sample_alert(chat_id):
    """A clearly-labelled demo card (no lookup) so people see what an alert looks like."""
    demo = {"fullName": "Sample Account", "followers": "48,210", "following": "312", "posts": "86"}
    png = render_card_raw("sample.account", demo, "banned", {"label": "Sample Alert", "tat": "3h 12m", "by": "@you", "ticket": "#FS-DEMO1"})
    cap = ("%s <b>SAMPLE ALERT</b> — this is what lands in your chat\n\n" % E("WATCH") +
           Q("%s <b>Instagram account banned / taken down</b>\n%s <b>Turnaround:</b> 3h 12m\n%s <b>Last seen:</b> 48,210 followers" % (E("BAN"), E("TAT"), E("FOLLOWERS"))) +
           "\n\n" + E("SELECT") + " <i>Members get this for every account, post and story they watch.</i>\n\n" + FOOT())
    return send_card(chat_id, png, cap, {"inline_keyboard": [[bt("PLANS", "Unlock — see plans", "💎", "success", cb="plans")]]})


def home_text(uid):
    n = sum(1 for m in W.values() for e in m.values())
    return (H("TRACK", BRAND.upper()) + "\n\n" +
            Q("%s <b>Instagram + Facebook ban radar</b>\n%s Account bans · post removals · story deletions\n%s <b>%d</b> on radar · checked every ~%ds" %
              (E("SPARKLE"), E("TARGET"), E("CHART"), n, int(radar_interval()))) + "\n\n" +
            plan_line(uid) + "\n" + E("SELECT") + " <i>Pick a radar, or just send an @username / link.</i>\n\n" + FOOT())


def plan_line(uid):
    lvl, pid, slots = access_of(uid, uid)
    if lvl == "plan":
        s = sub_of(uid)
        return "%s <b>%s</b> · %s" % (E(PLAN[pid]["emoji"]), esc(PLAN[pid]["name"]), "never expires" if not s.get("until") else "ends " + esc(tz_date(s["until"])))
    if lvl in ("owner", "comp"):
        return E("CROWN") + " <b>Full access</b>"
    return E("DIAMOND") + " <b>No plan yet</b> — tap <b>Plans</b> to unlock radars"


def home_kb(chat_id, uid):
    rows = [[bt("CHECK", "Check", "🔍", "primary", cb="ask:check")],
            [bt("BAN", "Ban Radar", "🎯", cb="ask:ban"), bt("POST", "Post Radar", "🗂", cb="ask:post")],
            [bt("STORY", "Story Radar", "📸", cb="ask:story"), bt("LIST", "My Radars", "📋", cb="radars")],
            [bt("PLANS", "Plans", "💎", "success", cb="plans"), bt("USER", "My Plan", "👤", cb="myplan")],
            [bt("LINK", "Connections · Discord & Channels", "🔗", "primary", cb="cx:home")],
            [bt("HELP", "Help", "❓", cb="help")]]
    if is_owner(uid) and not is_group(chat_id):
        rows[-1].append(bt("ADMIN", "Owner Panel", "👑", "success", cb="ow:home"))
    return {"inline_keyboard": rows}


def back_kb():
    return {"inline_keyboard": [[HOME()]]}


ASKS = {"check": ("SEARCH", "Check", ["Send an <b>@username</b>, profile link,", "or a <b>post / reel link</b>",
                                      "<i>Instagram or Facebook</i>"]),
        "ban": ("TARGET", "Ban Radar", ["Send the <b>account</b> to watch", "<code>@username</code> · <code>facebook.com/name</code>",
                                        "<i>you get pinged the moment it goes down</i>"]),
        "post": ("TRASH", "Post Radar", ["Send a <b>post / reel link</b>", "<code>instagram.com/p/…</code> · <code>facebook.com/…/posts/…</code>",
                                         "<i>you get pinged if it's removed</i>"]),
        "story": ("STORY", "Story Radar", ["Send a <b>story link</b> or <b>@username</b>", "<code>instagram.com/stories/user/123…</code>",
                                           "<i>you get pinged if a story is deleted before 24 h</i>"])}
pending = {}


def ask(chat_id, uid, what, q=None):
    pending[(chat_id, uid)] = what
    e, title, lines = ASKS[what]
    txt = H(e, title.upper()) + "\n\n" + Q("\n".join(lines))
    kb = {"inline_keyboard": [[bt("CANCEL", "Cancel", "✖️", "danger", cb="home")]]}
    if is_group(chat_id):
        safe(send, chat_id, txt, {"force_reply": True, "selective": True, "input_field_placeholder": "@username or link"})
        return
    return show_text(chat_id, txt, kb, q)


# ═══════════════════════════════════════════════════════════════════════
#  CARDS
# ═══════════════════════════════════════════════════════════════════════
def b64(x):
    try:
        return base64.b64decode(x) if x else None
    except Exception:
        return None


def store_thumb(src):
    try:
        return thumb_b64(src) if src else ""
    except Exception:
        return ""


def account_card(key, data, typ, by, **ctx):
    return render_card_raw(key, data or {}, typ, dict(ctx, by=by or ""))


def post_card(url, meta, typ, by, thumb=None, since=None, watched=None):
    ctx = post_ctx(url, meta or {}, typ, None, since=since)
    ctx["by"] = by or ""
    if watched:
        ctx.pop("since", None)
        ctx["took"] = "Watched · " + watched
    if thumb:
        ctx["photo"] = thumb
    return render_card_raw(ctx["author"], {}, typ, ctx)


def story_card(m, typ, label, by, thumb=None, watched=None):
    now = time.time()
    left = max(0, m["expires"] - now)
    live = typ == "post_active"
    ctx = {"kind": "post", "sub": "STORY RADAR", "label": label, "title": "Story by @" + m["owner"], "author": m["owner"],
           "caption": ("%ss video · " % m["duration"] if m.get("duration") else "") + "posted " + tz_date(m["taken"]),
           "stats": [(m.get("kind", "Story"), "Type"), (short_dur(now - m["taken"]), "Up for"),
                     (short_dur(left) if left > 60 else "—", "Expires in" if live else "Cut short by")],
           "ticket": make_ticket(m["story_pk"]), "by": by or ""}
    if watched:
        ctx["took"] = "Watched · " + watched
    else:
        ctx["since"] = now
    ctx["photo"] = thumb or m.get("thumb") or None
    return render_card_raw(m["owner"], {}, typ, ctx)


def counts_line(key, r):
    if is_fb(key):
        return "%s <b>%s</b> followers · <b>%s</b> %s" % (E("FOLLOWERS"), esc(r.get("followers", "N/A")), esc(r.get("following", "N/A")),
                                                        esc((r.get("second") or "likes").lower()))
    return "%s <b>%s</b> posts · <b>%s</b> followers · <b>%s</b> following" % (E("POSTS"), esc(r.get("posts", "N/A")),
                                                                            esc(r.get("followers", "N/A")), esc(r.get("following", "N/A")))


def open_btn(key):
    return bt("PROFILE", "Open on " + pw(key), "↗", "primary", url=ig_url(key))


# ═══════════════════════════════════════════════════════════════════════
#  ACTIONS
# ═══════════════════════════════════════════════════════════════════════
def uname(msg_or_q):
    u = msg_or_q.get("from") or {}
    n = "@" + u["username"] if u.get("username") else (u.get("first_name") or "someone")
    uid = str(u.get("id"))
    DB["names"][uid] = n
    rec = USERS.get(uid)
    if not rec or rec.get("name") != n or time.time() - rec.get("last", 0) > 3600:
        USERS[uid] = {"name": n, "first": (rec or {}).get("first") or time.time(), "last": time.time()}
        save_soon()
    return n


def do_check(chat_id, uid, by, text):
    if access_of(chat_id, uid)[0] == "none" and not free_check_ok(uid):
        return teaser(chat_id, uid, text)
    url = clean_post_url(text)
    if url:
        done = processing(chat_id, url[:40])
        try:
            chk = check_post_alive(url)
            meta = dict(chk.get("meta") or {})
            if chk.get("owner"):
                meta.setdefault("owner", chk["owner"])
            if chk.get("alive") is None:
                return send(chat_id, note("warn", "Couldn't read that post right now (login wall / rate limit). Try again in a minute."), back_kb())
            alive = chk["alive"] is True
            kind = "Reel" if "/reel" in url else "Post"
            png = post_card(url, meta, "post_active" if alive else "post_removed", by, thumb=meta.get("thumb") or chk.get("thumb"))
            cap = (T("check.post.live" if alive else "check.post.gone", kind=kind.upper(), platform=esc(pw(url))) + "\n\n" +
                   (Q("%s <b>%s</b> likes · <b>%s</b> comments · <b>%s</b> views" % (E("CHART"), esc(meta.get("likes", "N/A")),
                                                                                  esc(meta.get("comments", "N/A")), esc(meta.get("views", "N/A")))) + "\n\n" if alive else "") + FOOT())
            rows = [[bt("POST", "Open " + kind, "↗", "primary", url=url)]]
            if alive and mod_on("post"):
                code = remember(("post", url))
                rows.append([bt("POST", TB("btn.post"), "🗂", "success", cb="go:" + code)])
            rows.append([HOME()])
            STATS["checks"] = STATS.get("checks", 0) + 1
            return send_card(chat_id, png, cap, {"inline_keyboard": rows})
        finally:
            done()
    key = clean_user(text)
    if not key:
        return send(chat_id, note("err", "That isn't a valid @username or link."), back_kb())
    done = processing(chat_id, handle(key))
    try:
        r = check_ig(key, False, True)
        r = hd_photo(dict(r), key)
        st = r.get("banned")
        typ = "active" if st is False else ("banned" if st is True else "error")
        png = account_card(key, r, typ, by)
        head = {"active": (E("ONLINE"), "ACCOUNT IS LIVE"), "banned": (E("DEAD"), "ACCOUNT IS DOWN"), "error": (E("WARN"), "STATUS UNCLEAR")}[typ]
        body = counts_line(key, r) if st is False else (
            E("BAN") + " %s shows it as banned / unavailable." % pw(key) if st is True else
            E("WARN") + " %s didn't answer clearly — %s." % (pw(key), ("public checks resume in %s" % short_dur(public_cooling()))
                                                            if public_cooling() and not is_fb(key) else "try again in a minute"))
        cap = T({"active": "check.live", "banned": "check.down", "error": "check.unclear"}[typ], link=LNK(key)) + "\n\n" + Q(body) + "\n\n" + FOOT()
        rows = [[open_btn(key)]]
        if st is False and mod_on("ban"):
            rows.append([bt("BAN", TB("btn.ban"), "🎯", "success", cb="go:" + remember(("ban", key)))])
        if st is True and mod_on("unban"):
            rows.append([bt("BACK", TB("btn.unban"), "🎉", "success", cb="go:" + remember(("unban", key)))])
        rows.append([HOME()])
        STATS["checks"] = STATS.get("checks", 0) + 1
        send_card(chat_id, png, cap, {"inline_keyboard": rows})
    finally:
        done()


SHORT = {}         # short code -> (type, key) for buttons (Telegram callback data is max 64 bytes)


def remember(tk):
    code = hashlib.md5(("%s|%s" % tk).encode()).hexdigest()[:10]
    SHORT[code] = tk
    if len(SHORT) > 2000:
        SHORT.pop(next(iter(SHORT)))
    return code


def code_of(t, k):
    return remember((t, k))


def radar_kb(t, k, url, label):
    return {"inline_keyboard": [[bt("PROFILE", label, "↗", "primary", url=url)],
                                [bt("STOP", "Stop Radar", "■", "danger", cb="stop:" + code_of(t, k)), HOME()]]}


def start_ban(chat_id, uid, by, text):
    ok, why = can_radar(chat_id, uid)
    if not ok:
        return teaser(chat_id, uid, text, what="ban") if not has_access(chat_id, uid) else need_plan(chat_id, uid, why=why)
    key = clean_user(text)
    if not key:
        return send(chat_id, note("err", "Send an Instagram @username or a Facebook profile link."), back_kb())
    with LOCK:
        e = W["ban"].get(key)
        if e and str(chat_id) in e["chats"]:
            return send(chat_id, note("info", "Already watching %s here." % at(key)), back_kb())
    done = processing(chat_id, handle(key))
    try:
        r = check_ig(key, False, True)
        if r.get("banned") is True:
            png = account_card(key, r, "banned", by, label="Already Down")
            return send_card(chat_id, png, T("ban.already", link=at(key)) + "\n\n%s\n\n%s" % (Q(E("BAN") + " Nothing to watch — %s shows it banned / unavailable." % pw(key)), FOOT()),
                             down_kb(key))
        r = hd_photo(dict(r), key)
        now = time.time()
        with LOCK:
            e = W["ban"].setdefault(key, {"chats": {}, "info": {}, "meta": {}, "unknown": r.get("banned") is None, "next": now + CHECK_INTERVAL, "busy": False})
            e["chats"][str(chat_id)] = {"by": str(uid), "name": by, "since": now}
            if r.get("banned") is False:
                e["info"] = {k: r.get(k) for k in ("fullName", "followers", "following", "posts", "avatar", "verified", "kind", "second", "platform", "pk") if r.get(k) not in (None, "")}
        save_soon()
        png = account_card(key, r if r.get("banned") is False else e.get("info") or {}, "watching_ban", by, since=now)
        lines = [E("SHIELD") + " <b>Status:</b> " + ("🟢 Live" if r.get("banned") is False else "checking…"),
                 E("TRACK") + " <b>Radar:</b> every ~%ds · %s" % (int(radar_interval()), pw(key)),
                 E("BELL") + " <i>You'll be pinged here the moment it goes down.</i>"]
        if r.get("banned") is None:
            lines.append(E("WARN") + " <i>%s didn't answer clearly yet — the radar settles on the first clear answer.</i>" % pw(key))
        send_card(chat_id, png, T("ban.on", link=LNK(key)) + "\n\n%s\n\n%s" % (Q("\n".join(lines)), FOOT()),
                  radar_kb("ban", key, ig_url(key), "Open on " + pw(key)))
    finally:
        done()


def start_post(chat_id, uid, by, text):
    ok, why = can_radar(chat_id, uid)
    if not ok:
        return teaser(chat_id, uid, text, what="post") if not has_access(chat_id, uid) else need_plan(chat_id, uid, why=why)
    url = clean_post_url(text)
    if not url:
        return send(chat_id, note("err", "Send a post / reel link — <code>instagram.com/p/…</code>, <code>/reel/…</code>, <code>facebook.com/…/posts/…</code>, <code>fb.watch/…</code>"), back_kb())
    with LOCK:
        e = W["post"].get(url)
        if e and str(chat_id) in e["chats"]:
            return send(chat_id, note("info", "Already watching that post here."), back_kb())
    done = processing(chat_id, url[:40])
    try:
        chk = check_post_alive(url)
        meta = dict(chk.get("meta") or {})
        if chk.get("owner"):
            meta.setdefault("owner", chk["owner"])
        kind = "Reel" if "/reel" in url else "Post"
        if chk.get("alive") is False:
            png = post_card(url, meta, "post_removed", by)
            return send_card(chat_id, png, "%s <b>ALREADY GONE</b>\n\n%s\n\n%s" % (E("TRASH"), Q("That %s is already removed — nothing to watch." % kind.lower()), FOOT()), back_kb())
        thumb = store_thumb(chk.get("thumb") or meta.get("thumb"))
        now = time.time()
        with LOCK:
            e = W["post"].setdefault(url, {"chats": {}, "info": {}, "meta": meta, "thumb_b64": thumb, "unknown": chk.get("alive") is None,
                                           "next": now + CHECK_INTERVAL, "busy": False})
            e["chats"][str(chat_id)] = {"by": str(uid), "name": by, "since": now}
            if thumb and not e.get("thumb_b64"):
                e["thumb_b64"] = thumb
        save_soon()
        png = post_card(url, e.get("meta") or meta, "post_active", by, thumb=b64(e.get("thumb_b64")), since=now)
        owner = meta.get("owner") or "unknown"
        lines = [E("SHIELD") + " <b>Status:</b> " + ("🟢 Live" if chk.get("alive") else "checking…"),
                 E("USER") + " <b>By:</b> " + esc(owner if " " in owner else "@" + owner),
                 E("TRACK") + " <b>Radar:</b> every ~%ds · %s" % (int(radar_interval()), pw(url)),
                 E("BELL") + " <i>You'll be pinged here if it's taken down.</i>"]
        send_card(chat_id, png, T("post.on", kind=kind.upper(), link='<a href="%s">open %s</a>' % (url, kind.lower())) + "\n\n%s\n\n%s" % (Q("\n".join(lines)), FOOT()),
                  radar_kb("post", url, url, "Open " + kind))
    finally:
        done()


def start_story(chat_id, uid, by, text):
    ok, why = can_radar(chat_id, uid)
    if not ok:
        return teaser(chat_id, uid, text, what="story") if not has_access(chat_id, uid) else need_plan(chat_id, uid, why=why)
    if not current_sid():
        return send(chat_id, note("warn", "<b>Story Radar needs an Instagram session</b> (Instagram never shows stories logged-out). Owner: /admin → Sessions."), back_kb())
    link = clean_story_url(text)
    user = link[0] if link else clean_user(text)
    if not user or is_fb(user):
        return send(chat_id, note("err", "Send an Instagram story link or @username (stories are Instagram-only)."), back_kb())
    done = processing(chat_id, "@" + user)
    try:
        upk = ig_user_pk(user)
        items = fetch_stories(upk) if upk else None
        if items is None:
            return send(chat_id, note("warn", "Couldn't load <b>@%s</b>'s stories (private, banned, or the session was blocked). Try again in a minute." % esc(user)), back_kb())
        if link:
            pick = [i for i in items if str(i.get("pk")) == link[1] or str(i.get("id", "")).startswith(link[1])]
            if not pick:
                alive = story_media_alive(link[1])
                return send(chat_id, note("err", "That story is <b>already gone</b> (deleted or expired).") if alive is not True else
                            note("warn", "Couldn't find that story in @%s's live stories. Try again in a minute." % esc(user)), back_kb())
            items = pick
        if not items:
            return send(chat_id, note("info", "<b>@%s</b> has no live stories right now." % esc(user)), back_kb())
        now, started = time.time(), []
        for it in items[:20]:
            m = story_meta(it, user, upk)
            if m["expires"] - now < 120:
                continue
            thumb = store_thumb(m.get("thumb"))
            with LOCK:
                e = W["story"].setdefault(m["story_pk"], {"chats": {}, "info": {}, "meta": m, "thumb_b64": thumb, "next": now + CHECK_INTERVAL, "busy": False})
                e["chats"][str(chat_id)] = {"by": str(uid), "name": by, "since": now}
            started.append(e)
        save_soon()
        if not started:
            return send(chat_id, note("info", "Those stories are about to expire — nothing to watch."), back_kb())
        e = started[-1]
        m = e["meta"]
        png = story_card(m, "post_active", "Story Radar On" if len(started) == 1 else "%d Stories Watched" % len(started), by, thumb=b64(e.get("thumb_b64")))
        lines = [E("SHIELD") + " <b>Status:</b> 🟢 Live",
                 E("TRACK") + " <b>Watching:</b> %d stor%s · every ~%ds" % (len(started), "y" if len(started) == 1 else "ies", int(radar_interval())),
                 E("BELL") + " <i>You'll be pinged if one is deleted before its 24 h are up.</i>"]
        send_card(chat_id, png, T("story.on", link='<a href="%s">@%s</a>' % (story_url(user, m["story_pk"]), esc(user))) + "\n\n%s\n\n%s" % (Q("\n".join(lines)), FOOT()),
                  radar_kb("story", m["story_pk"], story_url(user, m["story_pk"]), "Open Story"))
    finally:
        done()


def watch_name(t, k, e):
    if t in ("ban", "unban"):
        return "%s · %s" % (handle(k), pw(k))
    if t == "post":
        return "%s %s by %s" % (pw(k), "reel" if "/reel" in k else "post", (e.get("meta") or {}).get("owner") or post_code(k))
    return "story by @%s" % (e.get("meta") or {}).get("owner", "?")


def radars_screen(chat_id, q=None):
    rows, kb = [], []
    icon = {"ban": "TARGET", "unban": "BACK", "post": "POSTS", "story": "STORY"}
    with LOCK:
        items = [(t, k, e, e["chats"][str(chat_id)]) for t, m in W.items() for k, e in m.items() if str(chat_id) in e["chats"]]
    items.sort(key=lambda x: x[3].get("since", 0))
    for t, k, e, s in items[:30]:
        rows.append("%s <b>%s</b> · %s · %s" % (E(icon[t]), esc(watch_name(t, k, e)), short_dur(time.time() - s.get("since", time.time())), esc(s.get("name", ""))))
        kb.append([bt("STOP", ("Stop · " + watch_name(t, k, e))[:40], "■", "danger", cb="stop:" + code_of(t, k))])
    txt = H("LIST", "RADARS HERE · %d" % len(items)) + "\n\n" + (Q("\n".join(rows)) if rows else Q(E("SPARKLE") + " Nothing on radar yet.")) + "\n\n" + FOOT()
    kb.append([bt("REFRESH", "Refresh", "🔄", cb="radars"), HOME()])
    return show_text(chat_id, txt, {"inline_keyboard": kb}, q)


def stop_key(chat_id, t, k):
    with LOCK:
        e = W[t].get(k)
        if not e or str(chat_id) not in e["chats"]:
            return False
        e["chats"].pop(str(chat_id), None)
        if not e["chats"]:
            W[t].pop(k, None)
    save_soon()
    return True


def stop_text(chat_id, text):
    story = clean_story_url(text)
    url = clean_post_url(text)
    key = clean_user(text)
    cands = [("story", story[1])] if story else [("post", url)] if url else ([("ban", key), ("unban", key)] + [("story", sk) for sk, se in W["story"].items()
                                                                                              if (se.get("meta") or {}).get("owner") == key]) if key else []
    return sum(1 for t, k in cands if stop_key(chat_id, t, k))


def help_text(uid):
    t = (H("SPARKLE", "HOW IT WORKS") + "\n\n" +
         Q("%s <b>/check</b> — status card for an account or post\n%s <b>/banwatch</b> — ping when an account goes down (IG + FB)\n"
           "%s <b>/postwatch</b> — ping when a post / reel is removed (IG + FB)\n%s <b>/storywatch</b> — ping when a story is deleted early (IG)\n"
           "%s <b>/radars</b> — your radars + stop buttons\n%s <b>/stop</b> — stop by @username or link" %
           (E("SEARCH"), E("TARGET"), E("POSTS"), E("STORY"), E("LIST"), E("CROSS"))) + "\n\n" +
         E("SELECT") + " <i>Tip: just send an @username or link and I'll check it.</i>\n" +
         E("DIAMOND") + " <b>/plans</b> — subscription plans · <b>/myplan</b> — your plan\n" +
         E("LINK") + " <b>/connect</b> — also post your alerts to your Discord + Telegram channels")
    if is_owner(uid):
        t += "\n\n" + Q("%s <b>/admin</b> — Owner Panel (private chat)\n%s <b>/testban @user 3h 12m</b> · <b>/testpost link 45m</b> — test alerts\n%s <b>/grant ID plan</b> · <b>/revoke ID</b>\n%s <b>/allowgroup</b> — in a group: everyone there may use me free" % (E("CROWN"), E("TEST"), E("DIAMOND"), E("USER")))
    return t + "\n\n" + FOOT()


# ═══════════════════════════════════════════════════════════════════════
#  RADARS (background)
# ═══════════════════════════════════════════════════════════════════════
def radar_interval():
    n = sum(len(m) for m in W.values())
    return max(CHECK_INTERVAL, n * 60.0 / max(5, cfg_int("IG_BUDGET_PM", 30))) + random.uniform(0, 4)


def confirm(fn, want, tries=2, gap=3):
    for _ in range(tries):
        time.sleep(gap)
        if fn() is not want:
            return False
    return True


def fan_out(e, fn):
    for cid, s in list(e["chats"].items()):
        try:
            fn(int(cid), s)
        except Exception:
            log(traceback.format_exc())


def poll_ban(key):
    e = W["ban"].get(key)
    if not e:
        return
    r = check_ig(key, low=True)
    if r.get("banned") is None:
        return
    if r.get("banned") is False:
        with LOCK:
            e["info"] = dict(e.get("info") or {}, **{k: r.get(k) for k in ("fullName", "followers", "following", "posts", "avatar", "verified", "kind", "second", "platform", "pk")
                                                   if r.get(k) not in (None, "", "N/A")})
            e["unknown"] = False
        save_soon()
        return
    if not confirm(lambda: check_ig(key, low=True, fresh=True).get("banned"), True):
        return
    with LOCK:
        e = W["ban"].pop(key, None)
    if not e:
        return
    save_soon()
    STATS["bans"] = STATS.get("bans", 0) + 1
    info = dict(e.get("info") or {})

    def alert(cid, s):
        watched = short_dur(time.time() - s.get("since", time.time()))
        if e.get("unknown"):
            png = account_card(key, info, "banned", s.get("name"), label="Already Down")
            cap = T("alert.ban.was", link=at(key)) + "\n\n%s\n\n%s" % (Q(E("BAN") + " The first clear answer showed it banned / unavailable."), FOOT())
        else:
            png = account_card(key, info, "banned", s.get("name"), tat=watched)
            lines = [E("BAN") + " <b>%s account banned / taken down</b>" % pw(key), E("TAT") + " <b>Turnaround:</b> " + watched]
            if info.get("followers") not in (None, "N/A"):
                lines.append(E("FOLLOWERS") + " <b>Last seen:</b> %s followers" % esc(info["followers"]))
            cap = T("alert.ban", link=LNK(key)) + "\n\n%s\n\n%s" % (Q("\n".join(lines)), FOOT())
        mention = ('<a href="tg://user?id=%s">%s</a> ' % (s.get("by"), esc(s.get("name", "")))) if is_group(cid) and s.get("by") else ""
        send_card(cid, png, mention + cap, down_kb(key))
        if s.get("by") and s["by"] not in relayed:
            relayed.add(s["by"])
            relay(s["by"], png, cap, 0xF43F5E)
    relayed = set()
    fan_out(e, alert)


def poll_post(key):
    e = W["post"].get(key)
    if not e:
        return
    chk = check_post_alive(key)
    if chk.get("alive") is True:
        meta = chk.get("meta") or {}
        with LOCK:
            e["meta"] = dict(e.get("meta") or {}, **{k: v for k, v in meta.items() if v not in (None, "", "N/A")})
            e["unknown"] = False
        if not e.get("thumb_b64") and (chk.get("thumb") or meta.get("thumb")):
            e["thumb_b64"] = store_thumb(chk.get("thumb") or meta.get("thumb"))
        save_soon()
        return
    if chk.get("alive") is not False or not confirm(lambda: check_post_alive(key).get("alive"), False):
        return
    with LOCK:
        e = W["post"].pop(key, None)
    if not e:
        return
    save_soon()
    STATS["posts"] = STATS.get("posts", 0) + 1
    meta = e.get("meta") or {}
    kind = "Reel" if "/reel" in key else "Post"

    def alert(cid, s):
        watched = short_dur(time.time() - s.get("since", time.time()))
        png = post_card(key, meta, "post_removed", s.get("name"), thumb=b64(e.get("thumb_b64")), watched=watched)
        lines = [E("CROSS") + " <b>Status:</b> removed / unavailable", E("USER") + " <b>By:</b> " + esc(meta.get("owner") or "unknown"),
                 E("TAT") + " <b>Turnaround:</b> " + watched,
                 E("CHART") + " <b>Last seen:</b> %s likes · %s comments · %s views" % (esc(meta.get("likes", "N/A")), esc(meta.get("comments", "N/A")), esc(meta.get("views", "N/A")))]
        mention = ('<a href="tg://user?id=%s">%s</a> ' % (s.get("by"), esc(s.get("name", "")))) if is_group(cid) and s.get("by") else ""
        cap = T("alert.post", platform=pw(key).upper(), kind=kind.upper(), link='<a href="%s">link</a>' % key) + "\n\n%s\n\n%s" % (Q("\n".join(lines)), FOOT())
        send_card(cid, png, mention + cap, {"inline_keyboard": [[HOME()]]})
        if s.get("by") and s["by"] not in relayed:
            relayed.add(s["by"])
            relay(s["by"], png, cap, 0xFB923C)
    relayed = set()
    fan_out(e, alert)


def story_alive(m):
    items = fetch_stories(m.get("user_pk"))
    if items is not None and any(str(i.get("pk")) == m["story_pk"] or str(i.get("id", "")).startswith(m["story_pk"]) for i in items):
        return True
    return story_media_alive(m["story_pk"])


def poll_story(key):
    e = W["story"].get(key)
    if not e:
        return
    m = e["meta"]
    if time.time() >= m["expires"] - 90:
        with LOCK:
            e = W["story"].pop(key, None)
        if e:
            save_soon()
            fan_out(e, lambda cid, s: safe(send, cid, T("alert.story.exp", owner=esc(m["owner"]))))
        return
    if story_alive(m) is not False or not confirm(lambda: story_alive(m), False):
        return
    with LOCK:
        e = W["story"].pop(key, None)
    if not e:
        return
    save_soon()
    STATS["stories"] = STATS.get("stories", 0) + 1

    def alert(cid, s):
        now = time.time()
        watched = short_dur(now - s.get("since", now))
        png = story_card(m, "post_removed", "Story Deleted", s.get("name"), thumb=b64(e.get("thumb_b64")), watched=watched)
        lines = [E("CROSS") + " <b>Status:</b> deleted before expiry", E("TAT") + " <b>Was up for:</b> " + short_dur(now - m["taken"]),
                 E("CLOCK") + " <b>Deleted with</b> %s <b>left</b>" % short_dur(max(0, m["expires"] - now))]
        mention = ('<a href="tg://user?id=%s">%s</a> ' % (s.get("by"), esc(s.get("name", "")))) if is_group(cid) and s.get("by") else ""
        cap = T("alert.story", link='<a href="%s">@%s</a>' % (ig_url(m["owner"]), esc(m["owner"]))) + "\n\n%s\n\n%s" % (Q("\n".join(lines)), FOOT())
        send_card(cid, png, mention + cap, {"inline_keyboard": [[bt("PROFILE", "Open profile", "↗", "primary", url=ig_url(m["owner"]))], [HOME()]]})
        if s.get("by") and s["by"] not in relayed:
            relayed.add(s["by"])
            relay(s["by"], png, cap, 0xA855F7)
    relayed = set()
    fan_out(e, alert)


POLLERS = {"ban": poll_ban, "post": poll_post, "story": poll_story, "unban": lambda k: poll_unban(k)}
BG = ThreadPoolExecutor(max_workers=6, thread_name_prefix="radar")


def scheduler_loop():
    while True:
        time.sleep(2)
        now = time.time()
        for t, m in W.items():
            for k, e in list(m.items()):
                if e.get("busy") or e.get("next", 0) > now:
                    continue
                e["busy"], e["next"] = True, now + radar_interval()

                def run(t=t, k=k, e=e):
                    try:
                        POLLERS[t](k)
                    except Exception:
                        log(traceback.format_exc())
                    finally:
                        e["busy"] = False
                BG.submit(run)


# ═══════════════════════════════════════════════════════════════════════
#  SUBSCRIPTIONS
# ═══════════════════════════════════════════════════════════════════════
PLANS = []           # filled by refresh_plans() from DEFAULT_PLANS + the owner's edits
PLAN = {}
SUBS = {}            # uid -> {"plan", "until" (0 = forever), "since", "warned"}
USERS = {}           # uid -> {"name", "first", "last"}
FREE_USED = {}       # uid -> [day, count]


def plan_slots(pid):
    p = PLAN.get(pid) or PLAN.get("premium") or {"slots": 40}
    return int(p.get("slots") or 0)


def sub_of(uid):
    s = SUBS.get(str(uid))
    if s and (not s.get("until") or s["until"] > time.time()):
        return s
    return None


def access_of(chat_id, uid):
    """(level, plan_id, slots) — owner / comp (allowed user or group) / plan / none."""
    if is_owner(uid):
        return "owner", None, 10 ** 6
    if str(uid) in (S.get("BLOCKED") or []):
        return "blocked", None, 0
    s = sub_of(uid)
    if s:
        return "plan", s["plan"], plan_slots(s["plan"])
    if str(uid) in (S.get("ALLOW_USERS") or []) or (is_group(chat_id) and str(chat_id) in (S.get("ALLOW_GROUPS") or [])):
        return "comp", None, plan_slots("premium")
    return "none", None, 0


def radars_of(uid):
    with LOCK:
        return sum(1 for m in W.values() for e in m.values() for s in e["chats"].values() if str(s.get("by")) == str(uid))


def free_check_ok(uid):
    lim = cfg_int("FREE_CHECKS_PER_DAY", 3)
    day = time.strftime("%Y%m%d")
    d = FREE_USED.get(str(uid))
    if not d or d[0] != day:
        d = FREE_USED[str(uid)] = [day, 0]
    if d[1] >= lim:
        return False
    d[1] += 1
    return True


def grant(uid, pid, by="owner"):
    p = PLAN[pid]
    now = time.time()
    cur = sub_of(uid)
    base = cur["until"] if cur and cur.get("until") and cur["plan"] == pid else now     # renewing the same plan stacks
    with LOCK:
        SUBS[str(uid)] = {"plan": pid, "since": now, "until": 0 if not p["days"] else base + p["days"] * 86400, "warned": False, "by": by}
    save_soon()
    return SUBS[str(uid)]


def revoke(uid):
    with LOCK:
        had = SUBS.pop(str(uid), None)
    save_soon()
    return had


def until_text(s):
    return "never expires" if not s.get("until") else tz_now(s["until"])


def plans_text(note_=""):
    lines = [E("DIAMOND") + " <b>%s</b>" % esc(ptext("PLANS_TITLE")), ""]
    for p in live_plans():
        lines.append("%s <b>%s</b> – %s / %s" % (E(p["emoji"]), esc(p["name"]), esc(p["price"]), esc(p["per"])) +
                     {"basic": "  <i>· try it out</i>", "lifetime": "  <i>· pay once, never again</i>"}.get(p["id"], "") +
                     ("  <i>(₹%d)</i>" % int(p["inr"]) if rzp_ready(p) and not p["price"].startswith("₹") else "") +
                     "\n      <i>up to %d radars</i>" % plan_slots(p["id"]))
    body = ("\n".join(lines) + "\n\n" +
            E("BOLT") + " " + esc(ptext("PLANS_PERKS")) + "\n\n" +
            (E("THUMB") + " " + esc(ptext("PLANS_NOTICE")) + "\n\n" if ptext("PLANS_NOTICE").strip() not in ("", "-") else "") +
            E("ROBOT") + " <i>%s</i>" % esc(ptext("PLANS_FOOTER")))
    return (note_ + "\n\n" if note_ else "") + body


def plans_kb():
    rows = [[bt(p["emoji"], "%s · %s / %s" % (p["name"].replace(" Plan", ""), p["price"], p["per"].lower()), {"basic": "🥉", "standard": "🥈", "premium": "🥇", "lifetime": "💠"}[p["id"]],
                "primary" if p["id"] == "premium" else None, cb="buy:" + p["id"])] for p in live_plans()]
    rows.append([bt("USER", "My Plan", "👤", cb="myplan"), HOME()])
    return {"inline_keyboard": rows}


def contact_url():
    c = cfg("PAYMENT_CONTACT").strip()
    if not c:
        return ("tg://user?id=%s" % OWNER_IDS[0]) if OWNER_IDS else ""
    if c.startswith("@"):
        return "https://t.me/" + c[1:]
    return c if c.startswith("http") else "https://t.me/" + c


def buy_screen(chat_id, uid, pid, q=None):
    return method_screen(chat_id, uid, pid, q)


def manual_buy_screen(chat_id, uid, pid, q=None, top=""):
    p = PLAN[pid]
    url = contact_url()
    txt = (H(p["emoji"], p["name"].upper()) + "\n\n" + (top + "\n\n" if top else "") +
           Q("%s <b>%s</b> / %s\n%s Up to <b>%d</b> radars at once · Instagram + Facebook + stories\n%s %s" %
             (E(p["emoji"]), esc(p["price"]), esc(p["per"]), E("TARGET"), plan_slots(pid), E("CLOCK"),
              "Lasts forever" if not p["days"] else "Lasts %d days from activation" % p["days"])) + "\n\n" +
           E("SELECT") + " <b>How to get it:</b> message the owner, pay, and send this ID:\n<code>%s</code>\n%s <i>You'll be activated right after — I'll ping you here.</i>\n\n" % (uid, E("BELL")) +
           (E("THUMB") + " <i>%s</i>\n\n" % esc(ptext("PLANS_NOTICE")) if ptext("PLANS_NOTICE").strip() not in ("", "-") else "") + FOOT())
    rows = []
    if url:
        rows.append([bt("SUPPORT", "Message the owner", "💬", "success", url=url)])
    rows.append([bt("BACK", "All plans", "⬅️", cb="plans"), HOME()])
    for o in OWNER_IDS:                                   # owner gets one-tap activation
        safe(send, int(o), "%s <b>Plan request</b> · %s <code>%s</code> wants <b>%s</b> (%s / %s)" %
             (E("DIAMOND"), esc(USERS.get(str(uid), {}).get("name", "")), uid, esc(p["name"]), esc(p["price"]), esc(p["per"])),
             {"inline_keyboard": [[bt("PLANS", "Activate %s" % p["name"].replace(" Plan", ""), "✅", "success", cb="ow:g:%s:%s" % (uid, pid))],
                                  [bt("USER", "Chat with them", "💬", url="tg://user?id=%s" % uid)]]})
    return show_text(chat_id, txt, {"inline_keyboard": rows}, q)


def myplan_screen(chat_id, uid, q=None):
    lvl, pid, slots = access_of(chat_id, uid)
    used = radars_of(uid)
    if lvl == "owner":
        body = "%s <b>Owner</b> — everything unlocked · %d radars running" % (E("CROWN"), used)
    elif lvl == "plan":
        s = sub_of(uid)
        p = PLAN[pid]
        body = "%s <b>%s</b>\n%s Radars: <b>%d / %d</b>\n%s %s" % (E(p["emoji"]), esc(p["name"]), E("TARGET"), used, slots, E("CLOCK"),
                                                                ("Expires " + esc(until_text(s))) if s.get("until") else "Never expires")
    elif lvl == "comp":
        body = "%s <b>Full access</b> (given by the owner)\n%s Radars: <b>%d / %d</b>" % (E("SPARKLE"), E("TARGET"), used, slots)
    else:
        left = max(0, cfg_int("FREE_CHECKS_PER_DAY", 3) - (FREE_USED.get(str(uid), ["", 0])[1] if FREE_USED.get(str(uid), [""])[0] == time.strftime("%Y%m%d") else 0))
        body = ("%s <b>No plan yet</b>\n%s Everything is locked — pick a plan to unlock checks + all radars" % (E("USER"), E("BAN")) if cfg_int("FREE_CHECKS_PER_DAY", 0) <= 0 else
                "%s <b>No plan</b>\n%s Free checks today: <b>%d</b>\n%s Radars need a plan" % (E("USER"), E("SEARCH"), left, E("TARGET")))
    txt = H("USER", "MY PLAN") + "\n\n" + Q(body) + "\n\n" + E("SHIELD") + " Your ID: <code>%s</code>\n\n" % uid + FOOT()
    rows = [[bt("PLANS", "Plans", "💎", "primary", cb="plans")]] if lvl in ("none", "plan") else []
    rows.append([HOME()])
    return show_text(chat_id, txt, {"inline_keyboard": rows}, q)


def need_plan(chat_id, uid, q=None, why="Radars are for subscribers."):
    return show_text(chat_id, plans_text(note("warn", "<b>%s</b> Pick a plan below." % why)), plans_kb(), q)


def subs_loop():
    """Hourly: 24 h reminders, expiry, and pausing radars of expired plans."""
    while True:
        time.sleep(60)
        try:
            subs_tick()
        except Exception:
            log(traceback.format_exc())


def subs_tick():
    now = time.time()
    if True:
        for uid, s in list(SUBS.items()):
            if not s.get("until"):
                continue
            p = PLAN.get(s["plan"], PLANS[0])
            if not s.get("warned") and 0 < s["until"] - now < 86400:
                s["warned"] = True
                save_soon()
                safe(send, int(uid), T("plan.reminder", plan=esc(p["name"]), left=short_dur(s["until"] - now)),
                     {"inline_keyboard": [[bt("PLANS", "Renew", "💎", "success", cb="buy:" + s["plan"])]]})
            if s["until"] <= now:
                revoke(uid)
                if access_of(0, uid)[0] in ("none",):
                    n = 0
                    with LOCK:
                        for t, m in W.items():
                            for k, e in list(m.items()):
                                for cid in [c for c, x in e["chats"].items() if str(x.get("by")) == str(uid)]:
                                    e["chats"].pop(cid, None)
                                    n += 1
                                if not e["chats"]:
                                    m.pop(k, None)
                    save_soon()
                    safe(send, int(uid), T("plan.ended", plan=esc(p["name"]), stopped=(" and %d radar%s stopped" % (n, "" if n == 1 else "s")) if n else ""),
                         {"inline_keyboard": [[bt("PLANS", "Plans", "💎", "success", cb="plans")]]})


def subs_screen(chat_id, q=None, msg=""):
    act = sorted(((u, s) for u, s in SUBS.items() if sub_of(u)), key=lambda x: x[1].get("until") or 9e12)
    counts = {p["id"]: sum(1 for _, s in act if s["plan"] == p["id"]) for p in PLANS}
    lines = ["%s %s: <b>%d</b>" % (E(p["emoji"]), p["name"].replace(" Plan", ""), counts[p["id"]]) for p in PLANS]
    lines.append("%s Users: <b>%d</b> · subscribers: <b>%d</b>" % (E("USER"), len(USERS), len(act)))
    rows = ["%s <code>%s</code> %s · %s" % (E(PLAN[s["plan"]]["emoji"]), u, esc(USERS.get(u, {}).get("name", "")), "∞" if not s.get("until") else short_dur(s["until"] - time.time()))
            for u, s in act[:25]]
    txt = (H("DIAMOND", "SUBSCRIPTIONS") + "\n\n" + (msg + "\n\n" if msg else "") + Q("\n".join(lines)) + "\n\n" +
           (Q("\n".join(rows)) if rows else "<i>No subscribers yet.</i>") + "\n\n" +
           E("SELECT") + " <i>Grant: send</i> <code>/grant ID plan</code> <i>(basic · standard · premium · lifetime) · revoke:</i> <code>/revoke ID</code>\n\n" + FOOT())
    kb = [[bt("PLUS", "Grant", "➕", "success", cb="ow:grant"), bt("BELL", "Broadcast", "📣", cb="ow:cast")], ow_back()]
    return show_text(chat_id, txt, {"inline_keyboard": kb}, q)


def broadcast(chat_id, text, who):
    ids = [u for u in USERS if who == "all" or sub_of(u)]
    ok = 0
    for u in ids:
        if safe(send, int(u), text):
            ok += 1
        time.sleep(0.05)
    safe(send, chat_id, note("ok", "Broadcast sent to <b>%d</b> of %d." % (ok, len(ids))))


# ═══════════════════════════════════════════════════════════════════════
#  EDITABLE PLANS  (Owner Panel → Plans & Prices) + PAYMENTS (Razorpay: UPI / cards / netbanking)
# ═══════════════════════════════════════════════════════════════════════
DEFAULT_PLANS = [
    {"id": "basic",    "emoji": "BRONZE",   "name": "Basic Plan",    "price": "$5",  "per": "weekly",   "days": 7,  "slots": 5,  "inr": 0, "usd": 5,  "on": True},
    {"id": "standard", "emoji": "SILVER",   "name": "Standard Plan", "price": "$10", "per": "Month",    "days": 30, "slots": 15, "inr": 0, "usd": 10, "on": True},
    {"id": "premium",  "emoji": "GOLD",     "name": "Premium Plan",  "price": "$20", "per": "Month",    "days": 30, "slots": 40, "inr": 0, "usd": 20, "on": True},
    {"id": "lifetime", "emoji": "LIFETIME", "name": "Lifetime Plan", "price": "$50", "per": "One Time", "days": 0,  "slots": 40, "inr": 0, "usd": 50, "on": True},
]
TEXT_DEFAULTS = {
    "PLANS_TITLE": "FACXSUITE SUBSCRIPTION PLANS",
    "PLANS_PERKS": "Access Facebook & Instagram monitoring, story monitoring, and available account assistance features.",
    "PLANS_NOTICE": "Charity Notice: 100% of subscription fees will be donated to orphanages and charitable causes to support those in need.",
    "PLANS_FOOTER": "Powered by FacxSuite",
}


def refresh_plans():
    """Defaults + the owner's edits (S['PLAN_CFG']) -> PLANS / PLAN, changed in place."""
    edits = S.get("PLAN_CFG") or {}
    new = []
    for d in DEFAULT_PLANS:
        p = dict(d)
        p.update({k: v for k, v in (edits.get(d["id"]) or {}).items() if k in d and k != "id"})
        new.append(p)
    PLANS[:] = new
    PLAN.clear()
    PLAN.update({p["id"]: p for p in PLANS})


def live_plans():
    return [p for p in PLANS if p.get("on", True)]


def ptext(k):
    return str(S.get(k) or cfg(k) or TEXT_DEFAULTS[k])


def notice_line():
    n = ptext("PLANS_NOTICE").strip()
    return "" if n in ("", "-") else E("THUMB") + " <i>%s</i>\n\n" % esc(n)


def rzp_keys():
    return cfg("RAZORPAY_KEY_ID").strip(), cfg("RAZORPAY_KEY_SECRET").strip()


def rzp_ready(p=None):
    kid, sec = rzp_keys()
    return bool(kid and sec and method_on("upi") and (p is None or int(p.get("inr") or 0) > 0))


def rzp(method, path, **kw):
    kid, sec = rzp_keys()
    r = requests.request(method, "https://api.razorpay.com/v1/" + path, auth=(kid, sec), timeout=20, **kw)
    try:
        j = r.json()
    except Exception:
        j = {}
    if r.status_code >= 400:
        raise RuntimeError((j.get("error") or {}).get("description") or "HTTP %s" % r.status_code)
    return j


PENDING = {}         # payment-link id -> {"uid", "plan", "amount", "created", "url"}
PAID = {}            # payment-link id -> {"uid", "plan", "amount", "at", "payment"}  (receipts; never granted twice)


def make_link(uid, pid):
    """Reuse an open link for the same person + plan (35 min), else create one."""
    p = PLAN[pid]
    now = time.time()
    for lid, x in PENDING.items():
        if x["uid"] == str(uid) and x["plan"] == pid and now - x["created"] < 1800 and x["amount"] == int(p["inr"]):
            return lid, x["url"]
    ref = "FS%s%s" % (str(uid)[-6:], hashlib.md5(("%s%s%s" % (uid, pid, now)).encode()).hexdigest()[:8].upper())
    j = rzp("POST", "payment_links", json={
        "amount": int(p["inr"]) * 100, "currency": "INR", "accept_partial": False, "reference_id": ref,
        "description": "%s — %s" % (BRAND, p["name"])[:2048], "expire_by": int(now + 35 * 60),
        "notes": {"telegram_id": str(uid), "plan": pid}, "reminder_enable": False,
        "notify": {"sms": False, "email": False}})
    PENDING[j["id"]] = {"uid": str(uid), "plan": pid, "amount": int(p["inr"]), "created": now, "url": j["short_url"], "ref": ref}
    save_soon()
    return j["id"], j["short_url"]


def settle(lid):
    """Payment link paid -> activate once, receipt to buyer, note to owners."""
    x = PENDING.pop(lid, None)
    if not x or lid in PAID:
        return
    p = PLAN.get(x["plan"]) or PLANS[0]
    s_ = grant(x["uid"], x["plan"], by="razorpay")
    PAID[lid] = {"uid": x["uid"], "plan": x["plan"], "amount": x["amount"], "at": time.time(), "ref": x.get("ref"),
                 "kind": x.get("kind", "upi"), "asset": x.get("paid_asset", "")}
    amt = ("$%g%s" % (x["amount"], (" · " + x["paid_asset"].strip()) if x.get("paid_asset") else "")) if x.get("kind") in ("crypto", "wallet") else "₹{:,}".format(int(x["amount"]))
    save_soon()
    safe(send, int(x["uid"]), T("pay.receipt", emoji=E(p["emoji"]), plan=esc(p["name"]), amount=esc(amt), ref=esc(x.get("ref") or lid),
                                 expiry=("Ends " + esc(until_text(s_))) if s_.get("until") else "Never expires"),
         {"inline_keyboard": [[bt("TARGET", TB("btn.startradar"), "🎯", "success", cb="ask:ban")], [HOME()]]})
    for o in OWNER_IDS:
        safe(send, int(o), "%s <b>%s received</b> · %s <code>%s</code> → <b>%s</b> (auto-activated)" % (
            E("DIAMOND"), esc(amt), esc(USERS.get(x["uid"], {}).get("name", "")), x["uid"], esc(p["name"])))


def check_link(lid):
    try:
        j = rzp("GET", "payment_links/" + lid)
    except Exception as e:
        log("razorpay check %s: %s" % (lid, e))
        return None
    st = j.get("status")
    if st == "paid":
        settle(lid)
    elif st in ("cancelled", "expired"):
        PENDING.pop(lid, None)
        save_soon()
    return st


def pay_loop():
    while True:
        time.sleep(15)
        if not PENDING:
            continue
        for lid, x in list(PENDING.items()):
            if time.time() - x["created"] > 40 * 60:
                PENDING.pop(lid, None)
                save_soon()
                continue
            if x.get("kind") == "crypto":
                if cb_token():
                    check_crypto(lid)
            elif all(rzp_keys()):
                check_link(lid)
            time.sleep(0.3)


def pay_screen(chat_id, uid, pid, q=None):
    p = PLAN[pid]
    try:
        lid, url = make_link(uid, pid)
    except Exception as e:
        log("razorpay link: %s" % e)
        return manual_buy_screen(chat_id, uid, pid, q, note("warn", "UPI / card checkout is unavailable right now — you can still buy from the owner."))
    txt = (H(p["emoji"], p["name"].upper()) + "\n\n" +
           Q("%s <b>₹%s</b> / %s%s\n%s Up to <b>%d</b> radars at once\n%s %s" %
             (E(p["emoji"]), "{:,}".format(int(p["inr"])), esc(p["per"]),
              "" if p["price"].startswith("₹") else "  <i>(%s)</i>" % esc(p["price"]), E("TARGET"), int(p["slots"]), E("CLOCK"),
              "Lasts forever" if not p["days"] else "Lasts %d days from activation" % p["days"])) + "\n\n" +
           E("BOLT") + " <b>Pay with UPI, card or netbanking</b> — your plan turns on <b>automatically</b> within seconds.\n" +
           E("SHIELD") + " <i>Secure checkout by Razorpay · link valid 30 min</i>\n\n" + FOOT())
    kb = {"inline_keyboard": [[bt("PLANS", "Pay ₹{:,}".format(int(p["inr"])), "💳", "success", url=url)],
                              [bt("REFRESH", "I've paid — check now", "🔄", "primary", cb="paychk:" + lid)],
                              [bt("BACK", "Other ways to pay", "⬅️", cb="buy:" + pid), HOME()]]}
    return show_text(chat_id, txt, kb, q)


# ── Payment methods: each can be switched on/off in Owner Panel → Payments ──
METHODS = {"upi": "UPI / Card (Razorpay)", "crypto": "Crypto (@CryptoBot)", "wallet": "Crypto wallet (TXID)", "manual": "Message the owner"}
METHOD_DEFAULT = {"upi": "1", "crypto": "1", "wallet": "0", "manual": "1"}


def method_on(m):
    return str(S.get("PAY_" + m.upper(), cfg("PAY_" + m.upper()) or METHOD_DEFAULT[m])) == "1"


def plan_usd(p):
    try:
        v = float(p.get("usd") or 0)
    except (TypeError, ValueError):
        v = 0
    if not v and str(p.get("price", "")).startswith("$"):
        try:
            v = float(re.sub(r"[^\d.]", "", p["price"]))
        except ValueError:
            v = 0
    return v


def cb_token():
    return cfg("CRYPTOBOT_TOKEN").strip()


def cb_api(method, **params):
    base = "https://testnet-pay.crypt.bot/api/" if cfg("CRYPTOBOT_TESTNET") == "1" else "https://pay.crypt.bot/api/"
    r = requests.post(base + method, headers={"Crypto-Pay-API-Token": cb_token()}, json=params, timeout=20)
    try:
        j = r.json()
    except Exception:
        j = {}
    if not j.get("ok"):
        raise RuntimeError((j.get("error") or {}).get("name") or "HTTP %s" % r.status_code)
    return j["result"]


def wallets():
    return [w for w in (S.get("WALLETS") or []) if w.get("address")]


def methods_for(p):
    out = []
    if method_on("upi") and all(rzp_keys()) and int(p.get("inr") or 0) > 0:
        out.append("upi")
    if method_on("crypto") and cb_token() and plan_usd(p) > 0:
        out.append("crypto")
    if method_on("wallet") and wallets() and plan_usd(p) > 0:
        out.append("wallet")
    if method_on("manual"):
        out.append("manual")
    return out


def make_crypto_invoice(uid, pid):
    p = PLAN[pid]
    usd = plan_usd(p)
    now = time.time()
    for lid, x in PENDING.items():
        if x.get("kind") == "crypto" and x["uid"] == str(uid) and x["plan"] == pid and now - x["created"] < 1800:
            return lid, x["url"]
    inv = cb_api("createInvoice", currency_type="fiat", fiat="USD", amount="%.2f" % usd,
                 accepted_assets=cfg("CRYPTOBOT_ASSETS") or "USDT,TON,BTC,ETH,LTC,BNB,TRX,USDC",
                 description=("%s — %s" % (BRAND, p["name"]))[:1024], payload="%s|%s" % (uid, pid), expires_in=1800,
                 allow_comments=False, allow_anonymous=False)
    lid = "cb_%s" % inv["invoice_id"]
    url = inv.get("bot_invoice_url") or inv.get("pay_url") or inv.get("mini_app_invoice_url")
    PENDING[lid] = {"kind": "crypto", "uid": str(uid), "plan": pid, "amount": usd, "created": now, "url": url,
                    "ref": "FS%s%s" % (str(uid)[-6:], str(inv["invoice_id"])[-6:])}
    save_soon()
    return lid, url


def check_crypto(lid):
    try:
        res = cb_api("getInvoices", invoice_ids=lid[3:])
        items = res.get("items") if isinstance(res, dict) else res
        inv = (items or [{}])[0]
    except Exception as e:
        log("cryptobot check %s: %s" % (lid, e))
        return None
    st = inv.get("status")
    if st == "paid":
        if lid in PENDING:
            PENDING[lid]["paid_asset"] = "%s %s" % (inv.get("paid_amount", ""), inv.get("paid_asset", ""))
        settle(lid)
    elif st == "expired":
        PENDING.pop(lid, None)
        save_soon()
    return st


def method_screen(chat_id, uid, pid, q=None):
    p = PLAN[pid]
    ms = methods_for(p)
    if not ms:
        return manual_buy_screen(chat_id, uid, pid, q)
    if len(ms) == 1:
        return open_method(chat_id, uid, pid, ms[0], q)
    usd = plan_usd(p)
    label = {"upi": ("UPI / Card · ₹{:,}".format(int(p.get("inr") or 0)), "💳"),
             "crypto": ("Crypto · $%s" % ("%g" % usd), "🪙"),
             "wallet": ("Crypto wallet · $%s" % ("%g" % usd), "👛"),
             "manual": ("Message the owner", "💬")}
    txt = (H(p["emoji"], p["name"].upper()) + "\n\n" +
           Q("%s <b>%s</b> / %s\n%s Up to <b>%d</b> radars at once\n%s %s" % (E(p["emoji"]), esc(p["price"]), esc(p["per"]), E("TARGET"), int(p["slots"]),
                                                                          E("CLOCK"), "Lasts forever" if not p["days"] else "Lasts %d days" % p["days"])) + "\n\n" +
           E("SELECT") + " <b>How would you like to pay?</b>\n\n" + FOOT())
    kb = [[bt("PLANS", label[m][0], label[m][1], "success" if m in ("upi", "crypto") else None, cb="pm:%s:%s" % (m, pid))] for m in ms]
    kb.append([bt("BACK", "All plans", "⬅️", cb="plans"), HOME()])
    return show_text(chat_id, txt, {"inline_keyboard": kb}, q)


def open_method(chat_id, uid, pid, m, q=None):
    if m not in methods_for(PLAN[pid]):
        return method_screen(chat_id, uid, pid, q)
    if m == "upi":
        return pay_screen(chat_id, uid, pid, q)
    if m == "crypto":
        return crypto_screen(chat_id, uid, pid, q)
    if m == "wallet":
        return wallet_screen(chat_id, uid, pid, q)
    return manual_buy_screen(chat_id, uid, pid, q)


def crypto_screen(chat_id, uid, pid, q=None):
    p = PLAN[pid]
    try:
        lid, url = make_crypto_invoice(uid, pid)
    except Exception as e:
        log("cryptobot invoice: %s" % e)
        return manual_buy_screen(chat_id, uid, pid, q, note("warn", "Crypto checkout is unavailable right now — you can still buy from the owner."))
    txt = (H(p["emoji"], p["name"].upper()) + "\n\n" +
           Q("%s <b>$%s</b> in crypto\n%s %s\n%s Up to <b>%d</b> radars" % (E(p["emoji"]), "%g" % plan_usd(p), E("BOLT"),
                                                                       esc((cfg("CRYPTOBOT_ASSETS") or "USDT, TON, BTC, ETH, LTC, BNB, TRX, USDC").replace(",", ", ")),
                                                                       E("TARGET"), int(p["slots"]))) + "\n\n" +
           E("BOLT") + " <b>Pay inside Telegram with @CryptoBot</b> — your plan turns on <b>automatically</b> right after.\n" +
           E("SHIELD") + " <i>Invoice valid 30 min</i>\n\n" + FOOT())
    kb = {"inline_keyboard": [[bt("PLANS", "Pay $%s with crypto" % ("%g" % plan_usd(p)), "🪙", "success", url=url)],
                              [bt("REFRESH", "I've paid — check now", "🔄", "primary", cb="paychk:" + lid)],
                              [bt("BACK", "Other ways to pay", "⬅️", cb="buy:" + pid), HOME()]]}
    return show_text(chat_id, txt, kb, q)


WREQ = {}            # request id -> {"uid", "plan", "txid", "wallet", "at"}


def wallet_screen(chat_id, uid, pid, q=None):
    p = PLAN[pid]
    ws = wallets()
    lines = ["%s <b>%s</b>\n<code>%s</code>" % (E("LINK"), esc(w.get("name", "Wallet")), esc(w["address"])) for w in ws]
    pending[(chat_id, uid)] = "txid:" + pid
    txt = (H(p["emoji"], p["name"].upper()) + "\n\n" +
           Q("%s Send exactly <b>$%s</b> to one of these:\n\n%s" % (E("DIAMOND"), "%g" % plan_usd(p), "\n\n".join(lines))) + "\n\n" +
           E("SELECT") + " <b>Then send me the transaction ID (TXID / hash)</b> here. Your plan turns on as soon as the owner confirms it.\n" +
           E("WARN") + " <i>Use the right network for each address.</i>\n\n" + FOOT())
    return show_text(chat_id, txt, {"inline_keyboard": [[bt("BACK", "Other ways to pay", "⬅️", cb="buy:" + pid), HOME()]]}, q)


def wallet_txid(msg, chat_id, uid, pid):
    pending.pop((chat_id, uid), None)
    text = (msg.get("text") or "").strip()
    tx = re.search(r"[A-Za-z0-9]{40,100}", text)
    if not tx or pid not in PLAN:
        return send(chat_id, T("pay.txid.bad"),
                    {"inline_keyboard": [[bt("PLANS", "Try again", "🔄", cb="pm:wallet:" + pid)]]})
    if any(r["txid"] == tx.group(0) for r in WREQ.values()):
        return send(chat_id, note("info", "That transaction was already sent — the owner is checking it."))
    rid = hashlib.md5(tx.group(0).encode()).hexdigest()[:10]
    WREQ[rid] = {"uid": str(uid), "plan": pid, "txid": tx.group(0), "at": time.time()}
    save_soon()
    p = PLAN[pid]
    for o in OWNER_IDS:
        safe(send, int(o), "%s <b>Crypto payment to confirm</b>\n%s <code>%s</code> → <b>%s</b> ($%s)\nTXID: <code>%s</code>" % (
            E("DIAMOND"), esc(USERS.get(str(uid), {}).get("name", "")), uid, esc(p["name"]), "%g" % plan_usd(p), esc(tx.group(0))),
            {"inline_keyboard": [[bt("PLANS", "Approve", "✅", "success", cb="ow:wa:" + rid), bt("STOP", "Reject", "✖️", "danger", cb="ow:wr:" + rid)]]})
    return send(chat_id, T("pay.txid.ok"), back_kb())


def wallets_screen(chat_id, q=None, msg=""):
    ws = S.get("WALLETS") or []
    lines = ["%s <b>%s</b> · <code>%s</code>" % (E("LINK"), esc(w.get("name", "")), esc(w.get("address", ""))) for w in ws]
    txt = (H("LINK", "CRYPTO WALLETS") + "\n\n" + (msg + "\n\n" if msg else "") + Q("\n".join(lines) or "<i>none yet</i>") + "\n\n" +
           E("SELECT") + " <i>Buyers send to one of these and paste the TXID — you approve with one tap.</i>\n\n" + FOOT())
    kb = [[bt("STOP", "Remove " + w.get("name", "")[:24], "🗑", "danger", cb="ow:wd:%d" % i)] for i, w in enumerate(ws)]
    kb += [[bt("PLUS", "Add wallet", "➕", "success", cb="ow:wadd")], [bt("BACK", "Payments", "⬅️", cb="ow:pay")]]
    return show_text(chat_id, txt, {"inline_keyboard": kb}, q)


# ── Owner Panel: Payments + Plans & Prices ──
def payments_screen(chat_id, q=None, msg=""):
    kid, sec = rzp_keys()
    ready = [p for p in live_plans() if int(p.get("inr") or 0) > 0]
    inr_total = sum(x["amount"] for x in PAID.values() if x.get("kind", "upi") == "upi")
    usd_total = sum(x["amount"] for x in PAID.values() if x.get("kind") in ("crypto", "wallet"))
    onoff = lambda m: "🟢 ON" if method_on(m) else "⚪ OFF"
    lines = [kv("UPI / Card", "%s · %s" % (onoff("upi"), ("key " + kid[:12] + "…") if kid and sec else "keys not set")),
             kv("Crypto (@CryptoBot)", "%s · %s" % (onoff("crypto"), "token set" + (" (testnet)" if cfg("CRYPTOBOT_TESTNET") == "1" else "") if cb_token() else "token not set")),
             kv("Crypto wallet (TXID)", "%s · %d wallet(s)" % (onoff("wallet"), len(wallets()))),
             kv("Message the owner", onoff("manual")),
             kv("Plans with a ₹ price", "%d / %d" % (len(ready), len(live_plans()))),
             kv("Received", "₹{:,} + ${:g} · {} payments · {} waiting".format(int(inr_total), usd_total, len(PAID), len(PENDING) + len(WREQ)))]
    recent = sorted(PAID.items(), key=lambda kv_: kv_[1]["at"], reverse=True)[:8]
    rows = ["%s %s · <code>%s</code> %s · %s" % (E(PLAN.get(x["plan"], PLANS[0])["emoji"]),
                                              ("$%g" % x["amount"]) if x.get("kind") in ("crypto", "wallet") else "₹{:,}".format(int(x["amount"])),
                                              x["uid"], esc(USERS.get(x["uid"], {}).get("name", "")), tz_date(x["at"])) for _, x in recent]
    warn = ""
    if method_on("upi") and not (kid and sec):
        warn = "\n\n" + note("warn", "UPI is ON but Razorpay keys aren't set — buyers won't see UPI until you add them.")
    elif method_on("upi") and not ready:
        warn = "\n\n" + note("warn", "Set a ₹ amount on your plans (Plans &amp; Prices) — UPI only shows for plans that have one.")
    elif method_on("crypto") and not cb_token():
        warn = "\n\n" + note("warn", "Crypto is ON but there's no @CryptoBot token — open @CryptoBot → Crypto Pay → Create App, then tap CryptoBot token.")
    if not any(methods_for(p) for p in live_plans()):
        warn += "\n\n" + note("err", "No payment method is available — buyers get the manual flow.")
    txt = (H("DIAMOND", "PAYMENTS") + "\n\n" + (msg + "\n\n" if msg else "") + Q("\n".join(lines)) +
           ("\n\n" + Q("\n".join(rows)) if rows else "") + warn + "\n\n" +
           E("SELECT") + " <i>Razorpay → Settings → API Keys → Generate. Test keys (rzp_test_…) work for trying it out.</i>\n\n" + FOOT())
    sw = lambda m, label: bt("PLAY" if not method_on(m) else "STOP", "%s: %s" % (label, "ON" if method_on(m) else "OFF"), "",
                             "success" if method_on(m) else None, cb="ow:sw:" + m)
    kb = [[sw("upi", "UPI"), sw("crypto", "Crypto")], [sw("wallet", "Wallet"), sw("manual", "Message owner")],
          [bt("SESSION", "Razorpay keys", "🔑", "primary", cb="ow:rzkeys"), bt("TEST", "Test", "🧪", cb="ow:rztest")],
          [bt("SESSION", "CryptoBot token", "🪙", "primary", cb="ow:cbtok"), bt("TEST", "Test", "🧪", cb="ow:cbtest")],
          [bt("LINK", "Crypto wallets", "👛", cb="ow:wallets")],
          [bt("PLANS", "Plans & Prices", "💎", "success", cb="ow:plans")], ow_back()]
    return show_text(chat_id, txt, {"inline_keyboard": kb}, q)


def plans_editor(chat_id, q=None, msg=""):
    lines = []
    for p in PLANS:
        lines.append("%s <b>%s</b> %s\n   %s / %s · ₹%s · $%s · %s · %d radars" % (
            E(p["emoji"]), esc(p["name"]), "" if p.get("on", True) else "<i>(hidden)</i>", esc(p["price"]), esc(p["per"]),
            int(p.get("inr") or 0) or "—", ("%g" % plan_usd(p)) if plan_usd(p) else "—", "forever" if not p["days"] else "%d days" % p["days"], int(p["slots"])))
    txt = (H("DIAMOND", "PLANS & PRICES") + "\n\n" + (msg + "\n\n" if msg else "") + Q("\n".join(lines)) + "\n\n" +
           E("SELECT") + " <i>Tap a plan to edit it. Texts = the title, perks, notice and footer of the plans message.</i>\n\n" + FOOT())
    kb = [[bt(p["emoji"], "Edit " + p["name"].replace(" Plan", ""), "", cb="ow:pe:" + p["id"]),
           bt("STOP" if p.get("on", True) else "PLAY", "Hide" if p.get("on", True) else "Show", "", cb="ow:pt:" + p["id"])] for p in PLANS]
    kb += [[bt("LIST", "Edit texts", "📝", cb="ow:ptext"), bt("REFRESH", "Reset all", "♻️", "danger", cb="ow:preset")],
           [bt("BACK", "Payments", "⬅️", cb="ow:pay")]]
    return show_text(chat_id, txt, {"inline_keyboard": kb}, q)


def edit_plan_prompt(chat_id, pid, q=None):
    p = PLAN[pid]
    pending[(chat_id, chat_id)] = "ow:pedit:" + pid
    body = ("Send the new values, one per line (leave a line out to keep it):\n\n"
            "<code>name: %s\nprice: %s\nper: %s\ninr: %d\nusd: %g\ndays: %d\nradars: %d</code>\n\n"
            "<i>price/per = what buyers see · inr = UPI amount (Razorpay) · usd = crypto amount · days 0 = forever</i>" %
            (esc(p["name"]), esc(p["price"]), esc(p["per"]), int(p.get("inr") or 0), plan_usd(p), int(p["days"]), int(p["slots"])))
    return show_text(chat_id, H(p["emoji"], "EDIT " + p["name"].upper()) + "\n\n" + Q(body),
                     {"inline_keyboard": [[bt("CANCEL", "Cancel", "✖️", "danger", cb="ow:plans")]]}, q)


def apply_plan_edit(pid, text):
    cur = dict((S.get("PLAN_CFG") or {}).get(pid) or {})
    changed = []
    for line in text.splitlines():
        if ":" not in line:
            continue
        k, v = [x.strip() for x in line.split(":", 1)]
        k = {"radars": "slots", "amount": "inr", "₹": "inr", "duration": "days"}.get(k.lower(), k.lower())
        if k in ("name", "price", "per") and v:
            cur[k] = v[:40]
            changed.append(k)
        elif k in ("inr", "days", "slots", "usd"):
            try:
                n = int(float(re.sub(r"[^\d.]", "", v) or "x"))
                if k == "usd":
                    cur[k] = max(0.0, min(float(re.sub(r"[^\d.]", "", v)), 100000.0))
                else:
                    cur[k] = max(0, min(n, 10 ** 7 if k == "inr" else 3650 if k == "days" else 10000))
                changed.append(k)
            except ValueError:
                pass
    cfgp = dict(S.get("PLAN_CFG") or {})
    cfgp[pid] = cur
    set_s("PLAN_CFG", cfgp)
    return changed


# ═══════════════════════════════════════════════════════════════════════
#  CONNECTIONS  ·  members forward their alerts to their own Discord webhooks + Telegram channels
# ═══════════════════════════════════════════════════════════════════════
DEST = {}            # uid -> {"discord": [url, …], "channels": [{"id": -100…, "title": "…"}]}
MAX_DEST = 3
BOT_ID = 0
WEBHOOK_RE = re.compile(r"(?:https?://)?(?:(?:canary|ptb)\.)?discord(?:app)?\.com/api(?:/v\d+)?/webhooks/(\d{15,25})/([\w-]{20,})", re.I)


def dest_of(uid):
    return DEST.setdefault(str(uid), {"discord": [], "channels": []})


def parse_webhook(text):
    m = WEBHOOK_RE.search(re.sub(r"\s+", "", text or ""))
    return "https://discord.com/api/webhooks/%s/%s" % (m.group(1), m.group(2)) if m else ""


def html_to_discord(html):
    t = re.sub(r'<tg-emoji[^>]*>(.*?)</tg-emoji>', r"\1", html or "")
    t = re.sub(r'<a href="([^"]+)">(.*?)</a>', r"[\2](\1)", t)
    t = re.sub(r"</?b>", "**", t)
    t = re.sub(r"</?i>", "*", t)
    t = re.sub(r"</?code>", "`", t)
    t = re.sub(r"<blockquote>(.*?)</blockquote>", lambda m: "\n".join("> " + l for l in m.group(1).split("\n")), t, flags=re.S)
    t = re.sub(r"<[^>]+>", "", t)
    import html as _h
    return _h.unescape(t).strip()


def discord_post(url, png, caption, color):
    text = html_to_discord(caption)
    title, _, rest = text.partition("\n")
    title = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", title.replace("**", "").replace("*", ""))   # embed titles don't render markdown
    payload = {"username": BRAND, "embeds": [{"title": title[:250], "description": rest.strip()[:3900], "color": color,
                                              "image": {"url": "attachment://card.jpg"}, "footer": {"text": "%s · %s" % (BRAND, ptext("PLANS_FOOTER"))}}],
               "attachments": [{"id": 0, "filename": "card.jpg"}]}
    for attempt in range(3):
        try:
            r = requests.post(url, data={"payload_json": json.dumps(payload)}, files={"files[0]": ("card.jpg", png, "image/jpeg")}, timeout=15)
        except Exception as e:
            log("discord relay: %s" % e)
            return "error"
        if r.status_code in (200, 204):
            return "ok"
        if r.status_code in (401, 404):
            return "dead"
        if r.status_code == 429:
            try:
                time.sleep(min(float(r.json().get("retry_after", 2)), 5))
            except Exception:
                time.sleep(2)
            continue
        log("discord relay HTTP %s: %s" % (r.status_code, r.text[:120]))
        return "error"
    return "error"


def relay(uid, png, caption, color=0xF43F5E):
    """Copy one alert to everything this member connected (only while they have access)."""
    if not has_access(0, uid) or str(uid) not in DEST:
        return
    d = dest_of(uid)
    for url in list(d["discord"]):
        if discord_post(url, png, caption, color) == "dead":
            d["discord"].remove(url)
            save_soon()
            safe(send, int(uid), note("warn", "A Discord webhook was deleted on Discord's side, so I removed it from your connections."))
    for ch in list(d["channels"]):
        try:
            tg("sendPhoto", files={"photo": ("card.jpg", png, "image/jpeg")}, chat_id=ch["id"], caption=caption, parse_mode="HTML")
        except Exception as e:
            log("channel relay %s: %s" % (ch["id"], e))
            if re.search(r"not enough rights|chat not found|kicked|forbidden", str(e), re.I):
                d["channels"].remove(ch)
                save_soon()
                safe(send, int(uid), note("warn", "I lost access to <b>%s</b> (removed or not admin), so I disconnected it." % esc(ch.get("title", ch["id"]))))


def conn_screen(chat_id, uid, q=None, msg=""):
    if not has_access(chat_id, uid):
        return teaser(chat_id, uid, q=q)
    d = dest_of(uid)
    lines = ["%s <b>Discord</b> · webhook …%s" % (E("LINK"), esc(u[-6:])) for u in d["discord"]] + \
            ["%s <b>Telegram</b> · %s" % (E("TRACK"), esc(c.get("title") or c["id"])) for c in d["channels"]]
    txt = (H("LINK", "CONNECTIONS") + "\n\n" + (msg + "\n\n" if msg else "") +
           Q("\n".join(lines) if lines else E("SPARKLE") + " Nothing connected yet.") + "\n\n" +
           E("SELECT") + " <i>Every alert from your radars is also posted to these — up to %d Discord webhooks and %d Telegram channels.</i>\n\n" % (MAX_DEST, MAX_DEST) + FOOT())
    kb = [[bt("STOP", "Remove Discord …%s" % u[-6:], "🗑", "danger", cb="cx:d:%d" % i)] for i, u in enumerate(d["discord"])]
    kb += [[bt("STOP", "Remove %s" % (c.get("title") or c["id"])[:28], "🗑", "danger", cb="cx:c:%d" % i)] for i, c in enumerate(d["channels"])]
    kb += [[bt("LINK", "Add Discord webhook", "🔗", "primary", cb="cx:adddc"), bt("TRACK", "Add Telegram channel", "📣", "primary", cb="cx:addtg")],
           [bt("TEST", "Send test alert", "🧪", cb="cx:test")], [HOME()]]
    return show_text(chat_id, txt, {"inline_keyboard": kb}, q)


def conn_callback(q, chat_id, uid, a):
    if not has_access(chat_id, uid):
        return teaser(chat_id, uid, q=q)
    d = dest_of(uid)
    if a.startswith("d:") or a.startswith("c:"):
        i = int(a[2:])
        lst = d["discord"] if a[0] == "d" else d["channels"]
        if i < len(lst):
            lst.pop(i)
            save_soon()
        return conn_screen(chat_id, uid, q, note("ok", "Disconnected."))
    if a == "adddc":
        if len(d["discord"]) >= MAX_DEST:
            return conn_screen(chat_id, uid, q, note("warn", "You already have %d webhooks — remove one first." % MAX_DEST))
        pending[(chat_id, uid)] = "conn:dc"
        return show_text(chat_id, H("LINK", "ADD DISCORD WEBHOOK") + "\n\n" +
                         Q("1. Discord → your channel → <b>Edit Channel → Integrations → Webhooks → New Webhook</b>\n2. <b>Copy Webhook URL</b>\n3. Paste it here"),
                         {"inline_keyboard": [[bt("CANCEL", "Cancel", "✖️", "danger", cb="cx:home")]]}, q)
    if a == "addtg":
        if len(d["channels"]) >= MAX_DEST:
            return conn_screen(chat_id, uid, q, note("warn", "You already have %d channels — remove one first." % MAX_DEST))
        pending[(chat_id, uid)] = "conn:tg"
        return show_text(chat_id, H("TRACK", "ADD TELEGRAM CHANNEL") + "\n\n" +
                         Q("1. Add <b>@%s</b> to your channel as <b>admin</b> (with “Post messages”)\n2. Send the channel's <code>@username</code> here — or <b>forward any post</b> from it (works for private channels)" % esc(BOT_USERNAME)),
                         {"inline_keyboard": [[bt("CANCEL", "Cancel", "✖️", "danger", cb="cx:home")]]}, q)
    if a == "test":
        png = render_card_raw("sample.account", {"fullName": "Sample Account", "followers": "48,210", "following": "312", "posts": "86"}, "banned",
                              {"label": "Test Alert", "sub": "TEST ALERT", "tat": "3h 12m", "by": DB["names"].get(str(uid), ""), "ticket": "#FS-TEST1"})
        cap = "%s <b>TEST ALERT</b> — your connection works\n\n%s\n\n%s" % (E("TEST"), Q(E("SPARKLE") + " Real alerts from your radars will look like this here."), FOOT())
        relay(uid, png, cap, 0x8B84FA)
        return conn_screen(chat_id, uid, q, note("ok", "Test alert sent to all your connections."))
    return conn_screen(chat_id, uid, q)


def conn_input(msg, chat_id, uid, kind):
    pending.pop((chat_id, uid), None)
    d = dest_of(uid)
    text = (msg.get("text") or msg.get("caption") or "").strip()
    if kind == "dc":
        url = parse_webhook(text)
        if not url:
            return conn_screen(chat_id, uid, msg=note("err", "That isn't a Discord webhook link (<code>https://discord.com/api/webhooks/…</code>)."))
        delete_msg(chat_id, msg["message_id"])
        try:
            r = requests.get(url, timeout=10)
            if r.status_code in (401, 404):
                return conn_screen(chat_id, uid, msg=note("err", "Discord says that webhook doesn't exist — create a new one and paste it again."))
        except Exception:
            pass
        if url not in d["discord"]:
            d["discord"].append(url)
        save_soon()
        png = render_card_raw("sample.account", {"fullName": "Sample Account", "followers": "48,210", "following": "312", "posts": "86"}, "banned",
                              {"label": "Connected", "sub": "CONNECTED", "tat": "—", "by": DB["names"].get(str(uid), "")})
        ok = discord_post(url, png, "%s <b>%s connected</b>\nAlerts from your radars will be posted here." % (E("VERIFIED"), esc(BRAND)), 0x34D399)
        return conn_screen(chat_id, uid, msg=note("ok", "Discord connected — %s." % ("a welcome message was posted there" if ok == "ok" else "Discord is busy right now, alerts will still go through")))
    # Telegram channel
    origin = msg.get("forward_origin") or {}
    ch = (origin.get("chat") or msg.get("forward_from_chat") or {}).get("id")
    if not ch:
        m = re.search(r"(@[A-Za-z0-9_]{4,32}|-100\d{6,15})", text) or re.search(r"t\.me/([A-Za-z0-9_]{4,32})", text)
        ch = (m.group(1) if m.group(1).startswith(("@", "-")) else "@" + m.group(1)) if m else None
    if not ch:
        return conn_screen(chat_id, uid, msg=note("err", "Send the channel's @username, or forward a post from it."))
    try:
        info = tg("getChat", chat_id=ch)
        me = tg("getChatMember", chat_id=info["id"], user_id=BOT_ID)
        if me.get("status") != "administrator" or me.get("can_post_messages") is False:
            return conn_screen(chat_id, uid, msg=note("err", "Make me an <b>admin</b> of <b>%s</b> with “Post messages”, then try again." % esc(info.get("title", ch))))
        them = tg("getChatMember", chat_id=info["id"], user_id=uid)
        if them.get("status") not in ("creator", "administrator"):
            return conn_screen(chat_id, uid, msg=note("err", "Only an admin of that channel can connect it."))
    except Exception as e:
        return conn_screen(chat_id, uid, msg=note("err", "I can't see that channel — add me as admin first. (%s)" % esc(str(e)[:60])))
    if not any(c["id"] == info["id"] for c in d["channels"]):
        d["channels"].append({"id": info["id"], "title": info.get("title", "")})
    save_soon()
    safe(send, info["id"], "%s <b>%s connected</b> — alerts will be posted here." % (E("VERIFIED"), esc(BRAND)))
    return conn_screen(chat_id, uid, msg=note("ok", "<b>%s</b> connected." % esc(info.get("title", ""))))


# ═══════════════════════════════════════════════════════════════════════
#  OWNER PANEL
# ═══════════════════════════════════════════════════════════════════════
MODE_NAME = {"public": "🌐 No-session (sessions only as last resort)", "never": "🚫 Sessions off (Story Radar only)", "normal": "🔑 Sessions first"}


def owner_home(chat_id, q=None, msg=""):
    cool = public_cooling()
    lines = [kv("Radars", "%d bans · %d unbans · %d posts · %d stories" % (len(W["ban"]), len(W["unban"]), len(W["post"]), len(W["story"]))),
             kv("Caught", "%d bans · %d unbans · %d posts · %d stories" % (STATS.get("bans", 0), STATS.get("unbans", 0), STATS.get("posts", 0), STATS.get("stories", 0))),
             kv("Mode", MODE_NAME[SESSION_MODE]),
             kv("Speed", "every ~%ds · max %s checks/min" % (int(radar_interval()), cfg("IG_BUDGET_PM"))),
             kv("Access", "%d sessions · proxy %s · FB cookie %s" % (len(IG_SESSIONIDS), "on" if PROXY_URL else "off", "set" if cfg("FB_COOKIE") else "none")),
             kv("Users", "%d total · %d subscribers · %d free passes · %d groups" % (len(USERS), sum(1 for u in SUBS if sub_of(u)),
                                                                                 len(S.get("ALLOW_USERS") or []), len(S.get("ALLOW_GROUPS") or [])))]
    if cool:
        lines.append(E("LOADING") + " <i>Instagram asked us to slow down — public checks resume in %s</i>" % short_dur(cool))
    txt = H("CROWN", "OWNER PANEL") + "\n\n" + (msg + "\n\n" if msg else "") + Q("\n".join(lines)) + "\n\n" + FOOT()
    kb = {"inline_keyboard": [
        [bt("SESSION", "Sessions", "🔑", cb="ow:sess"), bt("GEAR", "Mode", "⚙️", cb="ow:mode")],
        [bt("LINK", "Proxy", "🌐", cb="ow:proxy"), bt("LINK", "FB Cookie", "🍪", cb="ow:fb")],
        [bt("PLANS", "Subscriptions", "💎", "success", cb="ow:subs"), bt("DIAMOND", "Payments", "💳", "success", cb="ow:pay")],
        [bt("USER", "Users", "👥", cb="ow:users"), bt("CLOCK", "Speed", "⏱", cb="ow:speed")],
        [bt("TEST", "Diagnose", "🩺", cb="ow:diag"), bt("SPARKLE", "Emojis", "💎", cb="ow:emoji")],
        [bt("LIST", "Backup", "📦", cb="ow:bak"), bt("LIST", "Restore", "📥", cb="ow:rest")],
        [bt("REFRESH", "Refresh", "🔄", cb="ow:home"), HOME()]]}
    return show_text(chat_id, txt, kb, q)


def ow_back():
    return [bt("BACK", "Owner Panel", "⬅️", cb="ow:home")]


def sessions_screen(chat_id, q=None, msg=""):
    now = time.time()
    rows = ["%s <b>#%d</b> <code>%s</code> %s" % (E("SHIELD"), i + 1, esc(mask_sid(s)), "🔴 resting" if SID_DEAD.get(s, 0) > now else "🟢")
            for i, s in enumerate(IG_SESSIONIDS)]
    txt = (H("SHIELD", "INSTAGRAM SESSIONS") + "\n\n" + (msg + "\n\n" if msg else "") + Q("\n".join(rows) or "<i>none — only Story Radar truly needs one</i>") +
           "\n\n" + Q(E("SPARKLE") + " Get one: log into Instagram in a desktop browser → F12 → Application → Cookies → copy <code>sessionid</code>. Use a spare account.") + "\n\n" + FOOT())
    kb = [[bt("TEST", "Test #%d" % (i + 1), "🧪", cb="ow:st:%d" % i), bt("STOP", "Delete #%d" % (i + 1), "🗑", "danger", cb="ow:sd:%d" % i)] for i in range(len(IG_SESSIONIDS))]
    kb += [[bt("PLUS", "Add Session", "➕", "success", cb="ow:sadd")], ow_back()]
    return show_text(chat_id, txt, {"inline_keyboard": kb}, q)


def test_session(sid):
    try:
        r = requests.get("https://i.instagram.com/api/v1/accounts/current_user/?edit=true", headers=dict(APP_HEADERS(), Cookie="sessionid=" + sid),
                         timeout=12, proxies=PROXIES, allow_redirects=False)
        if r.status_code == 200 and "user" in r.text:
            return "🟢 working · @" + ((r.json().get("user") or {}).get("username", ""))
        return "🔴 HTTP %s (expired or blocked)" % r.status_code
    except Exception as e:
        return "⚠️ %s" % str(e)[:50]


def users_screen(chat_id, q=None, msg=""):
    us = S.get("ALLOW_USERS") or []
    gs = S.get("ALLOW_GROUPS") or []
    lines = ["%s <code>%s</code> %s" % (E("USER"), u, esc(DB["names"].get(u, ""))) for u in us] + ["%s group <code>%s</code>" % (E("TRACK"), g) for g in gs]
    txt = (H("USER", "WHO CAN USE IT") + "\n\n" + (msg + "\n\n" if msg else "") + Q("\n".join(lines) or "<i>only you</i>") + "\n\n" +
           E("SELECT") + " <i>Add people by Telegram ID (they get it with /id). In a group, send /allowgroup there.</i>\n\n" + FOOT())
    kb = [[bt("STOP", "Remove %s" % (DB["names"].get(u) or u), "🗑", "danger", cb="ow:ur:" + u)] for u in us]
    kb += [[bt("STOP", "Remove group %s" % g, "🗑", "danger", cb="ow:gr:" + g)] for g in gs]
    kb += [[bt("PLUS", "Allow user", "➕", "success", cb="ow:uadd")], ow_back()]
    return show_text(chat_id, txt, {"inline_keyboard": kb}, q)


OWNER_PROMPTS = {
    "sadd": ("SESSION", "ADD SESSION", "Send the <code>sessionid</code> value (or the whole cookie line)."),
    "proxy": ("LINK", "PROXY", "Send <code>http://user:pass@host:port</code> (or <code>host port user pass</code>), or <code>off</code>."),
    "fb": ("LINK", "FACEBOOK COOKIE", "Send <code>c_user=…; xs=…</code> from a logged-in browser, or <code>off</code>."),
    "uadd": ("USER", "ALLOW USER", "Send their Telegram ID (they get it by sending /id to me). Several = one per line."),
    "speed": ("CLOCK", "SPEED", "Send <code>SECONDS BUDGET</code> — e.g. <code>40 30</code> = each target every 40 s at most, max 30 checks a minute."),
    "diag": ("TEST", "DIAGNOSE", "Send an @username or Facebook link to test."),
    "emoji": ("SPARKLE", "EMOJIS", "Send <code>NAME ID</code> per line, e.g. <code>TARGET 5319160079465857105</code>\nButtons use <code>BTN_NAME</code>. Names: " +
              ", ".join(sorted(k for k in EMOJI_FALLBACK)) + "."),
    "rest": ("LIST", "RESTORE", "Send the <b>facxsuite_data.json</b> file."),
    "rzkeys": ("SESSION", "RAZORPAY KEYS", "Send both on two lines:\n<code>rzp_live_XXXXXXXX\nYOUR_KEY_SECRET</code>\n(Razorpay Dashboard → Settings → API Keys). I delete your message right away."),
    "cbtok": ("SESSION", "CRYPTOBOT TOKEN", "Open <b>@CryptoBot → Crypto Pay → Create App</b>, copy the API token and send it here (I delete your message).\nAdd <code>testnet</code> after it to use @CryptoTestnetBot."),
    "wadd": ("LINK", "ADD WALLET", "Send <code>name | address</code> — e.g.\n<code>USDT (TRC20) | TXyz…</code>\n<code>BTC | bc1q…</code>"),
    "ptext": ("LIST", "PLANS TEXTS", "Send any of these lines (one per line):\n<code>title: …\nperks: …\nnotice: …\nfooter: …</code>\nUse <code>notice: -</code> to hide the notice."),
    "grant": ("DIAMOND", "GRANT PLAN", "Send <code>ID plan</code> — plan: basic · standard · premium · lifetime. Several = one per line."),
    "cast": ("BELL", "BROADCAST", "Send the message. Start it with <code>subs:</code> to send only to subscribers, otherwise it goes to everyone who started the bot."),
}


def owner_callback(q, chat_id, a):
    if a == "home":
        return owner_home(chat_id, q)
    if a == "sess":
        return sessions_screen(chat_id, q)
    if a.startswith("st:"):
        i = int(a[3:])
        return sessions_screen(chat_id, q, note("info", "#%d: %s" % (i + 1, esc(test_session(IG_SESSIONIDS[i])))) if i < len(IG_SESSIONIDS) else "")
    if a.startswith("sd:"):
        i = int(a[3:])
        lst = list(IG_SESSIONIDS)
        if i < len(lst):
            lst.pop(i)
            set_s("IG_SESSIONIDS", lst)
        return sessions_screen(chat_id, q, note("ok", "Deleted."))
    if a == "mode":
        set_s("SESSION_MODE", {"public": "never", "never": "normal", "normal": "public"}[SESSION_MODE])
        return owner_home(chat_id, q, note("ok", "Mode: <b>%s</b>" % MODE_NAME[SESSION_MODE]))
    if a == "users":
        return users_screen(chat_id, q)
    if a == "subs":
        return subs_screen(chat_id, q)
    if a == "pay":
        return payments_screen(chat_id, q)
    if a.startswith("sw:") and a[3:] in METHODS:
        m = a[3:]
        set_s("PAY_" + m.upper(), "0" if method_on(m) else "1")
        return payments_screen(chat_id, q, note("ok", "%s is now <b>%s</b>." % (METHODS[m], "ON" if method_on(m) else "OFF")))
    if a == "cbtest":
        if not cb_token():
            return payments_screen(chat_id, q, note("err", "Add the @CryptoBot token first."))
        try:
            me = cb_api("getMe")
            return payments_screen(chat_id, q, note("ok", "@CryptoBot app <b>%s</b> works%s." % (esc(me.get("name", "")), " (testnet)" if cfg("CRYPTOBOT_TESTNET") == "1" else "")))
        except Exception as e:
            return payments_screen(chat_id, q, note("err", "@CryptoBot refused the token: %s" % esc(e)))
    if a == "wallets":
        return wallets_screen(chat_id, q)
    if a.startswith("wd:"):
        ws = list(S.get("WALLETS") or [])
        i = int(a[3:])
        if i < len(ws):
            ws.pop(i)
            set_s("WALLETS", ws)
        return wallets_screen(chat_id, q, note("ok", "Removed."))
    if a.startswith(("wa:", "wr:")):
        r = WREQ.pop(a[3:], None)
        if not r:
            return show_text(chat_id, note("info", "Already handled."), None, q)
        save_soon()
        if a.startswith("wr:"):
            safe(send, int(r["uid"]), T("pay.rejected"))
            return show_text(chat_id, note("ok", "Rejected <code>%s</code>." % r["uid"]), None, q)
        lid = "tx_" + r["txid"][:24]
        p = PLAN.get(r["plan"]) or PLANS[0]
        PENDING[lid] = {"kind": "wallet", "uid": r["uid"], "plan": r["plan"], "amount": plan_usd(p), "created": time.time(), "url": "", "ref": r["txid"][:16]}
        settle(lid)
        return show_text(chat_id, note("ok", "Approved — <code>%s</code> → <b>%s</b>." % (r["uid"], esc(p["name"]))), None, q)
    if a == "rztest":
        if not all(rzp_keys()):
            return payments_screen(chat_id, q, note("err", "Add both keys first."))
        try:
            rzp("GET", "payment_links", params={"count": 1})
            return payments_screen(chat_id, q, note("ok", "Razorpay keys work%s." % (" (TEST mode — no real money)" if rzp_keys()[0].startswith("rzp_test") else "")))
        except Exception as e:
            return payments_screen(chat_id, q, note("err", "Razorpay refused the keys: %s" % esc(e)))
    if a == "plans":
        return plans_editor(chat_id, q)
    if a.startswith("pe:") and a[3:] in PLAN:
        return edit_plan_prompt(chat_id, a[3:], q)
    if a.startswith("pt:") and a[3:] in PLAN:
        pid = a[3:]
        cfgp = dict(S.get("PLAN_CFG") or {})
        cur = dict(cfgp.get(pid) or {})
        cur["on"] = not PLAN[pid].get("on", True)
        cfgp[pid] = cur
        set_s("PLAN_CFG", cfgp)
        return plans_editor(chat_id, q, note("ok", "%s is now %s." % (esc(PLAN[pid]["name"]), "shown" if PLAN[pid]["on"] else "hidden")))
    if a == "preset":
        set_s("PLAN_CFG", None)
        for k in TEXT_DEFAULTS:
            S.pop(k, None)
        save_soon()
        return plans_editor(chat_id, q, note("ok", "Plans and texts reset to default."))
    if a.startswith("g:"):
        _, u, pid = a.split(":")
        s_ = grant(u, pid)
        plan_active(u, s_)
        return show_text(chat_id, note("ok", "<code>%s</code> → <b>%s</b> · %s" % (u, esc(PLAN[pid]["name"]), esc(until_text(s_)))), {"inline_keyboard": [[bt("PLANS", "Subscriptions", "💎", cb="ow:subs")]]}, q)
    if a.startswith("ur:"):
        set_s("ALLOW_USERS", [x for x in (S.get("ALLOW_USERS") or []) if x != a[3:]])
        return users_screen(chat_id, q, note("ok", "Removed."))
    if a.startswith("gr:"):
        set_s("ALLOW_GROUPS", [x for x in (S.get("ALLOW_GROUPS") or []) if x != a[3:]])
        return users_screen(chat_id, q, note("ok", "Group removed."))
    if a == "bak":
        blob = write_db().encode("utf-8")
        tg("sendDocument", files={"document": ("facxsuite_data.json", blob, "application/json")}, chat_id=chat_id, caption="📦 Backup · " + tz_now())
        return
    if a in OWNER_PROMPTS:
        e, title, body = OWNER_PROMPTS[a]
        pending[(chat_id, chat_id)] = "ow:" + a
        return show_text(chat_id, H(e, title) + "\n\n" + Q(body), {"inline_keyboard": [[bt("CANCEL", "Cancel", "✖️", "danger", cb="ow:home")]]}, q)


def owner_input(msg, chat_id, a):
    text = (msg.get("text") or "").strip()
    pending.pop((chat_id, chat_id), None)
    if a == "sadd":
        delete_msg(chat_id, msg["message_id"])
        sid = urllib.parse.unquote(text.split("sessionid=")[-1].split(";")[0].strip())
        if not re.match(r"^\d+:[A-Za-z0-9]+:\d+", sid):
            return sessions_screen(chat_id, msg=note("err", "That doesn't look like a sessionid (<code>123456:AbC…:12:…</code>)."))
        lst = list(IG_SESSIONIDS)
        if sid not in lst:
            lst.append(sid)
        set_s("IG_SESSIONIDS", lst[-9:])
        return sessions_screen(chat_id, msg=note("ok", "Added — %s" % esc(test_session(sid))))
    if a == "proxy":
        if text.lower() in ("off", "none", "clear", "remove"):
            set_s("PROXY_URL", "")
            return owner_home(chat_id, msg=note("ok", "Proxy removed."))
        m = re.match(r"^([\d.]+)[: ](\d+)[: ](\S+)[: ](\S+)$", text)
        u = "http://%s:%s@%s:%s" % (m.group(3), m.group(4), m.group(1), m.group(2)) if m else text
        if not re.match(r"^(https?|socks5h?)://", u):
            u = "http://" + u
        set_s("PROXY_URL", u)
        delete_msg(chat_id, msg["message_id"])
        return owner_home(chat_id, msg=note("ok", "Proxy set."))
    if a == "fb":
        delete_msg(chat_id, msg["message_id"])
        if text.lower() in ("off", "none", "clear", "remove"):
            set_s("FB_COOKIE", "")
            return owner_home(chat_id, msg=note("ok", "Facebook cookie removed."))
        if "c_user" not in text or "xs" not in text:
            return owner_home(chat_id, msg=note("err", "It needs both parts: <code>c_user=…; xs=…</code>"))
        set_s("FB_COOKIE", text)
        return owner_home(chat_id, msg=note("ok", "Facebook cookie saved."))
    if a == "uadd":
        ids = re.findall(r"\d{5,15}", text)
        set_s("ALLOW_USERS", sorted(set(S.get("ALLOW_USERS") or []) | set(ids)))
        return users_screen(chat_id, msg=note("ok" if ids else "err", ("Allowed: " + ", ".join(ids)) if ids else "Send numeric Telegram IDs."))
    if a == "speed":
        n = [int(x) for x in re.findall(r"\d+", text)]
        if n:
            set_s("CHECK_INTERVAL", str(min(120, max(30, n[0])) * 1000))
        if len(n) > 1:
            set_s("IG_BUDGET_PM", str(min(120, max(10, n[1]))))
        return owner_home(chat_id, msg=note("ok", "Speed updated."))
    if a == "emoji":
        done = []
        for m in re.finditer(r"([A-Za-z_]+)\s*[:=\-]?\s*(\d{10,25})", text):
            name = m.group(1).upper().replace("EMOJI_", "")
            S["EMOJI_" + name] = m.group(2)
            done.append(name)
        for ent in msg.get("entities") or []:                       # NAME + the premium emoji itself
            if ent.get("type") == "custom_emoji":
                before = text[:ent["offset"]].strip().split()
                if before:
                    name = before[-1].upper().replace("EMOJI_", "")
                    S["EMOJI_" + name] = ent["custom_emoji_id"]
                    done.append(name)
        save_soon()
        return owner_home(chat_id, msg=note("ok" if done else "err", ("Updated: " + ", ".join(sorted(set(done)))) if done else "Nothing matched — use <code>NAME ID</code>."))
    if a == "diag":
        key = clean_user(text)
        if not key:
            return owner_home(chat_id, msg=note("err", "Not a valid @username / link."))
        SRC_BAD.clear()
        LAST_IG.clear()
        t0 = time.time()
        r = check_ig(key, False, True)
        st = {True: "⛔ down", False: "🟢 live", None: "⚠️ no clear answer"}[r.get("banned")]
        src = "\n".join("<code>%s</code> → %s" % (esc(k), esc(v[1] if isinstance(v, tuple) else v)) for k, v in list(LAST_IG.items())[:14]) or "—"
        tip = ""
        if r.get("banned") is None:
            tip = "\n\n" + note("warn", "Add a proxy, or switch Mode / add a session." if not is_fb(key) else "Set the Facebook cookie (Owner Panel → FB Cookie).")
        return send(chat_id, H("TEST", "DIAGNOSE " + esc(handle(key))) + "\n\n" + Q("%s · %.1fs · via <code>%s</code>\n\n%s" % (st, time.time() - t0, esc(r.get("method", "?")), src)) + tip,
                    {"inline_keyboard": [ow_back()]})
    if a == "rzkeys":
        delete_msg(chat_id, msg["message_id"])
        kid = re.search(r"rzp_(?:live|test)_[A-Za-z0-9]{8,}", text)
        rest = [w for w in re.split(r"[\s,;]+", text) if w and not w.startswith("rzp_")]
        if not kid or not rest:
            return payments_screen(chat_id, msg=note("err", "Send the key id (<code>rzp_…</code>) and the secret."))
        set_s("RAZORPAY_KEY_ID", kid.group(0))
        set_s("RAZORPAY_KEY_SECRET", rest[0])
        try:
            rzp("GET", "payment_links", params={"count": 1})
            ok = note("ok", "Keys saved and working%s." % (" (TEST mode)" if kid.group(0).startswith("rzp_test") else ""))
        except Exception as e:
            ok = note("warn", "Keys saved, but Razorpay said: %s" % esc(e))
        return payments_screen(chat_id, msg=ok)
    if a == "cbtok":
        delete_msg(chat_id, msg["message_id"])
        tok = re.search(r"\d{2,12}:[A-Za-z0-9_-]{10,}", text)
        if not tok:
            return payments_screen(chat_id, msg=note("err", "That isn't a Crypto Pay token (<code>12345:AAAA…</code>)."))
        set_s("CRYPTOBOT_TOKEN", tok.group(0))
        set_s("CRYPTOBOT_TESTNET", "1" if "testnet" in text.lower() else "0")
        try:
            me = cb_api("getMe")
            ok = note("ok", "@CryptoBot app <b>%s</b> connected." % esc(me.get("name", "")))
        except Exception as e:
            ok = note("warn", "Token saved, but @CryptoBot said: %s" % esc(e))
        return payments_screen(chat_id, msg=ok)
    if a == "wadd":
        if "|" not in text:
            return wallets_screen(chat_id, msg=note("err", "Use <code>name | address</code>."))
        name, addr = [x.strip() for x in text.split("|", 1)]
        set_s("WALLETS", (S.get("WALLETS") or []) + [{"name": name[:30], "address": addr[:120]}])
        return wallets_screen(chat_id, msg=note("ok", "Wallet added."))
    if a.startswith("pedit:"):
        pid = a[6:]
        ch = apply_plan_edit(pid, text) if pid in PLAN else []
        return plans_editor(chat_id, msg=note("ok" if ch else "err", ("Updated %s: %s" % (esc(PLAN[pid]["name"]), ", ".join(ch))) if ch else "Nothing changed — use lines like <code>inr: 449</code>."))
    if a == "ptext":
        done = []
        for line in text.splitlines():
            if ":" in line:
                k, v = [x.strip() for x in line.split(":", 1)]
                key = {"title": "PLANS_TITLE", "perks": "PLANS_PERKS", "notice": "PLANS_NOTICE", "footer": "PLANS_FOOTER"}.get(k.lower())
                if key:
                    S[key] = v[:600] if v else None
                    done.append(k.lower())
        save_soon()
        return plans_editor(chat_id, msg=note("ok" if done else "err", ("Updated: " + ", ".join(done)) if done else "Use lines like <code>title: …</code>"))
    if a == "grant":
        done = []
        for m in re.finditer(r"(\d{5,15})\s+(basic|standard|premium|lifetime)", text, re.I):
            s_ = grant(m.group(1), m.group(2).lower())
            done.append("%s→%s" % (m.group(1), m.group(2).lower()))
            plan_active(m.group(1), s_)
        return subs_screen(chat_id, msg=note("ok" if done else "err", ("Granted: " + ", ".join(done)) if done else "Use <code>ID plan</code>."))
    if a == "cast":
        who = "subs" if text.lower().startswith("subs:") else "all"
        body = text[5:].strip() if who == "subs" else text
        html = "%s <b>%s</b>\n\n%s\n\n%s" % (E("BELL"), esc(BRAND), esc(body), FOOT())
        threading.Thread(target=broadcast, args=(chat_id, html, who), daemon=True).start()
        return send(chat_id, note("info", "Sending…"))
    if a == "rest":
        doc = msg.get("document")
        if not doc:
            return owner_home(chat_id, msg=note("err", "Send the backup <b>file</b>."))
        try:
            f = tg("getFile", file_id=doc["file_id"])
            data = requests.get("https://api.telegram.org/file/bot%s/%s" % (TOKEN, f["file_path"]), timeout=30).json()
            restore(data)
            save_soon()
            return owner_home(chat_id, msg=note("ok", "Restored."))
        except Exception as e:
            return owner_home(chat_id, msg=note("err", "Couldn't read that file: %s" % esc(e)))


# ═══════════════════════════════════════════════════════════════════════
#  UPDATES
# ═══════════════════════════════════════════════════════════════════════
COMMANDS = [("start", "🏠 Home"), ("check", "🔍 Check an account or post"), ("banwatch", "🎯 Alert when an account goes down"),
            ("postwatch", "🗂 Alert when a post is removed"), ("storywatch", "📸 Alert when a story is deleted early"),
            ("unbanwatch", "🎉 Alert when a banned account is back"),
            ("radars", "📋 Your radars"), ("stop", "■ Stop a radar"), ("plans", "💎 Subscription plans"), ("myplan", "👤 My plan"), ("connect", "🔗 Discord & channel alerts"),
            ("help", "❓ How it works"), ("id", "🛡 Your Telegram ID"),
            ("cancel", "✖️ Cancel")]


def on_message(msg):
    chat_id = msg["chat"]["id"]
    uid = (msg.get("from") or {}).get("id")
    if not uid:
        return
    text = (msg.get("text") or msg.get("caption") or "").strip()
    by = uname(msg)
    cmd, arg = "", text
    if text.startswith("/"):
        parts = text.split(None, 1)
        cmd = parts[0][1:].split("@")[0].lower()
        if "@" in parts[0] and BOT_USERNAME and parts[0].split("@")[1].lower() != BOT_USERNAME.lower():
            return                                              # command for another bot in a group
        arg = parts[1].strip() if len(parts) > 1 else ""
    if cmd == "id":
        return send(chat_id, E("SHIELD") + " Your ID: <code>%s</code>%s" % (uid, ("\nThis chat: <code>%s</code>" % chat_id) if is_group(chat_id) else ""))
    if cmd == "allowgroup" and is_group(chat_id):
        if not is_owner(uid):
            return
        set_s("ALLOW_GROUPS", sorted(set(S.get("ALLOW_GROUPS") or []) | {str(chat_id)}))
        return send(chat_id, note("ok", "Everyone in this group can use <b>%s</b> now." % esc(BRAND)))
    if not allowed(chat_id, uid):
        return
    if cmd == "plans":
        return send(chat_id, plans_text(), plans_kb())
    if cmd in ("myplan", "plan"):
        return myplan_screen(chat_id, uid)
    if cmd in ("testban", "testpost") and is_owner(uid):
        if not arg:
            return send(chat_id, note("info", "<code>/testban @username 3h 12m</code> · <code>/testpost &lt;link&gt; 45m</code>"))
        return (test_ban if cmd == "testban" else test_post)(chat_id, by, arg)
    if cmd in ("grant", "revoke") and is_owner(uid):
        a = arg.split()
        if cmd == "grant":
            if len(a) < 2 or not a[0].isdigit() or a[1].lower() not in PLAN:
                return send(chat_id, note("err", "Use <code>/grant ID plan</code> — plan: basic · standard · premium · lifetime"))
            s_ = grant(a[0], a[1].lower())
            plan_active(a[0], s_)
            return send(chat_id, note("ok", "<code>%s</code> → <b>%s</b> (%s)." % (a[0], esc(PLAN[s_["plan"]]["name"]), esc(until_text(s_)))))
        if not a or not a[0].isdigit():
            return send(chat_id, note("err", "Use <code>/revoke ID</code>"))
        return send(chat_id, note("ok", "Revoked.") if revoke(a[0]) else note("info", "No plan for that ID."))
    act = pending.get((chat_id, uid))
    if cmd == "cancel":
        pending.pop((chat_id, uid), None)
        return send(chat_id, note("ok", "Cancelled."), home_kb(chat_id, uid))
    if act and act.startswith("ow:") and not cmd and is_owner(uid):
        return owner_input(msg, chat_id, act[3:])
    if act and act.startswith("txid:") and not cmd:
        return wallet_txid(msg, chat_id, uid, act[5:])
    if act and act.startswith("conn:") and not cmd:
        return conn_input(msg, chat_id, uid, act[5:])
    if cmd == "connect":
        return conn_screen(chat_id, uid) if not is_group(chat_id) else send(chat_id, note("info", "Open me in private to manage your connections."))
    if cmd in ("start", "menu"):
        pending.pop((chat_id, uid), None)
        if not has_access(chat_id, uid):
            return send(chat_id, locked_home_text(), locked_kb())
        return send(chat_id, home_text(uid), home_kb(chat_id, uid))
    if cmd == "help":
        return send(chat_id, help_text(uid), back_kb())
    if cmd == "admin":
        if not is_owner(uid):
            return
        if is_group(chat_id):
            return send(chat_id, note("info", "Owner tools open in private."), {"inline_keyboard": [[bt("ADMIN", "Open", "👑", url="https://t.me/%s?start=admin" % BOT_USERNAME)]]})
        return owner_home(chat_id)
    if cmd == "start" and arg == "admin":
        return owner_home(chat_id)
    if cmd == "radars":
        return radars_screen(chat_id) if has_access(chat_id, uid) else teaser(chat_id, uid)
    if cmd == "stop":
        if not arg:
            return radars_screen(chat_id)
        n = stop_text(chat_id, arg)
        return send(chat_id, note("ok", "Stopped %d radar%s." % (n, "" if n == 1 else "s")) if n else note("info", "No matching radar here."), back_kb())
    routes = {"check": do_check, "banwatch": start_ban, "postwatch": start_post, "storywatch": start_story}
    if cmd in routes:
        if not arg:
            return ask(chat_id, uid, {"check": "check", "banwatch": "ban", "postwatch": "post", "storywatch": "story"}[cmd])
        pending.pop((chat_id, uid), None)
        return routes[cmd](chat_id, uid, by, arg)
    if cmd:
        return
    if act in ("check", "ban", "post", "story"):
        pending.pop((chat_id, uid), None)
        return {"check": do_check, "ban": start_ban, "post": start_post, "story": start_story}[act](chat_id, uid, by, text)
    if not is_group(chat_id) and text and (clean_post_url(text) or clean_user(text)):
        return do_check(chat_id, uid, by, text)                 # just sent a username / link


def on_callback(q):
    chat_id = q["message"]["chat"]["id"]
    uid = q["from"]["id"]
    data = q.get("data") or ""
    by = uname(q)
    safe(tg, "answerCallbackQuery", callback_query_id=q["id"])
    if not allowed(chat_id, uid):
        return safe(tg, "answerCallbackQuery", callback_query_id=q["id"], text="🔒 Private radar", show_alert=True)
    if data == "home":
        pending.pop((chat_id, uid), None)
        if not has_access(chat_id, uid):
            return show_text(chat_id, locked_home_text(), locked_kb(), q)
        return show_text(chat_id, home_text(uid), home_kb(chat_id, uid), q)
    if data == "locked":
        return teaser(chat_id, uid, q=q)
    if data == "sample":
        return sample_alert(chat_id)
    if data == "help":
        return show_text(chat_id, help_text(uid), back_kb(), q)
    if data == "plans":
        return show_text(chat_id, plans_text(), plans_kb(), q)
    if data == "myplan":
        return myplan_screen(chat_id, uid, q)
    if data.startswith("cx:"):
        if is_group(chat_id):
            return send(chat_id, note("info", "Open me in private to manage your connections."))
        return conn_screen(chat_id, uid, q) if data == "cx:home" else conn_callback(q, chat_id, uid, data[3:])
    if data.startswith("paychk:"):
        lid = data[7:]
        if lid in PAID:
            return send(chat_id, note("ok", "Already activated — check <b>My Plan</b>."), {"inline_keyboard": [[bt("USER", "My Plan", "👤", cb="myplan")]]})
        st = (check_crypto(lid) if lid.startswith("cb_") else check_link(lid)) if lid in PENDING else None
        if st == "paid" or lid in PAID:
            return
        return safe(tg, "answerCallbackQuery", callback_query_id=q["id"], show_alert=True,
                    text="Not received yet. If you just paid, wait a few seconds — it activates automatically." if st else "That payment link has expired — tap the plan again.")
    if data.startswith("pm:"):
        _, m, pid = data.split(":", 2)
        if pid in PLAN:
            return open_method(chat_id, uid, pid, m, q)
    if data.startswith("buy:") and data[4:] in PLAN:
        return buy_screen(chat_id, uid, data[4:], q)
    if data == "radars":
        return radars_screen(chat_id, q) if has_access(chat_id, uid) else teaser(chat_id, uid, q=q)
    if data.startswith("ask:"):
        if not has_access(chat_id, uid) and (data[4:] != "check" or cfg_int("FREE_CHECKS_PER_DAY", 0) <= 0):
            return teaser(chat_id, uid, q=q, what=data[4:])
        if data[4:] != "check":
            ok, why = can_radar(chat_id, uid)
            if not ok:
                return need_plan(chat_id, uid, q, why)
        return ask(chat_id, uid, data[4:], q)
    if data.startswith("go:"):
        tk = SHORT.get(data[3:])
        if not tk:
            return send(chat_id, note("warn", "That button expired — send the link again."), back_kb())
        return (start_ban if tk[0] == "ban" else start_post)(chat_id, uid, by, tk[1])
    if data.startswith("stop:"):
        tk = SHORT.get(data[5:])
        ok = bool(tk) and stop_key(chat_id, *tk)
        return send(chat_id, note("ok", "Radar stopped.") if ok else note("info", "That radar isn't running here."), back_kb())
    if data.startswith("ow:") and is_owner(uid) and not is_group(chat_id):
        return owner_callback(q, chat_id, data[3:])



# ═══════════════════════════════════════════════════════════════════════
#  CUSTOMISABLE TEXT  ·  every message and button the users see lives here.
#  Owner Panel → 🎨 Customise edits any of them (formatting + premium emoji kept).
#  {e:NAME} = premium emoji · {brand} {footer} {time} + per-text placeholders.
# ═══════════════════════════════════════════════════════════════════════
TEXTS = {
    # ── general ──
    "footer":          ("General", "Footer (under every message)", "{e:ROBOT} <i>{tagline} · {time}</i>"),
    "processing":      ("General", "‘Checking…’ message", "{e:LOADING} <i>scanning</i> <b>{target}</b> <i>…</i>"),
    "blocked":         ("General", "Blocked user", "{e:BAN} <b>You can't use {brand}.</b>"),
    "group.private":   ("General", "‘Open in private’ (groups)", "{e:SPARKLE} Open me in private for that."),
    # ── member home ──
    "home.title":      ("Home", "Title", "{e:TRACK} <b>{brand}</b>"),
    "home.sub":        ("Home", "Subtitle", "<i>{platforms} ban radar</i>"),
    "home.body":       ("Home", "Body", "{features}\n{e:CHART} <b>{radars}</b> on radar · checked every ~{interval}s"),
    "feat.ban":        ("Home", "Feature name · Ban Radar", "{e:TARGET} Account bans"),
    "feat.unban":      ("Home", "Feature name · Unban Radar", "{e:BACK} Unbans"),
    "feat.post":       ("Home", "Feature name · Post Radar", "{e:POSTS} Post removals"),
    "feat.story":      ("Home", "Feature name · Story Radar", "{e:STORY} Story deletions"),
    "home.hint":       ("Home", "Hint line", "{e:SELECT} <i>Tap a radar — or just send an @username or link.</i>"),
    # ── sales (people without a plan) ──
    "locked.title":    ("Sales", "Locked home · title", "{e:DIAMOND} <b>{brand}</b>"),
    "locked.sub":      ("Sales", "Locked home · subtitle", "<i>Never miss a ban, a removed post or a deleted story again.</i>"),
    "perk.ban":        ("Sales", "Perk · Ban Radar", "{e:TARGET} <b>Ban Radar</b> — pinged the second an account goes down"),
    "perk.unban":      ("Sales", "Perk · Unban Radar", "{e:BACK} <b>Unban Radar</b> — pinged the second a banned account comes back"),
    "perk.post":       ("Sales", "Perk · Post Radar", "{e:POSTS} <b>Post Radar</b> — know the moment a post or reel is removed"),
    "perk.story":      ("Sales", "Perk · Story Radar", "{e:STORY} <b>Story Radar</b> — catch stories deleted before 24 h"),
    "perk.check":      ("Sales", "Perk · Instant checks", "{e:SEARCH} <b>Instant checks</b> — live or banned, full status card"),
    "perk.tat":        ("Sales", "Perk · Turnaround times", "{e:TAT} <b>Turnaround times</b> + last-seen followers on every alert"),
    "perk.connect":    ("Sales", "Perk · Discord & channels", "{e:LINK} <b>Your Discord & Telegram channels</b> — alerts posted there too"),
    "teaser.title":    ("Sales", "Locked screen · title", "{e:BAN} <b>Locked</b>"),
    "teaser.account":  ("Sales", "Locked · someone sent an account", "{e:SEARCH} <b>Ready to scan {target}</b> on {platform} — unlock to see if it's live or banned, and get pinged the second it goes down."),
    "teaser.post":     ("Sales", "Locked · someone sent a post", "{e:POSTS} <b>Ready to watch that {kind}</b> — unlock to see if it's still up, and get pinged the moment it's removed."),
    "teaser.ban":      ("Sales", "Locked · Ban Radar", "{e:TARGET} <b>Ban Radar is for members</b> — get pinged the second an account goes down."),
    "teaser.postradar": ("Sales", "Locked · Post Radar", "{e:POSTS} <b>Post Radar is for members</b> — know the moment a post or reel is removed."),
    "teaser.story":    ("Sales", "Locked · Story Radar", "{e:STORY} <b>Story Radar is for members</b> — catch stories deleted before 24 h."),
    "teaser.unban":    ("Sales", "Locked · Unban Radar", "{e:BACK} <b>Unban Radar is for members</b> — get pinged the second a banned account comes back."),
    "teaser.check":    ("Sales", "Locked · Check", "{e:SEARCH} <b>Checks are for members.</b>"),
    "sample.caption":  ("Sales", "Sample alert caption", "{e:WATCH} <b>SAMPLE ALERT</b> — this is what lands in your chat\n\n"
                                                        "<blockquote>{e:BAN} <b>Instagram account banned / taken down</b>\n{e:TAT} <b>Turnaround:</b> 3h 12m\n"
                                                        "{e:FOLLOWERS} <b>Last seen:</b> 48,210 followers</blockquote>\n\n"
                                                        "{e:SELECT} <i>Members get this for every account, post and story they watch.</i>"),
    # ── plans & payment ──
    "plans.line":      ("Plans", "One plan line", "{emoji} <b>{name}</b> — {price} / {per}{tag}\n      <i>up to {slots} radars</i>"),
    "plans.tag.first": ("Plans", "Tag on the cheapest plan", "  · try it out"),
    "plans.tag.life":  ("Plans", "Tag on lifetime plans", "  · pay once, never again"),
    "buy.summary":     ("Plans", "Plan summary box", "{emoji} <b>{price}</b> / {per}\n{e:TARGET} Up to <b>{slots}</b> radars at once\n{e:CLOCK} {duration}"),
    "buy.choose":      ("Plans", "‘How would you like to pay?’", "{e:SELECT} <b>How would you like to pay?</b>"),
    "pay.upi":         ("Plans", "UPI / card screen", "{e:BOLT} <b>Pay with UPI, card or netbanking</b> — your plan turns on <b>automatically</b> within seconds.\n{e:SHIELD} <i>Secure checkout by Razorpay · link valid 30 min</i>"),
    "pay.crypto":      ("Plans", "Crypto screen", "{e:BOLT} <b>Pay inside Telegram with @CryptoBot</b> — your plan turns on <b>automatically</b> right after.\n{e:SHIELD} <i>{assets} · invoice valid 30 min</i>"),
    "pay.wallet":      ("Plans", "Wallet screen", "{e:DIAMOND} Send exactly <b>{usd}</b> to one of these:\n\n{wallets}\n\n{e:SELECT} <b>Then send me the transaction ID (TXID)</b> here — your plan turns on as soon as it's confirmed.\n{e:WARN} <i>Use the right network for each address.</i>"),
    "pay.manual":      ("Plans", "‘Message the owner’ screen", "{e:SELECT} <b>How to get it:</b> message the owner, pay, and send this ID:\n<code>{uid}</code>\n{e:BELL} <i>You'll be activated right after — I'll ping you here.</i>"),
    "pay.unavailable": ("Plans", "Checkout unavailable note", "{e:WARN} {method} checkout is unavailable right now — you can still buy from the owner."),
    "pay.receipt":     ("Plans", "Payment receipt", "{emoji} <b>Payment received — {plan} is active!</b>\n\n<blockquote>{e:DIAMOND} <b>Paid:</b> {amount}\n{emoji} <b>Plan:</b> {plan}\n{e:CLOCK} {expiry}\n{e:LIST} <b>Receipt:</b> <code>{ref}</code></blockquote>\n\n{e:THUMB} <i>Thank you!</i>"),
    "pay.txid.ok":     ("Plans", "TXID received", "{e:VERIFIED} Got it! Your payment is being confirmed — you'll get a message here when your plan is on."),
    "pay.txid.bad":    ("Plans", "TXID looks wrong", "{e:CROSS} That doesn't look like a transaction ID — copy the TXID / hash from your wallet and send it again."),
    "pay.rejected":    ("Plans", "Payment rejected", "{e:CROSS} Your payment couldn't be confirmed. Message the owner if you think this is wrong."),
    "plan.active":     ("Plans", "Plan activated by owner", "{emoji} <b>Your {plan} is active!</b> {expiry}\n\n{e:THUMB} <i>Thank you!</i>"),
    "plan.reminder":   ("Plans", "24 h reminder", "{e:BELL} <b>Your {plan} ends in {left}.</b> Renew to keep your radars running."),
    "plan.ended":      ("Plans", "Plan ended", "{e:WARN} <b>Your {plan} has ended</b>{stopped}. Renew any time — your settings are kept."),
    "plan.limit":      ("Plans", "Radar limit reached", "Your plan's radar limit ({slots}) is reached — stop one or upgrade."),
    "plan.needed":     ("Plans", "Radars need a plan", "Radars are for subscribers."),
    # ── my plan ──
    "myplan.plan":     ("My Plan", "With a plan", "{emoji} <b>{plan}</b>\n{e:TARGET} Radars: <b>{used} / {slots}</b>\n{e:CLOCK} {expiry}"),
    "myplan.free":     ("My Plan", "Without a plan", "{e:USER} <b>No plan yet</b>\n{e:BAN} Everything is locked — pick a plan to unlock checks and every radar"),
    "myplan.trial":    ("My Plan", "Without a plan (free checks on)", "{e:USER} <b>No plan</b>\n{e:SEARCH} Free checks today: <b>{left}</b>\n{e:TARGET} Radars need a plan"),
    "myplan.comp":     ("My Plan", "Free pass from owner", "{e:SPARKLE} <b>Full access</b> (given by the owner)\n{e:TARGET} Radars: <b>{used} / {slots}</b>"),
    "myplan.owner":    ("My Plan", "Owner", "{e:CROWN} <b>Owner</b> — everything unlocked · {used} radars running"),
    # ── checks ──
    "check.live":      ("Checks", "Account is live", "{e:ONLINE} <b>ACCOUNT IS LIVE</b> — {link}"),
    "check.down":      ("Checks", "Account is down", "{e:DEAD} <b>ACCOUNT IS DOWN</b> — {link}"),
    "check.unclear":   ("Checks", "Status unclear", "{e:WARN} <b>STATUS UNCLEAR</b> — {link}"),
    "check.post.live": ("Checks", "Post is live", "{e:ONLINE} <b>{kind} IS LIVE</b> — {platform}"),
    "check.post.gone": ("Checks", "Post removed", "{e:TRASH} <b>{kind} REMOVED</b> — {platform}"),
    # ── radars on ──
    "ban.on":          ("Radars", "Ban Radar started", "{e:TARGET} <b>BAN RADAR ON</b> — {link}"),
    "post.on":         ("Radars", "Post Radar started", "{e:POSTS} <b>{kind} RADAR ON</b> — {link}"),
    "story.on":        ("Radars", "Story Radar started", "{e:STORY} <b>STORY RADAR ON</b> — {link}"),
    "ban.already":     ("Radars", "Account already down", "{e:DEAD} <b>ALREADY DOWN</b> — {link}"),
    "unban.on":        ("Radars", "Unban Radar started", "{e:WATCH} <b>UNBAN RADAR ON</b> — {link}"),
    "unban.already":   ("Radars", "Account is already live", "{e:ONLINE} <b>ALREADY LIVE</b> — {link}"),
    "unban.bell":      ("Radars", "Unban Radar · ping line", "{e:BELL} <i>You'll be pinged here the moment it's back.</i>"),
    "off":             ("General", "Feature turned off", "{e:BAN} <b>{feature}</b> isn't available right now."),
    "fb.off":          ("General", "Facebook turned off", "{e:BAN} Facebook isn't supported here — send an Instagram @username or link."),
    # ── alerts ──
    "alert.ban":       ("Alerts", "Account banned", "{e:DEAD} <b>ACCOUNT DOWN</b> — {link}"),
    "alert.ban.was":   ("Alerts", "Was already down", "{e:DEAD} <b>WAS ALREADY DOWN</b> — {link}"),
    "alert.post":      ("Alerts", "Post removed", "{e:TRASH} <b>{platform} {kind} REMOVED</b> — {link}"),
    "alert.story":     ("Alerts", "Story deleted", "{e:STORY} <b>STORY DELETED</b> — {link}"),
    "alert.unban":     ("Alerts", "Account unbanned", "{e:BACK} <b>ACCOUNT BACK</b> — {link}"),
    "alert.unban.was": ("Alerts", "Was already live", "{e:ONLINE} <b>WAS ALREADY LIVE</b> — {link}"),
    "alert.story.exp": ("Alerts", "Story expired normally", "{e:SPARKLE} Story by <b>@{owner}</b> <b>expired normally</b> after 24 h — it was never deleted. Radar closed."),
    # ── prompts ──
    "ask.check":       ("Prompts", "Check", "{e:SEARCH} <b>Check</b>\n\n<blockquote>Send an <b>@username</b>, profile link,\nor a <b>post / reel link</b>\n<i>{platforms}</i></blockquote>"),
    "ask.ban":         ("Prompts", "Ban Radar", "{e:TARGET} <b>Ban Radar</b>\n\n<blockquote>Send the <b>account</b> to watch\n<code>@username</code>{fbhint}\n<i>you get pinged the moment it goes down</i></blockquote>"),
    "ask.post":        ("Prompts", "Post Radar", "{e:TRASH} <b>Post Radar</b>\n\n<blockquote>Send a <b>post / reel link</b>\n<code>instagram.com/p/…</code>{fbposthint}\n<i>you get pinged if it's removed</i></blockquote>"),
    "ask.unban":       ("Prompts", "Unban Radar", "{e:BACK} <b>Unban Radar</b>\n\n<blockquote>Send the <b>banned account</b> to watch\n<code>@username</code>{fbhint}\n<i>you get pinged the moment it's back</i></blockquote>"),
    "ask.story":       ("Prompts", "Story Radar", "{e:STORY} <b>Story Radar</b>\n\n<blockquote>Send a <b>story link</b> or <b>@username</b>\n<code>instagram.com/stories/user/123…</code>\n<i>you get pinged if a story is deleted before 24 h</i></blockquote>"),
    # ── help ──
    "help.title":      ("Help", "Title", "{e:SPARKLE} <b>How it works</b>"),
    "help.check":      ("Help", "Line · /check", "{e:SEARCH} <b>/check</b> — status card for an account or post"),
    "help.ban":        ("Help", "Line · /banwatch", "{e:TARGET} <b>/banwatch</b> — ping when an account goes down"),
    "help.unban":      ("Help", "Line · /unbanwatch", "{e:BACK} <b>/unbanwatch</b> — ping when a banned account comes back"),
    "help.post":       ("Help", "Line · /postwatch", "{e:POSTS} <b>/postwatch</b> — ping when a post / reel is removed"),
    "help.story":      ("Help", "Line · /storywatch", "{e:STORY} <b>/storywatch</b> — ping when a story is deleted early (IG)"),
    "help.radars":     ("Help", "Line · /radars + /stop", "{e:LIST} <b>/radars</b> — your radars + stop buttons\n{e:CROSS} <b>/stop</b> — stop by @username or link"),
    "help.plans":      ("Help", "Line · plans", "{e:DIAMOND} <b>/plans</b> — plans · <b>/myplan</b> — your plan"),
    "help.connect":    ("Help", "Line · /connect", "{e:LINK} <b>/connect</b> — post alerts to your Discord + channels"),
    "help.tip":        ("Help", "Tip line", "{e:SELECT} <i>Tip: just send an @username or link and I'll check it.</i>"),
    # ── buttons (plain text) ──
    "btn.check":   ("Buttons", "Check", "Check"),
    "btn.ban":     ("Buttons", "Ban Radar", "Ban Radar"),
    "btn.post":    ("Buttons", "Post Radar", "Post Radar"),
    "btn.story":   ("Buttons", "Story Radar", "Story Radar"),
    "btn.unban":   ("Buttons", "Unban Radar", "Unban Radar"),
    "btn.radars":  ("Buttons", "My Radars", "My Radars"),
    "btn.plans":   ("Buttons", "Plans", "Plans"),
    "btn.myplan":  ("Buttons", "My Plan", "My Plan"),
    "btn.connect": ("Buttons", "Connections", "Discord & Channels"),
    "btn.help":    ("Buttons", "Help", "Help"),
    "btn.owner":   ("Buttons", "Owner Panel", "Owner Panel"),
    "btn.home":    ("Buttons", "Home", "Home"),
    "btn.unlock":  ("Buttons", "Unlock (sales)", "Unlock — see plans"),
    "btn.unlocknow": ("Buttons", "Unlock now (locked screen)", "Unlock now"),
    "btn.sample":  ("Buttons", "Sample alert", "See a sample alert"),
    "btn.locked":  ("Buttons", "Locked suffix", " 🔒"),
    "btn.allplans": ("Buttons", "All plans", "All plans"),
    "btn.otherpay": ("Buttons", "Other ways to pay", "Other ways to pay"),
    "btn.pay.upi":  ("Buttons", "Pay · UPI choice", "UPI / Card · {inr}"),
    "btn.pay.crypto": ("Buttons", "Pay · crypto choice", "Crypto · {usd}"),
    "btn.pay.wallet": ("Buttons", "Pay · wallet choice", "Crypto wallet · {usd}"),
    "btn.pay.manual": ("Buttons", "Pay · message owner choice", "Message the owner"),
    "btn.pay.go.upi": ("Buttons", "Pay now (UPI)", "Pay {inr}"),
    "btn.pay.go.crypto": ("Buttons", "Pay now (crypto)", "Pay {usd} with crypto"),
    "btn.pay.check": ("Buttons", "I've paid", "I've paid — check now"),
    "btn.pay.contact": ("Buttons", "Message the owner (link)", "Message the owner"),
    "btn.stopradar": ("Buttons", "Stop Radar", "Stop Radar"),
    "btn.startradar": ("Buttons", "Start a radar", "Start a radar"),
}
TEXT_CATS = ["General", "Home", "Sales", "Plans", "My Plan", "Checks", "Radars", "Alerts", "Prompts", "Help", "Buttons"]


def _tpl(key):
    return str((S.get("TEXTS") or {}).get(key) or TEXTS[key][2])


def T(key, **kw):
    """Rendered HTML for a text key."""
    fb = mod_on("facebook")
    base = {"brand": esc(BRAND), "tagline": esc(ptext("PLANS_FOOTER")), "time": esc(tz_now()), "bot": esc(BOT_USERNAME),
            "platforms": "Instagram &amp; Facebook" if fb else "Instagram", "fbhint": " · <code>facebook.com/name</code>" if fb else "",
            "fbposthint": " · <code>facebook.com/…/posts/…</code>" if fb else ""}
    base.update(kw)
    out = re.sub(r"\{e:([A-Z_]+)\}", lambda m: E(m.group(1)), _tpl(key))
    return re.sub(r"\{([a-z_]+)\}", lambda m: str(base[m.group(1)]) if m.group(1) in base else m.group(0), out)


def TB(key, **kw):
    """Plain text for a button label."""
    return re.sub(r"<[^>]+>", "", T(key, **kw)).replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")


def FOOT():
    return T("footer")


def LNK(key):
    return '<a href="%s">%s</a>' % (ig_url(key), esc(handle(key)))


def plan_active(uid, s_):
    p = PLAN.get(s_["plan"]) or PLANS[0]
    safe(send, int(uid), T("plan.active", emoji=E(p["emoji"]), plan=esc(p["name"]),
                           expiry=("Ends " + esc(until_text(s_))) if s_.get("until") else "It never expires."),
         {"inline_keyboard": [[bt("TARGET", TB("btn.startradar"), "🎯", "success", cb="ask:ban")]]})


def HOME():
    return bt("MENU", TB("btn.home"), "🏠", cb="home")


TG_TAGS = {"b", "strong", "i", "em", "u", "ins", "s", "strike", "del", "code", "pre", "a", "tg-emoji", "tg-spoiler", "span", "blockquote"}


def html_problem(h):
    """'' if Telegram will accept this HTML, else what's wrong (checked before saving)."""
    from html.parser import HTMLParser
    stack, bad = [], []

    class P(HTMLParser):
        def handle_starttag(self, tag, attrs):
            if tag not in TG_TAGS:
                bad.append("<%s> isn't allowed" % tag)
            stack.append(tag)

        def handle_endtag(self, tag):
            if not stack or stack[-1] != tag:
                bad.append("</%s> doesn't match" % tag)
            else:
                stack.pop()
    try:
        P().feed(re.sub(r"\{[a-z_:A-Z]+\}", "x", h))
    except Exception as e:
        return str(e)
    if stack:
        bad.append("<%s> is never closed" % stack[-1])
    return "; ".join(bad[:2])


def entities_html(text, entities):
    """Telegram message text + entities -> HTML (keeps bold/italic/links/quotes and premium emoji)."""
    if not entities:
        return esc(text)
    opens, closes = {}, {}
    tag = {"bold": ("<b>", "</b>"), "italic": ("<i>", "</i>"), "underline": ("<u>", "</u>"), "strikethrough": ("<s>", "</s>"),
           "code": ("<code>", "</code>"), "pre": ("<pre>", "</pre>"), "spoiler": ("<tg-spoiler>", "</tg-spoiler>"),
           "blockquote": ("<blockquote>", "</blockquote>"), "expandable_blockquote": ("<blockquote expandable>", "</blockquote>")}
    for e in sorted(entities, key=lambda e: (e["offset"], -e["length"])):
        t = e.get("type")
        if t == "text_link":
            o, c = '<a href="%s">' % esc(e.get("url", "")), "</a>"
        elif t == "custom_emoji":
            o, c = '<tg-emoji emoji-id="%s">' % e.get("custom_emoji_id", ""), "</tg-emoji>"
        elif t in tag:
            o, c = tag[t]
        else:
            continue
        opens.setdefault(e["offset"], []).append(o)
        closes.setdefault(e["offset"] + e["length"], []).insert(0, c)
    out, pos = [], 0
    for ch in text + "\0":
        out.append("".join(closes.get(pos, [])))
        out.append("".join(opens.get(pos, [])))
        if ch != "\0":
            out.append(esc(ch))
        pos += 2 if ord(ch) > 0xFFFF else 1
    return "".join(out)


# ═══════════════════════════════════════════════════════════════════════
#  REMASTERED SCREENS  (same logic, cleaner layout, every text editable)
# ═══════════════════════════════════════════════════════════════════════
def private_text():
    return T("blocked")


def processing(chat_id, label):
    m = safe(send, chat_id, T("processing", target=esc(label)))
    return lambda: m and delete_msg(chat_id, m["message_id"])


# ═══════════════════════════════════════════════════════════════════════
#  MODULES  ·  Owner Panel → 🧩 Modules shows / hides each feature for everyone
# ═══════════════════════════════════════════════════════════════════════
MODULES = [("check", "Instant Check", "🔍"), ("ban", "Ban Radar", "🎯"), ("unban", "Unban Radar", "🎉"), ("post", "Post Radar", "🗂"),
           ("story", "Story Radar", "📸"), ("facebook", "Facebook support", "📘"), ("connect", "Discord & Channels", "🔗"),
           ("sample", "Sample alert (sales)", "👀"), ("proof", "Live numbers (sales)", "📊"), ("myplan", "My Plan button", "👤"),
           ("help", "Help", "❓"), ("groups", "Works in groups", "👥")]
MOD_NAME = {m: n for m, n, _ in MODULES}
RADAR_MODS = ["ban", "unban", "post", "story"]
RADAR_ICON = {"ban": ("BAN", "🎯"), "unban": ("BACK", "🎉"), "post": ("POST", "🗂"), "story": ("STORY", "📸")}


def mod_on(m):
    v = (S.get("MODULES") or {}).get(m)
    if v is None:
        return m not in [x.strip() for x in cfg("MODULES_OFF").split(",")]
    return bool(v)


def radars_on():
    return [m for m in RADAR_MODS if mod_on(m)]


def off_text(m):
    return T("off", feature=esc(MOD_NAME.get(m, m)))


def _pairs(btns):
    return [btns[i:i + 2] for i in range(0, len(btns), 2)]


def home_text(uid):
    n = sum(1 for m in W.values() for e in m.values())
    feats = "  ·  ".join(T("feat." + m) for m in radars_on())
    return (T("home.title") + "\n" + T("home.sub") + "\n\n" + Q(T("home.body", features=feats, radars=n, interval=int(radar_interval()))) + "\n\n" +
            plan_line(uid) + "\n" + T("home.hint") + "\n\n" + FOOT())


def home_kb(chat_id, uid):
    rows = [[bt("CHECK", TB("btn.check"), "🔍", "primary", cb="ask:check")]] if mod_on("check") else []
    rb = [bt(RADAR_ICON[m][0], TB("btn." + m), RADAR_ICON[m][1], cb="ask:" + m) for m in radars_on()]
    rb.append(bt("LIST", TB("btn.radars"), "📋", cb="radars"))
    rows += _pairs(rb)
    rows.append([bt("PLANS", TB("btn.plans"), "💎", "success", cb="plans")] + ([bt("USER", TB("btn.myplan"), "👤", cb="myplan")] if mod_on("myplan") else []))
    extra = ([bt("LINK", TB("btn.connect"), "🔗", cb="cx:home")] if mod_on("connect") else []) + ([bt("HELP", TB("btn.help"), "❓", cb="help")] if mod_on("help") else [])
    if extra:
        rows.append(extra)
    if is_owner(uid) and not is_group(chat_id):
        rows.append([bt("ADMIN", TB("btn.owner"), "👑", "success", cb="ow:home")])
    return {"inline_keyboard": rows}


def proof_line():
    """Real numbers only (hidden when the 'Live numbers' module is off)."""
    if not mod_on("proof"):
        return ""
    bits = []
    for k, e, label, mod in (("bans", "DEAD", "bans caught", "ban"), ("unbans", "BACK", "unbans caught", "unban"),
                             ("posts", "TRASH", "removed posts caught", "post"), ("stories", "STORY", "deleted stories caught", "story")):
        if STATS.get(k) and mod_on(mod):
            bits.append("%s <b>%d</b> %s" % (E(e), STATS[k], label))
    n = sum(1 for m in W.values() for e in m.values())
    if n:
        bits.append("%s <b>%d</b> targets on radar right now" % (E("TRACK"), n))
    return "\n".join(bits)


def locked_home_text():
    proof = proof_line()
    perks = [T("perk." + m) for m in radars_on()] + ([T("perk.check")] if mod_on("check") else []) + [T("perk.tat")] + \
            ([T("perk.connect")] if mod_on("connect") else [])
    return (T("locked.title") + "\n" + T("locked.sub") + "\n\n" + Q("\n".join(perks)) + "\n\n" +
            (Q(proof) + "\n\n" if proof else "") + price_hook() + "\n\n" + notice_line() + FOOT())


def locked_kb():
    lk = TB("btn.locked")
    rows = [[bt("PLANS", TB("btn.unlock"), "💎", "success", cb="plans")]]
    if mod_on("sample"):
        rows.append([bt("WATCH", TB("btn.sample"), "👀", "primary", cb="sample")])
    lb = ([bt("SEARCH", TB("btn.check") + lk, "🔍", cb="locked")] if mod_on("check") else []) + \
         [bt(RADAR_ICON[m][0], TB("btn." + m) + lk, RADAR_ICON[m][1], cb="locked") for m in radars_on()]
    rows += _pairs(lb)
    last = ([bt("USER", TB("btn.myplan"), "👤", cb="myplan")] if mod_on("myplan") else []) + ([bt("HELP", TB("btn.help"), "❓", cb="help")] if mod_on("help") else [])
    if last:
        rows.append(last)
    return {"inline_keyboard": rows}


def teaser(chat_id, uid, target=None, q=None, what="check"):
    key = clean_user(target) if target else None
    url = clean_post_url(target) if target else None
    if url:
        hook = T("teaser.post", kind="reel" if "/reel" in url else "post")
    elif key:
        hook = T("teaser.account", target=esc(handle(key)), platform=pw(key))
    else:
        hook = T({"ban": "teaser.ban", "unban": "teaser.unban", "post": "teaser.postradar", "story": "teaser.story"}.get(what, "teaser.check"))
    proof = proof_line()
    txt = T("teaser.title") + "\n\n" + Q(hook) + "\n\n" + (Q(proof) + "\n\n" if proof else "") + price_hook() + "\n\n" + FOOT()
    kb = [[bt("PLANS", TB("btn.unlocknow"), "💎", "success", cb="plans")]]
    if mod_on("sample"):
        kb.append([bt("WATCH", TB("btn.sample"), "👀", "primary", cb="sample")])
    kb.append([HOME()])
    return show_text(chat_id, txt, {"inline_keyboard": kb}, q)


def sample_alert(chat_id):
    demo = {"fullName": "Sample Account", "followers": "48,210", "following": "312", "posts": "86"}
    png = render_card_raw("sample.account", demo, "banned", {"label": "Sample Alert", "tat": "3h 12m", "by": "@you", "ticket": make_ticket("x").split("-")[0] + "-DEMO1"})
    return send_card(chat_id, png, T("sample.caption") + "\n\n" + FOOT(), {"inline_keyboard": [[bt("PLANS", TB("btn.unlock"), "💎", "success", cb="plans")]]})


ASKS = {"check": None, "ban": None, "unban": None, "post": None, "story": None}


def ask(chat_id, uid, what, q=None):
    if what in MOD_NAME and not mod_on(what):
        return show_text(chat_id, off_text(what), back_kb(), q)
    pending[(chat_id, uid)] = what
    txt = T("ask." + what)
    if is_group(chat_id):
        safe(send, chat_id, txt, {"force_reply": True, "selective": True, "input_field_placeholder": "@username or link"})
        return
    return show_text(chat_id, txt, {"inline_keyboard": [[bt("CANCEL", "Cancel", "✖️", "danger", cb="home")]]}, q)


def help_text(uid):
    lines = [T("help." + m) for m in ["check"] + RADAR_MODS if mod_on(m)] + [T("help.radars")]
    t = T("help.title") + "\n\n" + Q("\n".join(lines)) + "\n\n" + T("help.plans") + ("\n" + T("help.connect") if mod_on("connect") else "") + \
        ("\n" + T("help.tip") if mod_on("check") else "")
    if is_owner(uid):
        t += "\n\n" + Q("%s <b>/admin</b> — Owner Panel (🎨 Customise · 🧩 Modules)\n%s <b>/testban @user 3h 12m</b> · <b>/testpost link 45m</b> — test alerts\n"
                        "%s <b>/grant ID plan</b> · <b>/revoke ID</b>\n%s <b>/allowgroup</b> — in a group: free for everyone there" %
                        (E("CROWN"), E("TEST"), E("DIAMOND"), E("USER")))
    return t + "\n\n" + FOOT()


def need_plan(chat_id, uid, q=None, why=None):
    return show_text(chat_id, plans_text(note("warn", "<b>%s</b>" % esc(why or TB("plan.needed")))), plans_kb(), q)


def can_radar(chat_id, uid):
    lvl, pid, slots = access_of(chat_id, uid)
    if lvl in ("none", "blocked"):
        return False, TB("plan.needed")
    if radars_of(uid) >= slots:
        return False, TB("plan.limit", slots=slots)
    return True, ""


def _dur(p):
    return "Lasts forever" if not p["days"] else "Lasts %d days from activation" % p["days"]


def _plan_head(p):
    return "%s <b>%s</b>" % (E(p["emoji"]), esc(p["name"]))


def _summary(p):
    return Q(T("buy.summary", emoji=E(p["emoji"]), price=esc(p["price"]), per=esc(p["per"]), slots=int(p["slots"]), duration=_dur(p)))


def plans_text(note_=""):
    lp = live_plans()
    lines = []
    for i, p in enumerate(lp):
        tag = T("plans.tag.life") if not p["days"] else (T("plans.tag.first") if i == 0 else "")
        if rzp_ready(p) and not p["price"].startswith("₹"):
            tag += "  (₹{:,})".format(int(p["inr"]))
        lines.append(T("plans.line", emoji=E(p["emoji"]), name=esc(p["name"]), price=esc(p["price"]), per=esc(p["per"]), tag="<i>%s</i>" % tag if tag else "",
                       slots=int(p["slots"])))
    body = ("%s <b>%s</b>\n\n" % (E("DIAMOND"), esc(ptext("PLANS_TITLE"))) + "\n".join(lines) + "\n\n" +
            E("BOLT") + " " + esc(ptext("PLANS_PERKS")) + "\n\n" + notice_line() + FOOT())
    return (note_ + "\n\n" if note_ else "") + body


def plans_kb():
    em = {"basic": "🥉", "standard": "🥈", "premium": "🥇", "lifetime": "💠"}
    rows = [[bt(p["emoji"], "%s · %s / %s" % (p["name"].replace(" Plan", ""), p["price"], p["per"].lower()), em.get(p["id"], "💎"),
                "primary" if i == len(live_plans()) // 2 else None, cb="buy:" + p["id"])] for i, p in enumerate(live_plans())]
    rows.append([bt("USER", TB("btn.myplan"), "👤", cb="myplan"), HOME()])
    return {"inline_keyboard": rows}


def manual_buy_screen(chat_id, uid, pid, q=None, top=""):
    p = PLAN[pid]
    url = contact_url()
    txt = (_plan_head(p) + "\n\n" + (top + "\n\n" if top else "") + _summary(p) + "\n\n" + T("pay.manual", uid=uid) + "\n\n" + notice_line() + FOOT())
    rows = [[bt("SUPPORT", TB("btn.pay.contact"), "💬", "success", url=url)]] if url else []
    rows.append([bt("BACK", TB("btn.allplans"), "⬅️", cb="plans"), HOME()])
    for o in OWNER_IDS:
        safe(send, int(o), "%s <b>Plan request</b> · %s <code>%s</code> wants <b>%s</b> (%s / %s)" %
             (E("DIAMOND"), esc(USERS.get(str(uid), {}).get("name", "")), uid, esc(p["name"]), esc(p["price"]), esc(p["per"])),
             {"inline_keyboard": [[bt("PLANS", "Activate %s" % p["name"].replace(" Plan", ""), "✅", "success", cb="ow:g:%s:%s" % (uid, pid))],
                                  [bt("USER", "Chat with them", "💬", url="tg://user?id=%s" % uid)]]})
    return show_text(chat_id, txt, {"inline_keyboard": rows}, q)


def method_screen(chat_id, uid, pid, q=None):
    p = PLAN[pid]
    ms = methods_for(p)
    if not ms:
        return manual_buy_screen(chat_id, uid, pid, q)
    if len(ms) == 1:
        return open_method(chat_id, uid, pid, ms[0], q)
    usd = "$%g" % plan_usd(p)
    inr = "₹{:,}".format(int(p.get("inr") or 0))
    label = {"upi": (TB("btn.pay.upi", inr=inr, usd=usd), "💳"), "crypto": (TB("btn.pay.crypto", inr=inr, usd=usd), "🪙"),
             "wallet": (TB("btn.pay.wallet", inr=inr, usd=usd), "👛"), "manual": (TB("btn.pay.manual"), "💬")}
    txt = _plan_head(p) + "\n\n" + _summary(p) + "\n\n" + T("buy.choose") + "\n\n" + FOOT()
    kb = [[bt("PLANS", label[m][0], label[m][1], "success" if m in ("upi", "crypto") else None, cb="pm:%s:%s" % (m, pid))] for m in ms]
    kb.append([bt("BACK", TB("btn.allplans"), "⬅️", cb="plans"), HOME()])
    return show_text(chat_id, txt, {"inline_keyboard": kb}, q)


def pay_screen(chat_id, uid, pid, q=None):
    p = PLAN[pid]
    try:
        lid, url = make_link(uid, pid)
    except Exception as e:
        log("razorpay link: %s" % e)
        return manual_buy_screen(chat_id, uid, pid, q, T("pay.unavailable", method="UPI / card"))
    inr = "₹{:,}".format(int(p["inr"]))
    txt = (_plan_head(p) + "\n\n" + Q(T("buy.summary", emoji=E(p["emoji"]), price=inr, per=esc(p["per"]), slots=int(p["slots"]), duration=_dur(p))) +
           "\n\n" + T("pay.upi") + "\n\n" + FOOT())
    kb = {"inline_keyboard": [[bt("PLANS", TB("btn.pay.go.upi", inr=inr), "💳", "success", url=url)],
                              [bt("REFRESH", TB("btn.pay.check"), "🔄", "primary", cb="paychk:" + lid)],
                              [bt("BACK", TB("btn.otherpay"), "⬅️", cb="buy:" + pid), HOME()]]}
    return show_text(chat_id, txt, kb, q)


def crypto_screen(chat_id, uid, pid, q=None):
    p = PLAN[pid]
    try:
        lid, url = make_crypto_invoice(uid, pid)
    except Exception as e:
        log("cryptobot invoice: %s" % e)
        for o in OWNER_IDS:
            safe(send, int(o), note("warn", "@CryptoBot refused to create an invoice: <code>%s</code> — check Owner Panel → Payments → Test." % esc(e)))
        return manual_buy_screen(chat_id, uid, pid, q, T("pay.unavailable", method="Crypto"))
    usd = "$%g" % plan_usd(p)
    txt = (_plan_head(p) + "\n\n" + Q(T("buy.summary", emoji=E(p["emoji"]), price=usd, per=esc(p["per"]), slots=int(p["slots"]), duration=_dur(p))) +
           "\n\n" + T("pay.crypto", assets=esc((cfg("CRYPTOBOT_ASSETS") or "USDT,TON,BTC").replace(",", " · "))) + "\n\n" + FOOT())
    kb = {"inline_keyboard": [[bt("PLANS", TB("btn.pay.go.crypto", usd=usd), "🪙", "success", url=url)],
                              [bt("REFRESH", TB("btn.pay.check"), "🔄", "primary", cb="paychk:" + lid)],
                              [bt("BACK", TB("btn.otherpay"), "⬅️", cb="buy:" + pid), HOME()]]}
    return show_text(chat_id, txt, kb, q)


def wallet_screen(chat_id, uid, pid, q=None):
    p = PLAN[pid]
    lines = ["%s <b>%s</b>\n<code>%s</code>" % (E("LINK"), esc(w.get("name", "Wallet")), esc(w["address"])) for w in wallets()]
    pending[(chat_id, uid)] = "txid:" + pid
    txt = (_plan_head(p) + "\n\n" + Q(T("pay.wallet", usd="$%g" % plan_usd(p), wallets="\n\n".join(lines))) + "\n\n" + FOOT())
    return show_text(chat_id, txt, {"inline_keyboard": [[bt("BACK", TB("btn.otherpay"), "⬅️", cb="buy:" + pid), HOME()]]}, q)


def myplan_screen(chat_id, uid, q=None):
    lvl, pid, slots = access_of(chat_id, uid)
    used = radars_of(uid)
    if lvl == "owner":
        body = T("myplan.owner", used=used)
    elif lvl == "plan":
        s_ = sub_of(uid)
        p = PLAN[pid]
        body = T("myplan.plan", emoji=E(p["emoji"]), plan=esc(p["name"]), used=used, slots=slots,
                 expiry=("Expires " + esc(until_text(s_))) if s_.get("until") else "Never expires")
    elif lvl == "comp":
        body = T("myplan.comp", used=used, slots=slots)
    elif cfg_int("FREE_CHECKS_PER_DAY", 0) > 0:
        fu = FREE_USED.get(str(uid), ["", 0])
        body = T("myplan.trial", left=max(0, cfg_int("FREE_CHECKS_PER_DAY", 0) - (fu[1] if fu[0] == time.strftime("%Y%m%d") else 0)))
    else:
        body = T("myplan.free")
    txt = "%s <b>%s</b>\n\n" % (E("USER"), esc(TB("btn.myplan"))) + Q(body) + "\n\n" + E("SHIELD") + " ID: <code>%s</code>\n\n" % uid + FOOT()
    rows = [[bt("PLANS", TB("btn.plans"), "💎", "primary", cb="plans")]] if lvl in ("none", "plan") else []
    rows.append([HOME()])
    return show_text(chat_id, txt, {"inline_keyboard": rows}, q)


# ═══════════════════════════════════════════════════════════════════════
#  OWNER PANEL → 🎨 CUSTOMISE  (texts, buttons, every setting)
# ═══════════════════════════════════════════════════════════════════════
SECRET_KEYS = ("TOKEN", "SECRET", "COOKIE", "SESSIONID", "API_KEY", "PROXY")
HIDDEN_KEYS = {"TELEGRAM_TOKEN", "OWNER_IDS"}


def custom_home(chat_id, q=None, msg=""):
    n = len(S.get("TEXTS") or {})
    txt = (H("SPARKLE", "CUSTOMISE") + "\n\n" + (msg + "\n\n" if msg else "") +
           Q("%s <b>Texts &amp; buttons</b> — every message and button users see (%d changed)\n"
             "%s <b>All settings</b> — every option of the bot, one by one\n%s <b>Emojis</b> — premium emoji IDs\n"
             "%s <b>Plans &amp; Prices</b> — plans, amounts, plan texts" % (E("LIST"), n, E("GEAR"), E("SPARKLE"), E("DIAMOND"))) +
           "\n\n" + E("SELECT") + " <i>Send texts with normal Telegram formatting — bold, italic, links and premium emoji are kept.</i>\n\n" + FOOT())
    kb = [[bt("LIST", "Texts & buttons", "📝", "primary", cb="ow:cz:cats")], [bt("GEAR", "All settings", "⚙️", "primary", cb="ow:cz:set:0")],
          [bt("SPARKLE", "Emojis", "💎", cb="ow:emoji"), bt("PLANS", "Plans & Prices", "💎", cb="ow:plans")],
          [bt("LIST", "Modules · show / hide features", "🧩", "primary", cb="ow:md")],
          [bt("REFRESH", "Reset all texts", "♻️", "danger", cb="ow:cz:resetall")], ow_back()]
    return show_text(chat_id, txt, {"inline_keyboard": kb}, q)


def custom_cats(chat_id, q=None):
    ch = S.get("TEXTS") or {}
    kb, row = [], []
    for c in TEXT_CATS:
        keys = [k for k, v in TEXTS.items() if v[0] == c]
        nch = sum(1 for k in keys if k in ch)
        row.append(bt("LIST", "%s%s" % (c, " · %d✎" % nch if nch else ""), "", cb="ow:cz:c:%d" % TEXT_CATS.index(c)))
        if len(row) == 2:
            kb.append(row)
            row = []
    if row:
        kb.append(row)
    kb.append([bt("BACK", "Customise", "⬅️", cb="ow:cz")])
    return show_text(chat_id, H("LIST", "TEXTS & BUTTONS") + "\n\n" + Q("Pick a section.") + "\n\n" + FOOT(), {"inline_keyboard": kb}, q)


def custom_list(chat_id, ci, q=None, msg=""):
    c = TEXT_CATS[ci]
    ch = S.get("TEXTS") or {}
    keys = [k for k, v in TEXTS.items() if v[0] == c]
    kb = [[bt("LIST", ("✎ " if k in ch else "") + TEXTS[k][1], "", cb="ow:cz:k:" + k)] for k in keys]
    kb.append([bt("BACK", "Sections", "⬅️", cb="ow:cz:cats")])
    return show_text(chat_id, H("LIST", c.upper()) + "\n\n" + (msg + "\n\n" if msg else "") + Q("Tap a text to see it and change it. ✎ = changed by you.") + "\n\n" + FOOT(),
                     {"inline_keyboard": kb}, q)


def custom_key(chat_id, key, q=None, msg=""):
    cat, label, default = TEXTS[key]
    cur = _tpl(key)
    ph = sorted(set(re.findall(r"\{([a-z_]+)\}", default)) | {"brand", "tagline", "time", "platforms"})
    pending[(chat_id, chat_id)] = "ow:cz:in:" + key
    preview = T(key, **{p: "<i>%s</i>" % p for p in ph if p not in ("brand", "tagline", "time", "platforms", "fbhint", "fbposthint")})
    txt = (H("LIST", label.upper()) + "\n\n" + (msg + "\n\n" if msg else "") +
           "<b>Now looks like:</b>\n" + Q(preview) + "\n\n" +
           "<b>Placeholders:</b> " + " ".join("<code>{%s}</code>" % p for p in ph) + "\n" +
           "<b>Premium emoji:</b> paste it, or <code>{e:NAME}</code>\n\n" +
           E("SELECT") + " <i>Send the new text now — or tap Reset.</i>")
    kb = [[bt("REFRESH", "Reset to default", "♻️", "danger", cb="ow:cz:r:" + key)],
          [bt("BACK", cat, "⬅️", cb="ow:cz:c:%d" % TEXT_CATS.index(cat))]]
    return show_text(chat_id, txt, {"inline_keyboard": kb}, q)


def editable_settings():
    return [k for k in CONFIG if k not in HIDDEN_KEYS and not k.startswith("EMOJI_")]


def settings_page(chat_id, page, q=None, msg=""):
    keys = editable_settings()
    per = 10
    page = max(0, min(page, (len(keys) - 1) // per))
    chunk = keys[page * per:(page + 1) * per]
    def show(k):
        v = cfg(k)
        if any(s_ in k for s_ in SECRET_KEYS) and v:
            v = "••••" + v[-4:]
        return (v[:40] + "…") if len(v) > 40 else (v or "—")
    lines = ["<code>%s</code> = %s%s" % (k, esc(show(k)), " ✎" if k in S else "") for k in chunk]
    kb = [[bt("GEAR", k, "", cb="ow:cz:s:" + k)] for k in chunk]
    nav = []
    if page > 0:
        nav.append(bt("BACK", "Prev", "⬅️", cb="ow:cz:set:%d" % (page - 1)))
    if (page + 1) * per < len(keys):
        nav.append(bt("PLAY", "Next", "➡️", cb="ow:cz:set:%d" % (page + 1)))
    if nav:
        kb.append(nav)
    kb.append([bt("BACK", "Customise", "⬅️", cb="ow:cz")])
    return show_text(chat_id, H("GEAR", "ALL SETTINGS · %d/%d" % (page + 1, (len(keys) - 1) // per + 1)) + "\n\n" + (msg + "\n\n" if msg else "") +
                     Q("\n".join(lines)) + "\n\n" + E("SELECT") + " <i>Tap one to change it. ✎ = changed by you.</i>", {"inline_keyboard": kb}, q)


def setting_key(chat_id, k, q=None):
    pending[(chat_id, chat_id)] = "ow:cz:sin:" + k
    secret = any(s_ in k for s_ in SECRET_KEYS)
    v = cfg(k)
    txt = (H("GEAR", k) + "\n\n" + Q("<b>Now:</b> <code>%s</code>\n<b>Default:</b> <code>%s</code>" %
                                     (esc(("••••" + v[-4:]) if secret and v else (v or "—")), esc(("••••" if secret and CONFIG.get(k) else CONFIG.get(k)) or "—"))) +
           "\n\n" + E("SELECT") + " <i>Send the new value" + (" (I delete your message)" if secret else "") + " — or tap Reset.</i>")
    idx = editable_settings().index(k) if k in editable_settings() else 0
    kb = [[bt("REFRESH", "Reset to default", "♻️", "danger", cb="ow:cz:sr:" + k)], [bt("BACK", "All settings", "⬅️", cb="ow:cz:set:%d" % (idx // 10))]]
    return show_text(chat_id, txt, {"inline_keyboard": kb}, q)


_owner_callback_base = owner_callback
_owner_input_base = owner_input
_owner_home_base = owner_home
_payments_screen_base = payments_screen
_manual_buy_base = manual_buy_screen
_show_text_base = show_text
_CAPTURE = []


def show_text(chat_id, text, kb=None, query=None):
    if query == "capture":                       # lets the wrappers below reuse a screen and add to it
        _CAPTURE.append((text, kb))
        return None
    return _show_text_base(chat_id, text, kb, query)


def _capture(fn, *a):
    _CAPTURE.clear()
    fn(*a)
    return _CAPTURE[-1] if _CAPTURE else ("", {"inline_keyboard": []})


def owner_home(chat_id, q=None, msg=""):
    """Same Owner Panel, with 🎨 Customise on top."""
    txt, kb = _capture(_owner_home_base, chat_id, "capture", msg)
    kb = {"inline_keyboard": [[bt("SPARKLE", "Customise", "🎨", "success", cb="ow:cz"), bt("LIST", "Modules", "🧩", "success", cb="ow:md")]] + kb["inline_keyboard"]}
    return show_text(chat_id, txt, kb, q)


def owner_callback(q, chat_id, a):
    if a == "cz":
        return custom_home(chat_id, q)
    if a == "cz:cats":
        return custom_cats(chat_id, q)
    if a.startswith("cz:c:"):
        return custom_list(chat_id, int(a[5:]), q)
    if a.startswith("cz:k:") and a[5:] in TEXTS:
        return custom_key(chat_id, a[5:], q)
    if a.startswith("cz:r:") and a[5:] in TEXTS:
        t = dict(S.get("TEXTS") or {})
        t.pop(a[5:], None)
        set_s("TEXTS", t)
        return custom_key(chat_id, a[5:], q, note("ok", "Back to default."))
    if a == "cz:resetall":
        set_s("TEXTS", {})
        return custom_home(chat_id, q, note("ok", "All texts are back to default."))
    if a.startswith("cz:set:"):
        return settings_page(chat_id, int(a[7:]), q)
    if a.startswith("cz:s:") and a[5:] in CONFIG:
        return setting_key(chat_id, a[5:], q)
    if a.startswith("cz:sr:") and a[6:] in CONFIG:
        set_s(a[6:], None)
        return settings_page(chat_id, editable_settings().index(a[6:]) // 10, q, note("ok", "<code>%s</code> reset to default." % a[6:]))
    if a == "cbtest":
        return payments_screen(chat_id, q, crypto_selftest())
    return _owner_callback_base(q, chat_id, a)


def crypto_selftest():
    if not cb_token():
        return note("err", "No @CryptoBot token saved yet — tap <b>CryptoBot token</b> and paste it.")
    try:
        me = cb_api("getMe")
    except Exception as e:
        return note("err", "@CryptoBot refused the token: <code>%s</code>%s" % (esc(e), " — this token may be for the <b>testnet</b> bot: send it again with the word <code>testnet</code> after it." if "UNAUTHORIZED" in str(e).upper() and cfg("CRYPTOBOT_TESTNET") != "1" else ""))
    try:
        inv = cb_api("createInvoice", currency_type="fiat", fiat="USD", amount="1.00",
                     accepted_assets=cfg("CRYPTOBOT_ASSETS") or "USDT,TON,BTC", description="Test invoice (not for payment)", expires_in=60)
        made = "and a $1 test invoice was created (#%s, expires in 1 min)" % inv.get("invoice_id")
    except Exception as e:
        return note("warn", "Token works (app <b>%s</b>) but creating an invoice failed: <code>%s</code>" % (esc(me.get("name", "")), esc(e)))
    return note("ok", "@CryptoBot app <b>%s</b> works%s %s — buyers will see Crypto." % (esc(me.get("name", "")), " (testnet)" if cfg("CRYPTOBOT_TESTNET") == "1" else "", made))


def owner_input(msg, chat_id, a):
    if a.startswith("cz:in:") and a[6:] in TEXTS:
        key = a[6:]
        pending.pop((chat_id, chat_id), None)
        raw = msg.get("text") or msg.get("caption") or ""
        if not raw.strip():
            return custom_key(chat_id, key, msg=note("err", "Send text."))
        html = raw[5:].strip() if raw.lower().startswith("html:") else entities_html(raw, msg.get("entities") or msg.get("caption_entities"))
        if raw.strip().lower() in ("reset", "default"):
            t = dict(S.get("TEXTS") or {})
            t.pop(key, None)
            set_s("TEXTS", t)
            return custom_key(chat_id, key, msg=note("ok", "Back to default."))
        prob = html_problem(html)
        if prob:
            return custom_key(chat_id, key, msg=note("err", "Formatting problem: %s — nothing changed." % esc(prob)))
        old = dict(S.get("TEXTS") or {})
        t = dict(old)
        t[key] = html
        set_s("TEXTS", t)
        try:                                              # Telegram must accept it, otherwise undo
            sample = T(key, **{p_: p_ for p_ in re.findall(r"\{([a-z_]+)\}", html)})
            m = tg("sendMessage", chat_id=chat_id, text=(TB(key) if key.startswith("btn.") else sample) or "·", parse_mode="HTML")
            delete_msg(chat_id, m["message_id"])
        except Exception as e:
            set_s("TEXTS", old)
            return custom_key(chat_id, key, msg=note("err", "Telegram didn't accept that formatting (%s) — nothing changed." % esc(e)))
        return custom_key(chat_id, key, msg=note("ok", "Saved — this is live now."))
    if a.startswith("cz:sin:") and a[7:] in CONFIG:
        k = a[7:]
        pending.pop((chat_id, chat_id), None)
        v = (msg.get("text") or "").strip()
        if any(s_ in k for s_ in SECRET_KEYS):
            delete_msg(chat_id, msg["message_id"])
        if v.lower() in ("reset", "default"):
            set_s(k, None)
        else:
            set_s(k, "" if v.lower() in ("empty", "none", "-clear") else v)
        return settings_page(chat_id, editable_settings().index(k) // 10, msg=note("ok", "<code>%s</code> saved." % k))
    return _owner_input_base(msg, chat_id, a)


def pay_debug_one(p):
    ms = methods_for(p)
    why = []
    if method_on("upi") and "upi" not in ms:
        why.append("UPI hidden: " + ("no Razorpay keys" if not all(rzp_keys()) else "plan has no ₹ amount"))
    if method_on("crypto") and "crypto" not in ms:
        why.append("Crypto hidden: " + ("no @CryptoBot token saved" if not cb_token() else "plan has no $ amount"))
    if method_on("wallet") and "wallet" not in ms:
        why.append("Wallet hidden: " + ("no wallets added" if not wallets() else "plan has no $ amount"))
    for m in ("upi", "crypto", "wallet", "manual"):
        if not method_on(m):
            why.append("%s switched OFF" % m.upper())
    return "<b>%s</b>%s" % (esc(", ".join(ms) or "none"), (" · <i>%s</i>" % esc("; ".join(why))) if why else "")


def pay_debug():
    """Per plan: which checkout buyers get, and why any is missing (owner only)."""
    return "\n".join("%s <b>%s</b> → %s" % (E(p["emoji"]), esc(p["name"].replace(" Plan", "")), pay_debug_one(p)) for p in live_plans())


def payments_screen(chat_id, q=None, msg=""):
    txt, kb = _capture(_payments_screen_base, chat_id, "capture", msg)
    txt = txt.rsplit("\n\n", 1)[0] + "\n\n<b>What buyers see per plan:</b>\n" + Q(pay_debug()) + "\n\n" + FOOT()
    return show_text(chat_id, txt, kb, q)


def manual_buy_screen(chat_id, uid, pid, q=None, top=""):
    if is_owner(uid) and pid in PLAN:                  # owners see why there's no automatic checkout
        top = (top + "\n\n" if top else "") + note("info", "<i>Owner view:</i> methods for this plan → %s" % pay_debug_one(PLAN[pid]))
    return _manual_buy_base(chat_id, uid, pid, q, top)


# ═══════════════════════════════════════════════════════════════════════
#  UNBAN RADAR  ·  watch a banned / unavailable account, ping when it's back
# ═══════════════════════════════════════════════════════════════════════
INFO_KEYS = ("fullName", "followers", "following", "posts", "avatar", "verified", "kind", "second", "platform", "pk")


def down_kb(key):
    """Under an 'account down' card: open it, and offer Unban Radar."""
    rows = [[open_btn(key)]]
    if mod_on("unban"):
        rows.append([bt("BACK", TB("btn.unban"), "🎉", "success", cb="go:" + remember(("unban", key)))])
    rows.append([HOME()])
    return {"inline_keyboard": rows}


def start_unban(chat_id, uid, by, text):
    ok, why = can_radar(chat_id, uid)
    if not ok:
        return teaser(chat_id, uid, text, what="unban") if not has_access(chat_id, uid) else need_plan(chat_id, uid, why=why)
    key = clean_user(text)
    if not key:
        return send(chat_id, note("err", "Send an Instagram @username or a Facebook profile link."), back_kb())
    with LOCK:
        e = W["unban"].get(key)
        if e and str(chat_id) in e["chats"]:
            return send(chat_id, note("info", "Already watching %s for an unban here." % at(key)), back_kb())
    done = processing(chat_id, handle(key))
    try:
        r = check_ig(key, False, True)
        if r.get("banned") is False:
            r = hd_photo(dict(r), key)
            png = account_card(key, r, "active", by, label="Already Live")
            rows = [[open_btn(key)]]
            if mod_on("ban"):
                rows.append([bt("BAN", TB("btn.ban"), "🎯", "success", cb="go:" + remember(("ban", key)))])
            rows.append([HOME()])
            return send_card(chat_id, png, T("unban.already", link=LNK(key)) + "\n\n" +
                             Q(E("ONLINE") + " Nothing to wait for — %s shows it live." % pw(key) +
                               ("\n" + E("TARGET") + " <i>Use Ban Radar to get pinged if it goes down.</i>" if mod_on("ban") else "")) + "\n\n" + FOOT(),
                             {"inline_keyboard": rows})
        now = time.time()
        old = (W["ban"].get(key) or {}).get("info") or {}
        with LOCK:
            e = W["unban"].setdefault(key, {"chats": {}, "info": dict(old), "meta": {}, "unknown": r.get("banned") is None,
                                            "next": now + CHECK_INTERVAL, "busy": False})
            e["chats"][str(chat_id)] = {"by": str(uid), "name": by, "since": now}
        save_soon()
        png = account_card(key, e.get("info") or {}, "watching_unban", by, since=now)
        lines = [E("SHIELD") + " <b>Status:</b> " + ("🔴 Banned / unavailable" if r.get("banned") is True else "checking…"),
                 E("TRACK") + " <b>Radar:</b> every ~%ds · %s" % (int(radar_interval()), pw(key)), T("unban.bell")]
        if r.get("banned") is None:
            lines.append(E("WARN") + " <i>%s didn't answer clearly yet — the radar settles on the first clear answer.</i>" % pw(key))
        send_card(chat_id, png, T("unban.on", link=LNK(key)) + "\n\n" + Q("\n".join(lines)) + "\n\n" + FOOT(),
                  radar_kb("unban", key, ig_url(key), "Open on " + pw(key)))
    finally:
        done()


def poll_unban(key):
    e = W["unban"].get(key)
    if not e:
        return
    r = check_ig(key, low=True)
    if r.get("banned") is None:
        return
    if r.get("banned") is True:
        if e.get("unknown"):
            with LOCK:
                e["unknown"] = False
            save_soon()
        return
    if not confirm(lambda: check_ig(key, low=True, fresh=True).get("banned"), False):
        return
    with LOCK:
        e = W["unban"].pop(key, None)
    if not e:
        return
    save_soon()
    if not e.get("unknown"):
        STATS["unbans"] = STATS.get("unbans", 0) + 1
    try:
        r = hd_photo(dict(r), key)
    except Exception:
        pass
    info = dict(e.get("info") or {}, **{k: r.get(k) for k in INFO_KEYS if r.get(k) not in (None, "", "N/A")})

    def alert(cid, s):
        watched = short_dur(time.time() - s.get("since", time.time()))
        if e.get("unknown"):
            png = account_card(key, info, "active", s.get("name"), label="Already Live")
            cap = T("alert.unban.was", link=LNK(key)) + "\n\n" + Q(E("ONLINE") + " The first clear answer showed it live — it wasn't banned.") + "\n\n" + FOOT()
        else:
            png = account_card(key, info, "recovered", s.get("name"), tat=watched)
            lines = [E("BACK") + " <b>%s account is back / restored</b>" % pw(key), E("TAT") + " <b>Turnaround:</b> " + watched]
            if info.get("followers") not in (None, "N/A"):
                lines.append(E("FOLLOWERS") + " <b>Now:</b> %s followers" % esc(info["followers"]))
            cap = T("alert.unban", link=LNK(key)) + "\n\n" + Q("\n".join(lines)) + "\n\n" + FOOT()
        mention = ('<a href="tg://user?id=%s">%s</a> ' % (s.get("by"), esc(s.get("name", "")))) if is_group(cid) and s.get("by") else ""
        rows = [[open_btn(key)]]
        if mod_on("ban"):
            rows.append([bt("BAN", TB("btn.ban"), "🎯", "success", cb="go:" + remember(("ban", key)))])
        rows.append([HOME()])
        send_card(cid, png, mention + cap, {"inline_keyboard": rows})
        if s.get("by") and s["by"] not in relayed:
            relayed.add(s["by"])
            relay(s["by"], png, cap, 0x22C55E)
    relayed = set()
    fan_out(e, alert)


# ── every feature entry point respects the Modules switches ──
def _is_fb_target(text):
    key = clean_user(text)
    url = clean_post_url(text)
    return bool((key and is_fb(key)) or (url and ("facebook.com" in url or "fb.watch" in url or "fb.com" in url)))


def _gate(mod, fn):
    def gated(chat_id, uid, by, text):
        if not mod_on(mod):
            return send(chat_id, off_text(mod), back_kb())
        if not mod_on("facebook") and _is_fb_target(text):
            return send(chat_id, T("fb.off"), back_kb())
        return fn(chat_id, uid, by, text)
    gated.__name__ = fn.__name__
    return gated


do_check = _gate("check", do_check)
start_ban = _gate("ban", start_ban)
start_post = _gate("post", start_post)
start_story = _gate("story", start_story)
start_unban = _gate("unban", start_unban)

CMD_MOD = {"check": "check", "banwatch": "ban", "unbanwatch": "unban", "postwatch": "post", "storywatch": "story",
           "connect": "connect", "help": "help", "myplan": "myplan", "plan": "myplan"}


def cmd_list():
    return [(c, d) for c, d in COMMANDS if c not in CMD_MOD or mod_on(CMD_MOD[c])]


def sync_commands():
    cl = [{"command": c, "description": d} for c, d in cmd_list()]
    safe(tg, "setMyCommands", commands=cl)
    safe(tg, "setMyCommands", commands=cl + [{"command": "admin", "description": "👑 Owner Panel"}], scope={"type": "all_private_chats"})


_on_message_base = on_message
_on_callback_base = on_callback


def on_message(msg):
    chat_id = msg["chat"]["id"]
    uid = (msg.get("from") or {}).get("id")
    text = (msg.get("text") or msg.get("caption") or "").strip()
    if not uid:
        return
    if is_group(chat_id) and not mod_on("groups") and not is_owner(uid):
        return
    if text.startswith("/") and allowed(chat_id, uid):
        parts = text.split(None, 1)
        cmd = parts[0][1:].split("@")[0].lower()
        if "@" in parts[0] and BOT_USERNAME and parts[0].split("@")[1].lower() != BOT_USERNAME.lower():
            return
        arg = parts[1].strip() if len(parts) > 1 else ""
        if cmd in CMD_MOD and not mod_on(CMD_MOD[cmd]):
            return send(chat_id, off_text(CMD_MOD[cmd]), back_kb())
        if cmd == "unbanwatch":
            if not arg:
                return ask(chat_id, uid, "unban")
            pending.pop((chat_id, uid), None)
            return start_unban(chat_id, uid, uname(msg), arg)
    elif text and pending.get((chat_id, uid)) == "unban" and allowed(chat_id, uid):
        pending.pop((chat_id, uid), None)
        return start_unban(chat_id, uid, uname(msg), text)
    return _on_message_base(msg)


def on_callback(q):
    data = q.get("data") or ""
    chat_id = q["message"]["chat"]["id"]
    uid = q["from"]["id"]
    mod = {"sample": "sample", "help": "help", "myplan": "myplan"}.get(data) or ("connect" if data.startswith("cx:") else None)
    if mod and not mod_on(mod):
        return safe(tg, "answerCallbackQuery", callback_query_id=q["id"], text="%s is turned off." % MOD_NAME[mod], show_alert=True)
    if data.startswith("go:") and (SHORT.get(data[3:]) or ("",))[0] == "unban":
        safe(tg, "answerCallbackQuery", callback_query_id=q["id"])
        if not allowed(chat_id, uid):
            return
        return start_unban(chat_id, uid, uname(q), SHORT[data[3:]][1])
    return _on_callback_base(q)


def modules_screen(chat_id, q=None, msg=""):
    lines = ["%s %s <b>%s</b>" % ("✅" if mod_on(m) else "🚫", ic, esc(n)) for m, n, ic in MODULES]
    txt = (H("SPARKLE", "MODULES") + "\n\n" + (msg + "\n\n" if msg else "") + Q("\n".join(lines)) + "\n\n" +
           E("SELECT") + " <i>Tap to show / hide a feature for everyone. Hidden features vanish from menus, commands, help and sales screens. "
                         "Radars that are already running keep running.</i>\n\n" + FOOT())
    kb = _pairs([bt("PLAY" if not mod_on(m) else "STOP", ("✅ " if mod_on(m) else "🚫 ") + n, "", "success" if mod_on(m) else None, cb="ow:md:" + m)
                 for m, n, ic in MODULES])
    kb.append([bt("REFRESH", "Show everything", "♻️", cb="ow:md:*all")])
    kb.append(ow_back())
    return show_text(chat_id, txt, {"inline_keyboard": kb}, q)


_owner_callback_mid = owner_callback


def owner_callback(q, chat_id, a):
    if a == "md":
        return modules_screen(chat_id, q)
    if a.startswith("md:"):
        m = a[3:]
        cur = {mm: mod_on(mm) for mm, _, _ in MODULES}
        if m == "*all":
            cur = {mm: True for mm in cur}
            msg = note("ok", "Every feature is visible.")
        elif m in cur:
            cur[m] = not cur[m]
            msg = note("ok", "<b>%s</b> is now <b>%s</b>." % (esc(MOD_NAME[m]), "ON" if cur[m] else "OFF"))
        else:
            return modules_screen(chat_id, q)
        set_s("MODULES", cur)
        BG.submit(sync_commands)                     # update the bot's / menu in the background
        return modules_screen(chat_id, q, msg)
    return _owner_callback_mid(q, chat_id, a)


WORKERS = ThreadPoolExecutor(max_workers=12, thread_name_prefix="upd")


def handle_update(u):
    try:
        if "message" in u:
            on_message(u["message"])
        elif "callback_query" in u:
            on_callback(u["callback_query"])
    except Exception:
        log(traceback.format_exc())


def polling():
    offset = 0
    while True:
        try:
            j = TG.post(API + "getUpdates", data={"offset": offset, "timeout": 50,
                                                  "allowed_updates": json.dumps(["message", "callback_query"])}, timeout=65).json()
            if not j.get("ok"):
                log("getUpdates: %s" % j.get("description"))
                time.sleep(5 if j.get("error_code") == 409 else 2)
                continue
            for u in j.get("result") or []:
                offset = u["update_id"] + 1
                WORKERS.submit(handle_update, u)
        except Exception as e:
            log("polling: %s" % e)
            time.sleep(3)


# ═══════════════════════════════════════════════════════════════════════
#  KEEP-ALIVE (Render) + START
# ═══════════════════════════════════════════════════════════════════════
STARTED = time.time()
web = Flask(__name__)


@web.route("/")
def home_page():
    return "%s is running · %d on radar" % (BRAND, sum(len(m) for m in W.values()))


@web.route("/health")
def health():
    return {"ok": True, "radars": sum(len(m) for m in W.values()), "up": int(time.time() - STARTED)}


def main():
    global BOT_USERNAME
    if not TOKEN:
        raise SystemExit("ERROR: put your bot token in CONFIG['TELEGRAM_TOKEN'] (or the TELEGRAM_TOKEN env var).")
    apply_settings()
    if not OWNER_IDS:
        log("WARNING: OWNER_IDS is empty — send /id to the bot, then put that number in CONFIG['OWNER_IDS'].")
    global BOT_ID
    me = safe(tg, "getMe") or {}
    BOT_USERNAME = me.get("username", "")
    BOT_ID = me.get("id", 0)
    safe(tg, "deleteWebhook", drop_pending_updates=False)
    load_db()
    sync_commands()
    try:
        signal.signal(signal.SIGTERM, flush_and_exit)
    except Exception:
        pass
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    Thread(target=lambda: web.run(host="0.0.0.0", port=int(os.environ.get("PORT", "10000"))), daemon=True).start()
    for fn in (saver_loop, cloud_loop, scheduler_loop, subs_loop, pay_loop):
        Thread(target=fn, daemon=True).start()
    save_soon()
    log("%s online as @%s" % (BRAND, BOT_USERNAME))
    polling()


# ═══════════════════════════════════════════════════════════════════════
#  FORCE JOIN  ·  require membership of one or more channels/groups first.
#  Channels are set in Owner Panel → Customise → All settings → FORCE_JOIN
#  (comma-separated, e.g. "@Fuctuals,@Other"). Owners are never gated.
# ═══════════════════════════════════════════════════════════════════════
def force_list():
    return [c.strip() for c in cfg("FORCE_JOIN").replace(" ", ",").split(",") if c.strip()]


_FJ_CACHE = {}


def _is_member(uid, ch):
    try:
        m = tg("getChatMember", chat_id=ch, user_id=uid)
        return (m or {}).get("status") not in ("left", "kicked")
    except Exception:
        return True                      # bot not admin / can't check → never lock people out


def missing_join(uid):
    if is_owner(uid):
        return []
    now = time.time()
    hit = _FJ_CACHE.get(uid)
    if hit and now - hit[0] < 20 and not hit[1]:
        return []                        # recently confirmed fully joined
    miss = [c for c in force_list() if not _is_member(uid, c)]
    _FJ_CACHE[uid] = (now, bool(miss))
    return miss


def join_screen(chat_id, uid, q=None):
    miss = missing_join(uid)
    if not miss:
        return False
    rows = []
    for c in miss:
        u = c.lstrip("@")
        rows.append([bt("LINK", "Join " + c, "📣", "primary", url=("https://t.me/" + u) if not c.startswith("-") else None)])
    rows.append([bt("OK", "I've joined", "✅", "success", cb="fj:check")])
    custom = cfg("FORCE_JOIN_TEXT").strip()
    txt = custom or (H("BELL", "JOIN TO CONTINUE") + "\n\n" +
                     Q("%s Join our channel%s below to unlock <b>%s</b>." % (E("SELECT"), "s" if len(miss) > 1 else "", esc(BRAND))) +
                     "\n\n" + FOOT())
    show_text(chat_id, txt, {"inline_keyboard": rows}, q)
    return True


_fj_on_message = on_message
_fj_on_callback = on_callback


def on_message(msg):
    chat_id = msg.get("chat", {}).get("id")
    uid = (msg.get("from") or {}).get("id")
    if uid and not is_group(chat_id) and force_list() and not is_owner(uid) and allowed(chat_id, uid):
        if join_screen(chat_id, uid):
            return
    return _fj_on_message(msg)


def on_callback(q):
    data = q.get("data") or ""
    chat_id = q["message"]["chat"]["id"]
    uid = q["from"]["id"]
    if data == "fj:check":
        _FJ_CACHE.pop(uid, None)
        if missing_join(uid):
            return safe(tg, "answerCallbackQuery", callback_query_id=q["id"], text="You haven't joined yet — join, then tap again.", show_alert=True)
        safe(tg, "answerCallbackQuery", callback_query_id=q["id"], text="Welcome in!")
        return _fj_on_message({"chat": {"id": chat_id}, "from": q["from"], "text": "/start"})
    if not is_group(chat_id) and force_list() and not is_owner(uid) and allowed(chat_id, uid):
        if join_screen(chat_id, uid, q):
            return safe(tg, "answerCallbackQuery", callback_query_id=q["id"])
    return _fj_on_callback(q)


if __name__ == "__main__":
    if os.name == "posix" and not os.environ.get("MALLOC_ARENA_MAX"):
        os.environ["MALLOC_ARENA_MAX"] = "2"
        try:
            os.execv(sys.executable, [sys.executable] + sys.argv)
        except Exception:
            pass
    main()
