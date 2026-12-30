import hashlib
import hmac
import html
import io
import json
import logging
import random
import re
import time
import uuid
from datetime import date, datetime, timedelta, timezone

import extra_streamlit_components as stx
import gspread
import pandas as pd
import streamlit as st
from google.oauth2.service_account import Credentials
from gspread_formatting import CellFormat, Color, TextFormat, format_cell_range

try:
    import segno
except ImportError:
    segno = None

# =========================================================
# Monito System - General Use + Audited Production Version
# - Pure gspread + Auto-Retry/Reconnect + Caching
# - แยกหน้า Player / Register (?mode=register) / Public (?mode=public) / Admin (?mode=admin)
# - การ์ดบัดดี้ 3 กล่อง + Reveal Animation + Offline Card Download
# - QR Code Generator + Theme Presets + History (UID & Group_ID)
# =========================================================

logger = logging.getLogger("monito")

st.set_page_config(page_title="Monito System", page_icon="🎁", layout="centered")

st.markdown(
    """
    <style>
        :root {
            --bg-canvas: #f4f7f6;
            --bg-surface: #ffffff;
            --bg-subtle: #eef3f2;
            --text-primary: #1e293b;
            --text-secondary: #334155;
            --text-muted: #64748b;
            --border-subtle: #dbe3e8;
            --accent-primary: #2e86de;
            --accent-soft: #eff6ff;
            --allergy-bg: #fff8e6;
            --allergy-border: #f39c12;
            --allergy-text: #7d4e00;
            --fav-bg: #fff0f5;
            --fav-border: #e84393;
            --fav-text: #5b1837;
            --note-bg: #f0f6ff;
            --note-border: #2e86de;
            --note-text: #1b3b5f;
            --danger: #dc2626;
            --danger-bg: #fef2f2;
            --danger-border: #fecaca;
            --radius-card: 16px;
            --radius-box: 12px;
            --radius-control: 10px;
            --shadow-card: 0 8px 24px rgba(15, 23, 42, 0.06), 0 2px 6px rgba(15, 23, 42, 0.03);
            --shadow-sm: 0 2px 8px rgba(15, 23, 42, 0.04);
        }

        html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
            background-color: var(--bg-canvas) !important;
            color: var(--text-primary) !important;
            color-scheme: light !important;
            font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans Thai", sans-serif;
        }

        .block-container {
            max-width: 760px;
            padding-top: 1.5rem !important;
            padding-bottom: 2.5rem !important;
            padding-left: 1rem !important;
            padding-right: 1rem !important;
        }

        .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5,
        .stApp p, .stApp label, .stApp li,
        [data-testid="stMarkdownContainer"] p,
        [data-testid="stWidgetLabel"] p {
            color: var(--text-primary);
        }

        .stApp [data-testid="stCaptionContainer"],
        .stApp [data-testid="stCaptionContainer"] p {
            color: var(--text-muted) !important;
            font-size: 0.88rem;
            line-height: 1.5;
        }

        .stApp [data-testid="stBaseButton-header"] { color: var(--text-primary) !important; }

        /* Inputs & Selects — crisp light contrast + >=44px touch target */
        div[data-baseweb="select"] > div {
            background-color: var(--bg-surface) !important;
            color: var(--text-primary) !important;
            border: 1.5px solid var(--border-subtle) !important;
            border-radius: var(--radius-control) !important;
            min-height: 44px !important;
            box-shadow: var(--shadow-sm);
            transition: border-color 0.15s ease, box-shadow 0.15s ease;
        }
        div[data-baseweb="select"] > div:focus-within {
            border-color: var(--accent-primary) !important;
            box-shadow: 0 0 0 3px rgba(46, 134, 222, 0.14);
        }
        div[data-baseweb="select"] * { color: var(--text-primary) !important; }

        div[data-baseweb="input"] > div,
        div[data-baseweb="textarea"] > div {
            background-color: var(--bg-surface) !important;
            border: 1.5px solid var(--border-subtle) !important;
            border-radius: var(--radius-control) !important;
            color: var(--text-primary) !important;
        }
        div[data-baseweb="input"] input,
        div[data-baseweb="textarea"] textarea {
            color: var(--text-primary) !important;
            -webkit-text-fill-color: var(--text-primary) !important;
            min-height: 42px;
        }
        div[data-baseweb="input"] > div:focus-within,
        div[data-baseweb="textarea"] > div:focus-within {
            border-color: var(--accent-primary) !important;
            box-shadow: 0 0 0 3px rgba(46, 134, 222, 0.14);
        }

        /* Buttons — >=44px touch targets & subtle purposeful micro-interactions */
        div[data-testid="stButton"] > button,
        div[data-testid="stDownloadButton"] > button,
        div[data-testid="stFormSubmitButton"] > button {
            min-height: 46px !important;
            border-radius: var(--radius-control) !important;
            font-weight: 700 !important;
            font-size: 0.96rem !important;
            padding: 0.55rem 1rem !important;
            border: 1.5px solid var(--border-subtle);
            box-shadow: var(--shadow-sm);
            transition: transform 0.14s ease, box-shadow 0.14s ease, border-color 0.14s ease, background-color 0.14s ease;
            width: 100%;
        }
        div[data-testid="stButton"] > button:not([kind="primary"]),
        div[data-testid="stDownloadButton"] > button:not([kind="primary"]),
        div[data-testid="stFormSubmitButton"] > button:not([kind="primary"]) {
            background-color: var(--bg-surface) !important;
            color: var(--text-primary) !important;
        }
        div[data-testid="stButton"] > button:hover,
        div[data-testid="stDownloadButton"] > button:hover,
        div[data-testid="stFormSubmitButton"] > button:hover {
            transform: translateY(-1px);
            box-shadow: 0 6px 14px rgba(15, 23, 42, 0.08);
            border-color: var(--accent-primary);
        }
        div[data-testid="stButton"] > button:active,
        div[data-testid="stDownloadButton"] > button:active,
        div[data-testid="stFormSubmitButton"] > button:active {
            transform: translateY(0) scale(0.99);
        }
        div[data-testid="stButton"] > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button[kind="primary"] {
            background-color: var(--accent-primary) !important;
            border-color: var(--accent-primary) !important;
            color: #ffffff !important;
        }
        div[data-testid="stButton"] > button[kind="primary"] *,
        div[data-testid="stFormSubmitButton"] > button[kind="primary"] * {
            color: #ffffff !important;
        }

        /* Hero Header */
        .monito-hero {
            background: var(--bg-surface);
            border: 1px solid var(--border-subtle);
            border-top: 5px solid var(--accent-primary);
            border-radius: var(--radius-card);
            padding: 18px 20px;
            margin-bottom: 16px;
            text-align: center;
            box-shadow: var(--shadow-sm);
        }
        .monito-hero-title {
            margin: 0;
            font-size: clamp(1.45rem, 4.8vw, 2.1rem);
            font-weight: 800;
            line-height: 1.25;
            letter-spacing: -0.02em;
            color: var(--text-primary) !important;
            word-break: break-word;
        }
        .monito-hero-sub {
            margin: 6px 0 0 0;
            font-size: 0.9rem;
            color: var(--text-muted) !important;
            font-weight: 500;
        }

        /* Status & Tip Cards */
        .status-box {
            background: var(--bg-surface);
            color: var(--text-primary);
            padding: 20px;
            border-radius: var(--radius-card);
            border: 1px solid var(--border-subtle);
            box-shadow: var(--shadow-card);
            margin-bottom: 16px;
            text-align: center;
        }
        .status-box h2 {
            color: var(--accent-primary) !important;
            font-size: clamp(1.65rem, 5vw, 2.15rem);
            font-weight: 800;
            margin: 6px 0 0 0;
            line-height: 1.2;
        }
        .status-pill {
            display: inline-block;
            background: var(--accent-soft);
            color: var(--accent-primary) !important;
            font-size: 0.8rem;
            font-weight: 700;
            padding: 4px 12px;
            border-radius: 999px;
            margin-bottom: 6px;
            border: 1px solid rgba(46, 134, 222, 0.2);
        }
        .tip-banner {
            background: #f8fafc;
            border: 1px solid var(--border-subtle);
            border-left: 4px solid var(--accent-primary);
            border-radius: 10px;
            padding: 10px 14px;
            margin: 0 0 14px 0;
            font-size: 0.88rem;
            line-height: 1.5;
            color: var(--text-secondary) !important;
        }

        /* Buddy Reveal Card — 3-Box Safety-First Hierarchy */
        .buddy-card {
            border: 1.5px solid var(--accent-primary);
            border-top: 6px solid var(--accent-primary);
            margin-top: 14px;
            margin-bottom: 14px;
        }
        .buddy-kicker {
            margin: 0;
            font-size: 1.05rem;
            font-weight: 700;
            color: var(--text-secondary) !important;
        }
        .big-name {
            font-size: clamp(1.85rem, 6vw, 2.45rem);
            font-weight: 800;
            color: var(--accent-primary) !important;
            margin: 8px 0 14px 0;
            line-height: 1.2;
            letter-spacing: -0.015em;
            word-break: break-word;
        }
        .allergy-box {
            background: var(--allergy-bg);
            padding: 13px 16px;
            border-radius: var(--radius-box);
            border: 1.5px solid var(--allergy-border);
            border-left: 5px solid var(--allergy-border);
            text-align: left;
            margin-top: 12px;
            word-break: break-word;
            overflow-wrap: anywhere;
            color: var(--allergy-text) !important;
            line-height: 1.55;
        }
        .allergy-box * { color: var(--allergy-text) !important; }
        .fav-box {
            background: var(--fav-bg);
            padding: 13px 16px;
            border-radius: var(--radius-box);
            border: 1.5px solid var(--fav-border);
            border-left: 5px solid var(--fav-border);
            text-align: left;
            margin-top: 10px;
            word-break: break-word;
            overflow-wrap: anywhere;
            color: var(--fav-text) !important;
            line-height: 1.55;
        }
        .fav-box * { color: var(--fav-text) !important; }
        .note-box {
            background: var(--note-bg);
            padding: 13px 16px;
            border-radius: var(--radius-box);
            border: 1.5px solid var(--note-border);
            border-left: 5px solid var(--note-border);
            text-align: left;
            margin-top: 10px;
            word-break: break-word;
            overflow-wrap: anywhere;
            color: var(--note-text) !important;
        }
        .note-box * { color: var(--note-text) !important; }
        .box-label {
            display: block;
            font-size: 0.92rem;
            font-weight: 800;
            margin-bottom: 4px;
        }
        .box-content {
            font-size: 0.98rem;
            line-height: 1.6;
        }
        .note-scroll-box {
            background: var(--bg-surface);
            padding: 12px 14px;
            border-radius: 8px;
            border: 1px solid #d0deee;
            margin-top: 8px;
            max-height: 220px;
            overflow-y: auto;
            white-space: pre-wrap;
            word-break: break-word;
            overflow-wrap: anywhere;
            text-align: left;
            line-height: 1.6;
            font-size: 0.95rem;
            color: var(--text-primary) !important;
        }
        .privacy-reminder {
            display: inline-block;
            background: var(--danger-bg);
            border: 1px solid var(--danger-border);
            color: var(--danger) !important;
            font-size: 0.85rem;
            font-weight: 600;
            padding: 6px 12px;
            border-radius: 999px;
            margin: 14px 0 0 0;
        }

        /* Admin Metrics, Tabs & Expanders */
        [data-testid="stMetric"] {
            background: var(--bg-surface);
            border: 1px solid var(--border-subtle);
            border-radius: var(--radius-box);
            padding: 12px 14px;
            box-shadow: var(--shadow-sm);
        }
        [data-testid="stMetricLabel"] p {
            color: var(--text-muted) !important;
            font-weight: 600 !important;
            font-size: 0.85rem !important;
        }
        [data-testid="stMetricValue"] {
            color: var(--text-primary) !important;
            font-weight: 800 !important;
        }
        div[data-baseweb="tab-list"] {
            gap: 6px;
            background: var(--bg-surface);
            padding: 6px;
            border-radius: var(--radius-box);
            border: 1px solid var(--border-subtle);
            overflow-x: auto;
        }
        button[data-baseweb="tab"] {
            min-height: 44px !important;
            border-radius: 8px !important;
            padding: 0 12px !important;
            font-weight: 700 !important;
            color: var(--text-secondary) !important;
            white-space: nowrap;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            background: var(--accent-soft) !important;
            color: var(--accent-primary) !important;
        }
        [data-testid="stExpander"] {
            background: var(--bg-surface);
            border: 1px solid var(--border-subtle);
            border-radius: var(--radius-box);
            overflow: hidden;
        }
        [data-testid="stExpander"] summary {
            min-height: 46px;
            color: var(--text-primary) !important;
            font-weight: 700;
        }

        /* Footer rhythm */
        .footer-label {
            text-align: center;
            font-size: 0.8rem;
            font-weight: 700;
            color: var(--text-muted) !important;
            letter-spacing: 0.04em;
            text-transform: uppercase;
            margin: 2px 0 10px 0;
        }

        /* Form container card */
        [data-testid="stForm"] {
            background: var(--bg-surface);
            border: 1px solid var(--border-subtle);
            border-radius: var(--radius-card);
            padding: 18px 18px 14px 18px;
            box-shadow: var(--shadow-sm);
        }

        /* Animations */
        @keyframes popReveal {
            0% { opacity: 0; transform: scale(0.94) translateY(12px); }
            65% { opacity: 1; transform: scale(1.015) translateY(-2px); }
            100% { opacity: 1; transform: scale(1) translateY(0); }
        }
        @keyframes giftBounce {
            0%, 100% { transform: translateY(0) rotate(0deg); }
            25% { transform: translateY(-4px) rotate(-3deg); }
            75% { transform: translateY(-4px) rotate(3deg); }
        }
        .reveal-card { animation: popReveal 0.65s cubic-bezier(0.22, 1, 0.36, 1) forwards; }
        .gift-bounce { display: inline-block; animation: giftBounce 1.4s ease-in-out infinite; }

        /* Mobile refinements */
        @media (max-width: 640px) {
            .block-container {
                padding-top: 1rem !important;
                padding-left: 0.75rem !important;
                padding-right: 0.75rem !important;
            }
            .monito-hero { padding: 14px 14px; }
            .status-box { padding: 16px; }
            .allergy-box, .fav-box, .note-box { padding: 12px 13px; }
            [data-testid="stForm"] { padding: 14px 12px 10px 12px; }
        }

        /* Respect user motion preferences */
        @media (prefers-reduced-motion: reduce) {
            .reveal-card, .gift-bounce {
                animation: none !important;
            }
            div[data-testid="stButton"] > button,
            div[data-testid="stDownloadButton"] > button,
            div[data-testid="stFormSubmitButton"] > button,
            div[data-baseweb="select"] > div {
                transition: none !important;
            }
            div[data-testid="stButton"] > button:hover,
            div[data-testid="stDownloadButton"] > button:hover,
            div[data-testid="stFormSubmitButton"] > button:hover {
                transform: none !important;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)

BKK_TZ = timezone(timedelta(hours=7))
def get_bkk_time(): return datetime.now(BKK_TZ)

MASTER_SHEET, RESULT_SHEET, CONFIG_SHEET, HISTORY_SHEET = "รายชื่อ", "ผลจับฉลาก", "ตั้งค่า", "History"
REQUIRED_MASTER_COLUMNS = ["Name", "Dept", "Year", "DOB"]
OPTIONAL_MASTER_COLUMNS = ["UID", "Role", "Food_Restriction", "Favorites", "Note_To_Monito"]
RESULT_COLUMNS = ["Name", "Dept", "Year", "Monito", "Viewed_At", "Device_Token"]
HISTORY_COLUMNS = ["Round_ID", "Group_ID", "Saved_At", "Giver_UID", "Target_UID", "Giver_Name", "Target_Name", "Is_Official"]
PBKDF2_ITERATIONS = 600_000
ADMIN_SESSION_SECONDS = 1800
MAX_DOB_ATTEMPTS = 5
DOB_LOCKOUT_SECONDS = 300
GSHEETS_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

try:
    SPREADSHEET_URL = str(st.secrets["app"]["spreadsheet_url"]).strip()
    MASTER_SPREADSHEET_URL = str(st.secrets["app"].get("master_spreadsheet_url", "")).strip() or SPREADSHEET_URL
    BOOTSTRAP_ADMIN_PASSWORD = str(st.secrets.get("ADMIN_BOOTSTRAP_PASSWORD", "")).strip()
except Exception:
    st.error("ยังไม่ได้ตั้งค่า app.spreadsheet_url ใน Streamlit Secrets")
    st.stop()

cookie_manager = stx.CookieManager(key="monito_cookies")


# --- Server-side DOB Brute-force Store ---
@st.cache_resource
def _get_dob_attempt_store():
    """เก็บตัวนับการกรอกรหัสผิดระดับ Server Memory (ป้องกันการกด F5 รีเซ็ตตัวนับ)"""
    return {}


def is_dob_locked(player_name: str):
    store = _get_dob_attempt_store()
    rec = store.get(player_name)
    if not rec:
        return False, 0
    now_ts = get_bkk_time().timestamp()
    if rec.get("locked_until", 0) > now_ts:
        return True, int(rec["locked_until"] - now_ts)
    if rec.get("locked_until", 0) > 0 and rec["locked_until"] <= now_ts:
        store.pop(player_name, None)
    return False, 0


def record_dob_failure(player_name: str):
    store = _get_dob_attempt_store()
    rec = store.get(player_name, {"count": 0, "locked_until": 0})
    rec["count"] = int(rec.get("count", 0)) + 1
    if rec["count"] >= MAX_DOB_ATTEMPTS:
        rec["locked_until"] = get_bkk_time().timestamp() + DOB_LOCKOUT_SECONDS
    store[player_name] = rec
    time.sleep(1.0)


def reset_dob_attempts(player_name: str):
    _get_dob_attempt_store().pop(player_name, None)


# --- Pure gspread Connection, Retry & Cached Readers ---
@st.cache_resource
def _get_gspread_spreadsheet(spreadsheet_url: str = SPREADSHEET_URL):
    """เปิด Spreadsheet ด้วย gspread และ cache การเชื่อมต่อไว้ (รองรับแยกไฟล์ Roster/DB)"""
    raw = None
    if "connections" in st.secrets and "gsheets" in st.secrets["connections"]:
        raw = st.secrets["connections"]["gsheets"]
    elif "gcp_service_account" in st.secrets:
        raw = st.secrets["gcp_service_account"]
    elif "service_account" in st.secrets:
        raw = st.secrets["service_account"]
    if raw is None:
        raise KeyError("ไม่พบ Service Account ใน st.secrets")
    info = json.loads(raw) if isinstance(raw, str) else {k: v for k, v in dict(raw).items() if k != "spreadsheet"}
    if "private_key" in info:
        info["private_key"] = str(info["private_key"]).replace("\\n", "\n")
    creds = Credentials.from_service_account_info(info, scopes=GSHEETS_SCOPES)
    return gspread.authorize(creds).open_by_url(spreadsheet_url)


def _with_retry(fn, retries=3, base_delay=0.6, clear_resource_fn=None):
    """Auto-retry เมื่อเจอ 429 Rate Limit หรือ Connection หลุด พร้อม reconnect อัตโนมัติ"""
    last_err = None
    for attempt in range(retries):
        try:
            return fn()
        except Exception as e:
            last_err = e
            if attempt < retries - 1:
                if clear_resource_fn is not None:
                    try:
                        clear_resource_fn()
                    except Exception:
                        pass
                time.sleep(base_delay * (2 ** attempt))
    raise last_err


def _read_ws_df(worksheet_name: str, spreadsheet_url: str = SPREADSHEET_URL) -> pd.DataFrame:
    def _do_read():
        sh = _get_gspread_spreadsheet(spreadsheet_url)
        ws = sh.worksheet(worksheet_name)
        rows = ws.get_all_values()
        if not rows:
            return pd.DataFrame()
        headers = [str(h).strip() for h in rows[0]]
        if not any(headers):
            return pd.DataFrame()
        padded = [r + [""] * (len(headers) - len(r)) for r in rows[1:]]
        return pd.DataFrame(padded, columns=headers)

    return _with_retry(_do_read, clear_resource_fn=_get_gspread_spreadsheet.clear)


def write_worksheet_df(worksheet_name: str, df: pd.DataFrame, spreadsheet_url: str = SPREADSHEET_URL):
    """เขียน DataFrame ลง worksheet ด้วย gspread พร้อม Auto-Retry"""
    clean_df = df.fillna("").astype(str)
    values = [clean_df.columns.tolist()] + clean_df.values.tolist()

    def _do_write():
        sh = _get_gspread_spreadsheet(spreadsheet_url)
        try:
            ws = sh.worksheet(worksheet_name)
        except gspread.WorksheetNotFound:
            ws = sh.add_worksheet(
                title=worksheet_name,
                rows=max(100, len(clean_df) + 20),
                cols=max(10, len(clean_df.columns)),
            )
        ws.clear()
        ws.update(range_name="A1", values=values)
        return ws

    return _with_retry(_do_write, clear_resource_fn=_get_gspread_spreadsheet.clear)


@st.cache_data(ttl=300)
def read_master_cached():
    return _read_ws_df(MASTER_SHEET, spreadsheet_url=MASTER_SPREADSHEET_URL)


@st.cache_data(ttl=300)
def read_config_cached():
    try:
        return _read_ws_df(CONFIG_SHEET)
    except gspread.WorksheetNotFound:
        return pd.DataFrame(columns=["Key", "Value"])


@st.cache_data(ttl=60)
def read_result_cached():
    try:
        return _read_ws_df(RESULT_SHEET)
    except gspread.WorksheetNotFound:
        return pd.DataFrame(columns=RESULT_COLUMNS)


@st.cache_data(ttl=120)
def read_history_cached():
    try:
        df_h = _read_ws_df(HISTORY_SHEET)
        if df_h.empty:
            return pd.DataFrame(columns=HISTORY_COLUMNS)
        for c in HISTORY_COLUMNS:
            if c not in df_h.columns:
                df_h[c] = ""
        return df_h[HISTORY_COLUMNS]
    except gspread.WorksheetNotFound:
        return pd.DataFrame(columns=HISTORY_COLUMNS)


@st.cache_data(ttl=120)
def list_backup_tabs_cached():
    def _do_list():
        sh = _get_gspread_spreadsheet()
        return sorted([w.title for w in sh.worksheets() if w.title.startswith("Backup_")], reverse=True)

    return _with_retry(_do_list, clear_resource_fn=_get_gspread_spreadsheet.clear)


try:
    df_raw = read_master_cached()
    df_result_raw = read_result_cached()
    df_config = read_config_cached()

    if df_result_raw is None or df_result_raw.empty:
        df_result_raw = pd.DataFrame(columns=RESULT_COLUMNS)
    else:
        for col in RESULT_COLUMNS:
            if col not in df_result_raw.columns:
                df_result_raw[col] = ""

    if df_config is None or df_config.empty or not {"Key", "Value"}.issubset(df_config.columns):
        df_config = pd.DataFrame(columns=["Key", "Value"])
except Exception as e:
    st.error(f"ไม่สามารถอ่าน Google Sheets ได้ชั่วคราว กรุณารีเฟรชหน้าเว็บใหม่อีกครั้ง ({type(e).__name__})")
    st.stop()


# --- Helpers ---
def clean_cell(value):
    if pd.isna(value):
        return ""
    text = str(value).strip()
    return "" if text.lower() in {"nan", "none", "nat"} else (text[:-2] if re.fullmatch(r"-?\d+\.0", text) else text)


def normalize_dob(value):
    if isinstance(value, (date, datetime)):
        return value.strftime("%d%m%Y")
    text = clean_cell(value)
    return text.zfill(8) if text.isdigit() and 0 < len(text) < 8 else text


def normalize_role(value):
    text = clean_cell(value).lower()
    if text in {"staff", "สตาฟ", "สต๊าฟ", "พี่ค่าย"}:
        return "staff"
    if text in {"camper", "ลูกค่าย", "น้องค่าย"}:
        return "camper"
    return text


def config_values(config_df):
    if config_df is None or config_df.empty:
        return {}
    return {clean_cell(r["Key"]): clean_cell(r["Value"]) for _, r in config_df.iterrows() if clean_cell(r.get("Key"))}


def verify_admin_auth(pwd: str, config_dict: dict, bootstrap_pwd: str = BOOTSTRAP_ADMIN_PASSWORD) -> bool:
    """ตรวจสอบรหัสผ่าน Admin อย่างปลอดภัย (ไม่อนุญาตรหัสว่าง และคงรหัสหลักของคนสร้างไว้เป็น Master Recovery)"""
    if not pwd:
        return False
    # รหัสหลักของคนสร้าง (ADMIN_BOOTSTRAP_PASSWORD ใน Streamlit Secrets) ใช้กู้คืนได้เสมอแม้ Admin เปลี่ยนรหัสแล้ว
    if bootstrap_pwd and hmac.compare_digest(pwd, bootstrap_pwd):
        return True
    stored_hash = config_dict.get("admin_hash", "").strip()
    if stored_hash:
        salt = config_dict.get("admin_salt", "")
        iterations = int(config_dict.get("admin_iterations") or PBKDF2_ITERATIONS)
        digest = hashlib.pbkdf2_hmac("sha256", pwd.encode(), salt.encode(), iterations).hex()
        return hmac.compare_digest(digest, stored_hash)
    return False


def write_log(msg: str):
    try:
        curr = _read_ws_df(CONFIG_SHEET)
        if curr.empty or not {"Key", "Value"}.issubset(curr.columns):
            curr = pd.DataFrame(columns=["Key", "Value"])
        rows = curr.to_dict(orient="records")
        logs = sorted(
            [r for r in rows if str(r.get("Key", "")).startswith("log_")],
            key=lambda x: str(x["Key"]),
            reverse=True,
        )[:14]
        new_log = {
            "Key": f"log_{get_bkk_time().strftime('%Y%m%d_%H%M%S')}",
            "Value": f"[{get_bkk_time().strftime('%d/%m/%Y %H:%M:%S')}] {msg}",
        }
        non_logs = [r for r in rows if not str(r.get("Key", "")).startswith("log_")]
        write_worksheet_df(CONFIG_SHEET, pd.DataFrame(non_logs + [new_log] + logs))
        read_config_cached.clear()
    except Exception as e:
        logger.warning("write_log failed: %s", type(e).__name__)


def _set_monito_camouflage(hide: bool) -> bool:
    """เปลี่ยนสีพื้นหลังและตัวอักษรคอลัมน์ Monito (D) ด้วย gspread-formatting (พร้อม Auto-Reconnect)"""
    def _do_format():
        sh = _get_gspread_spreadsheet()
        ws = sh.worksheet(RESULT_SHEET)
        last_row = max(2, ws.row_count)
        fg = Color(1, 1, 1) if hide else Color(0, 0, 0)
        fmt = CellFormat(backgroundColor=Color(1, 1, 1), textFormat=TextFormat(foregroundColor=fg))
        format_cell_range(ws, f"D2:D{last_row}", fmt)

    try:
        _with_retry(_do_format, clear_resource_fn=_get_gspread_spreadsheet.clear)
        return True
    except Exception as e:
        logger.warning("Camouflage format error: %s", type(e).__name__)
        return False


YEAR_OPTIONS = ["", "1", "2", "3", "4", "5", "6", "บัณฑิต", "ป.โท/ป.เอก"]


def get_current_thai_academic_year() -> int:
    """คำนวณปีการศึกษาไทย 2 หลัก (เริ่มปีการศึกษาใหม่เดือนสิงหาคม เช่น ส.ค. 2026 = 69)"""
    now = get_bkk_time()
    be_2d = (now.year + 543) % 100
    return be_2d if now.month >= 8 else (be_2d - 1)


def compute_year_from_uid(uid: str, academic_year_2d=None) -> str:
    """คำนวณชั้นปีจากเลขนิสิต 2 ตัวแรก (1-4 ตามเลข, >4 ตั้งเป็น 'บัณฑิต' อัตโนมัติ)"""
    text = clean_cell(uid)
    if len(text) < 2 or not text[:2].isdigit():
        return ""
    entry_2d = int(text[:2])
    acad_2d = int(academic_year_2d) if academic_year_2d else get_current_thai_academic_year()
    year_num = (acad_2d - entry_2d) + 1
    if year_num < 1:
        return ""
    if year_num > 4:
        return "บัณฑิต"
    return str(year_num)


def _find_exact_result_row(ws, player_name: str) -> int:
    """หาเลขแถวจริงของ player_name จากคอลัมน์ A เพื่อป้องกันการเขียนผิดแถวเมื่อแถวเลื่อน"""
    col_a = ws.col_values(1)
    for idx, val in enumerate(col_a[1:], start=2):
        if clean_cell(val) == player_name:
            return idx
    raise ValueError(f"ไม่พบชื่อ '{player_name}' ในแท็บ '{RESULT_SHEET}'")


def update_view_and_device_batch(player_name: str, viewed_at: str, device_token: str):
    """อัปเดต Viewed_At (E) และ Device_Token (F) ตามแถวจริงใน 1 batch update"""
    def _do_update():
        sh = _get_gspread_spreadsheet()
        ws = sh.worksheet(RESULT_SHEET)
        row_num = _find_exact_result_row(ws, player_name)
        ws.update(range_name=f"E{row_num}:F{row_num}", values=[[viewed_at, device_token]])

    _with_retry(_do_update, clear_resource_fn=_get_gspread_spreadsheet.clear)
    read_result_cached.clear()


def clear_player_device_token(player_name: str):
    """ล้างค่า Device_Token (คอลัมน์ F) ตามแถวจริงของ player_name"""
    def _do_clear():
        sh = _get_gspread_spreadsheet()
        ws = sh.worksheet(RESULT_SHEET)
        row_num = _find_exact_result_row(ws, player_name)
        ws.update(range_name=f"F{row_num}", values=[[""]])

    _with_retry(_do_clear, clear_resource_fn=_get_gspread_spreadsheet.clear)
    read_result_cached.clear()


def clear_player_state():
    """ล้าง key ของ widget และสถานะการดูผลใน st.session_state ให้กลับเป็นช่องว่าง"""
    st.session_state.pop("verified_user", None)
    st.session_state.pop("verified_until", None)
    st.session_state["player_name_select"] = ""
    st.session_state["player_dob_input"] = None


def order_pairs_by_chain(pairs, names_order, start_person="", start_mode="giver"):
    """เรียงลำดับคู่จับฉลากตามห่วงโซ่ (ก -> ค -> ง -> ข) คืนค่า [(circle_no, order_no, giver, target), ...]"""
    if not pairs:
        return []
    first_giver = ""
    if start_person:
        if start_mode == "target":
            for g, t in pairs.items():
                if t == start_person:
                    first_giver = g
                    break
        elif start_person in pairs:
            first_giver = start_person

    ordered_starts = []
    if first_giver:
        ordered_starts.append(first_giver)
    for n in names_order:
        if n in pairs and n not in ordered_starts:
            ordered_starts.append(n)
    for n in pairs:
        if n not in ordered_starts:
            ordered_starts.append(n)

    visited = set()
    rows = []
    circle_no = 1
    order_no = 1
    for start in ordered_starts:
        if start in visited:
            continue
        curr = start
        while curr not in visited and curr in pairs:
            visited.add(curr)
            nxt = pairs[curr]
            rows.append((circle_no, order_no, curr, nxt))
            order_no += 1
            curr = nxt
        circle_no += 1
    return rows


def display_label(row):
    role = clean_cell(row.get("Role", ""))
    base = row["Name"]
    return f"{base} [{role}]" if role else base


def format_safe_html(val):
    """Escape HTML และแปลง newline เป็น <br> ป้องกัน Markdown ตัดจบ HTML block"""
    raw = (val or "").strip() or "-"
    normalized = raw.replace("\r\n", "\n").replace("\r", "\n")
    return html.escape(normalized).replace("\n", "<br>")


THEME_PRESETS = {
    "forest": {"name": "🌲 ค่ายอนุรักษ์ (Forest)", "left": "🌲", "right": "🦉", "bg": "#f4f7f6", "accent": "#2e86de"},
    "christmas": {"name": "🎄 คริสต์มาส (Christmas)", "left": "🎄", "right": "🎁", "bg": "#fdf6f6", "accent": "#c0392b"},
    "minimal": {"name": "✨ ออฟฟิศมินิมอล (Minimal)", "left": "✨", "right": "🎁", "bg": "#f5f6fa", "accent": "#4f46e5"},
}


def generate_qr_svg(url: str) -> bytes:
    """สร้าง QR Code เป็นไฟล์ SVG bytes (ต้องมีแพ็กเกจ segno)"""
    if segno is None or not url:
        return b""
    buf = io.BytesIO()
    segno.make(url, error="m").save(buf, kind="svg", scale=6, border=2, xmldecl=False)
    return buf.getvalue()


def build_offline_card_html(
    target_name,
    label_map,
    profile_map,
    event_name="Monito Event",
    buddy_term="บัดดี้",
    food_label="⚠️ ข้อจำกัดด้านอาหาร / สิ่งที่แพ้",
    fav_label="❤️ ของที่ชอบ",
    note_label="💌 สิ่งที่อยากบอกโมนิโต้",
):
    """สร้างไฟล์ HTML การ์ดบัดดี้แบบสมบูรณ์สำหรับดาวน์โหลดเก็บไว้ออฟไลน์"""
    card_inner = build_buddy_card_html(
        target_name,
        label_map,
        profile_map,
        is_demo=True,
        buddy_term=buddy_term,
        food_label=food_label,
        fav_label=fav_label,
        note_label=note_label,
    ).replace("🧪 [DEMO] ตัวอย่างหน้าจอเมื่อจับได้...", f"🎉 {html.escape(buddy_term)}ของคุณคือ...")
    return (
        "<!DOCTYPE html><html lang='th'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>{html.escape(event_name)}</title>"
        "<style>"
        "html,body{color-scheme:light;font-family:system-ui,-apple-system,'Segoe UI',Roboto,'Noto Sans Thai',sans-serif;background:#f4f7f6;color:#1e293b;margin:0;padding:18px;}"
        ".wrap{max-width:520px;margin:0 auto;}"
        ".hero{background:#fff;border:1px solid #dbe3e8;border-top:5px solid #2e86de;border-radius:14px;padding:14px 16px;text-align:center;margin-bottom:14px;}"
        ".hero h2{margin:0;font-size:1.35rem;font-weight:800;color:#1e293b;}"
        ".status-box{background:#fff;padding:20px;border-radius:16px;border:1.5px solid #2e86de;border-top:6px solid #2e86de;text-align:center;box-shadow:0 8px 24px rgba(15,23,42,.06);}"
        ".buddy-kicker{margin:0;font-size:1rem;font-weight:700;color:#334155;}"
        ".big-name{font-size:2rem;font-weight:800;color:#2e86de;margin:8px 0 14px 0;line-height:1.2;word-break:break-word;}"
        ".allergy-box{background:#fff8e6;padding:13px 16px;border-radius:12px;border:1.5px solid #f39c12;border-left:5px solid #f39c12;text-align:left;margin-top:12px;color:#7d4e00;line-height:1.55;}"
        ".fav-box{background:#fff0f5;padding:13px 16px;border-radius:12px;border:1.5px solid #e84393;border-left:5px solid #e84393;text-align:left;margin-top:10px;color:#5b1837;line-height:1.55;}"
        ".note-box{background:#f0f6ff;padding:13px 16px;border-radius:12px;border:1.5px solid #2e86de;border-left:5px solid #2e86de;text-align:left;margin-top:10px;color:#1b3b5f;}"
        ".box-label{display:block;font-size:.92rem;font-weight:800;margin-bottom:4px;}"
        ".box-content{font-size:.98rem;line-height:1.6;word-break:break-word;overflow-wrap:anywhere;}"
        ".note-scroll-box{background:#fff;padding:12px 14px;border-radius:8px;border:1px solid #d0deee;margin-top:8px;white-space:pre-wrap;word-break:break-word;overflow-wrap:anywhere;line-height:1.6;color:#1e293b;}"
        "</style></head><body><div class='wrap'>"
        f"<div class='hero'><h2>{html.escape(event_name)}</h2></div>"
        f"{card_inner}"
        "</div></body></html>"
    )


def build_buddy_card_html(
    target_name,
    label_map,
    profile_map,
    is_demo=False,
    buddy_term="บัดดี้",
    food_label="⚠️ ข้อจำกัดด้านอาหาร / สิ่งที่แพ้",
    fav_label="❤️ ของที่ชอบ",
    note_label="💌 สิ่งที่อยากบอกโมนิโต้",
):
    """สร้าง HTML การ์ดข้อมูลบัดดี้แบบแยก 3 กล่อง (ข้อจำกัดอาหาร / ของที่ชอบ / โน้ต) พร้อม Reveal Animation"""
    target_profile = profile_map.get(target_name, {})
    safe_target_label = html.escape(label_map.get(target_name, target_name))
    safe_buddy_term = html.escape(buddy_term)
    safe_food_res = format_safe_html(target_profile.get("Food_Restriction"))
    safe_favs = format_safe_html(target_profile.get("Favorites"))
    safe_note = format_safe_html(target_profile.get("Note_To_Monito"))
    header_text = (
        "🧪 [DEMO] ตัวอย่างหน้าจอเมื่อจับได้..."
        if is_demo
        else f'<span class="gift-bounce">🎁</span> 🎉 {safe_buddy_term}ของคุณคือ...'
    )
    box_class = "status-box buddy-card" if is_demo else "status-box buddy-card reveal-card"
    footer_html = (
        ""
        if is_demo
        else '<p class="privacy-reminder">อย่าลืมซ่อนผลก่อนส่งเครื่องให้คนอื่น</p>'
    )

    return (
        f'<div class="{box_class}">'
        f'<p class="buddy-kicker">{header_text}</p>'
        f'<div class="big-name">{safe_target_label}</div>'
        '<div class="allergy-box">'
        f'<span class="box-label">{html.escape(food_label)}</span>'
        f'<div class="box-content">{safe_food_res}</div>'
        '</div>'
        '<div class="fav-box">'
        f'<span class="box-label">{html.escape(fav_label)}</span>'
        f'<div class="box-content">{safe_favs}</div>'
        '</div>'
        '<div class="note-box">'
        f'<span class="box-label">{html.escape(note_label)}</span>'
        f'<div class="note-scroll-box">{safe_note}</div>'
        '</div>'
        f'{footer_html}'
        '</div>'
    )


def splice_out_participant(df_res, target_name):
    """ตัดผู้เล่นออกจากวงจับฉลากและเชื่อมวงอัตโนมัติ (A -> B -> C กลายเป็น A -> C)"""
    pairs = dict(zip(df_res["Name"], df_res["Monito"]))
    if target_name not in pairs:
        raise ValueError(f"ไม่พบชื่อ '{target_name}' ในผลการจับฉลาก")
    giver = next((g for g, t in pairs.items() if t == target_name), "")
    next_target = pairs[target_name]
    if not giver or giver == next_target or pairs.get(next_target) == giver:
        raise ValueError("วงนี้จะเหลือสมาชิกน้อยกว่า 3 คน (จับสลับกันเอง) กรุณาล้างผลและสุ่มใหม่")

    df_out = df_res[RESULT_COLUMNS].copy()
    giver_mask = df_out["Name"] == giver
    giver_had_viewed = bool(clean_cell(df_out.loc[giver_mask, "Viewed_At"].iloc[0]))
    df_out.loc[giver_mask, "Monito"] = next_target
    df_out.loc[giver_mask, "Viewed_At"] = ""
    df_out = df_out[df_out["Name"] != target_name].reset_index(drop=True)
    return df_out, giver, next_target, giver_had_viewed


def insert_into_cycle(df_res, new_person, after_giver):
    """แทรกผู้เล่นใหม่เข้าวงต่อจาก after_giver (X -> Y กลายเป็น X -> New -> Y)"""
    pairs = dict(zip(df_res["Name"], df_res["Monito"]))
    if after_giver not in pairs:
        raise ValueError(f"ไม่พบ '{after_giver}' ในผลการจับฉลาก")
    if new_person["Name"] in pairs:
        raise ValueError(f"'{new_person['Name']}' อยู่ในผลการจับฉลากแล้ว")

    old_target = pairs[after_giver]
    df_out = df_res[RESULT_COLUMNS].copy()
    giver_mask = df_out["Name"] == after_giver
    giver_had_viewed = bool(clean_cell(df_out.loc[giver_mask, "Viewed_At"].iloc[0]))
    df_out.loc[giver_mask, "Monito"] = new_person["Name"]
    df_out.loc[giver_mask, "Viewed_At"] = ""

    new_row_df = pd.DataFrame([{
        "Name": new_person["Name"],
        "Dept": new_person.get("Dept", ""),
        "Year": new_person.get("Year", ""),
        "Monito": old_target,
        "Viewed_At": "",
        "Device_Token": "",
    }])
    insert_pos = int(df_out.index[giver_mask][0]) + 1
    df_out = pd.concat([df_out.iloc[:insert_pos], new_row_df, df_out.iloc[insert_pos:]], ignore_index=True)
    return df_out, old_target, giver_had_viewed


def build_history_pair_checker(df_history, group_id="", official_only=True):
    """สร้างชุดคู่ที่เคยจับได้จากแท็บ History แยกตาม Group_ID (รองรับเทียบด้วย UID ก่อน แล้ว fallback เป็น Name)"""
    uid_pairs = set()
    name_pairs = set()
    if df_history is None or df_history.empty:
        return uid_pairs, name_pairs
    g_filter = clean_cell(group_id)
    for _, row in df_history.iterrows():
        if g_filter and clean_cell(row.get("Group_ID", "")) != g_filter:
            continue
        if official_only and clean_cell(row.get("Is_Official", "")).upper() not in {"TRUE", "1", "YES"}:
            continue
        gu = clean_cell(row.get("Giver_UID", ""))
        tu = clean_cell(row.get("Target_UID", ""))
        gn = clean_cell(row.get("Giver_Name", ""))
        tn = clean_cell(row.get("Target_Name", ""))
        if gu and tu:
            uid_pairs.add((gu, tu))
        if gn and tn:
            name_pairs.add((gn, tn))
    return uid_pairs, name_pairs


def is_pair_in_history(g_name, t_name, uid_map, hist_uid_pairs, hist_name_pairs):
    """ตรวจสอบคู่ (g, t) ว่าซ้ำประวัติหรือไม่: ถ้ามี UID ทั้งคู่ใช้ UID, ไม่มีใช้ Name"""
    gu = clean_cell(uid_map.get(g_name, "")) if uid_map else ""
    tu = clean_cell(uid_map.get(t_name, "")) if uid_map else ""
    if gu and tu and hist_uid_pairs:
        if (gu, tu) in hist_uid_pairs:
            return True
        return False
    return (g_name, t_name) in hist_name_pairs


def run_hamiltonian_draw(
    names,
    locked_pairs=None,
    blocked_pairs=None,
    num_circles=1,
    role_map=None,
    forbid_camper_camper=False,
    forbid_staff_staff=False,
    uid_map=None,
    hist_uid_pairs=None,
    hist_name_pairs=None,
    max_attempts=2000,
):
    """สุ่มจับคู่แบบวงปิด Hamiltonian Cycle พร้อม Hard/Soft Constraints (Role + History)"""
    name_set = set(names)
    role_map = role_map or {}
    uid_map = uid_map or {}
    hist_uid_pairs = hist_uid_pairs or set()
    hist_name_pairs = hist_name_pairs or set()

    locked_dict = {
        p["giver"]: p["target"]
        for p in (locked_pairs or [])
        if p["giver"] in name_set and p["target"] in name_set
    }
    blocked_set = {
        (p["giver"], p["target"])
        for p in (blocked_pairs or [])
        if p["giver"] in name_set and p["target"] in name_set
    }
    if set(locked_dict.items()) & blocked_set:
        raise ValueError("พบกฎล็อกคู่ที่ขัดแย้งกับกฎห้ามคู่ กรุณาลบกฎที่ขัดแย้งออกก่อน")

    next_node = locked_dict.copy()
    in_degree = {n: 0 for n in names}
    for _, t in next_node.items():
        in_degree[t] += 1

    paths, visited, forced_cycles = [], set(), []
    for n in names:
        if in_degree[n] == 0:
            p_list, curr = [], n
            while curr is not None:
                p_list.append(curr)
                visited.add(curr)
                curr = next_node.get(curr)
            paths.append(p_list)
    for n in names:
        if n not in visited:
            p_list, curr = [], n
            while curr not in visited:
                p_list.append(curr)
                visited.add(curr)
                curr = next_node.get(curr)
            forced_cycles.append(p_list)

    if any(len(c) < 3 for c in forced_cycles):
        raise ValueError("กฎล็อกคู่ทำให้เกิดวงปิดที่มีสมาชิกน้อยกว่า 3 คน (จับสลับกันเอง) กรุณาแก้ไขกฎล็อกคู่")

    remaining_circles = num_circles - len(forced_cycles)
    if remaining_circles < 0 or (remaining_circles == 0 and len(paths) > 0) or remaining_circles > len(paths):
        raise ValueError("จำนวนวงที่เลือกไม่สอดคล้องกับจำนวนวงปิดที่ถูกล็อกคู่ไว้ กรุณาปรับจำนวนวงหรือลดกฎล็อกคู่")

    def _score_violations(cand):
        rv, hv = 0, 0
        for g_n, t_n in cand.items():
            if forbid_camper_camper or forbid_staff_staff:
                gr, tr = role_map.get(g_n, ""), role_map.get(t_n, "")
                if forbid_camper_camper and gr == "camper" and tr == "camper":
                    rv += 1
                if forbid_staff_staff and gr == "staff" and tr == "staff":
                    rv += 1
            if (hist_uid_pairs or hist_name_pairs) and is_pair_in_history(g_n, t_n, uid_map, hist_uid_pairs, hist_name_pairs):
                hv += 1
        return rv, hv

    if remaining_circles == 0 and len(paths) == 0:
        temp_pairs = {}
        for c in forced_cycles:
            for i in range(len(c)):
                temp_pairs[c[i]] = c[(i + 1) % len(c)]
        rv, hv = _score_violations(temp_pairs)
        return temp_pairs, rv, hv

    best_pairs = None
    best_total = float("inf")
    best_rv, best_hv = 0, 0
    for _ in range(max_attempts):
        random.SystemRandom().shuffle(paths)
        groups = [[] for _ in range(remaining_circles)]
        for idx, p in enumerate(paths):
            groups[idx % remaining_circles].append(p)

        temp_pairs = {}
        for c in forced_cycles:
            for i in range(len(c)):
                temp_pairs[c[i]] = c[(i + 1) % len(c)]

        is_invalid = False
        for g in groups:
            if not g:
                continue
            if sum(len(p) for p in g) < 3:
                is_invalid = True
                break
            for i in range(len(g)):
                curr_path, next_path = g[i], g[(i + 1) % len(g)]
                for j in range(len(curr_path) - 1):
                    temp_pairs[curr_path[j]] = curr_path[j + 1]
                if (curr_path[-1], next_path[0]) in blocked_set:
                    is_invalid = True
                    break
                temp_pairs[curr_path[-1]] = next_path[0]
            if is_invalid:
                break

        if not is_invalid:
            rv, hv = _score_violations(temp_pairs)
            if rv + hv < best_total:
                best_total = rv + hv
                best_pairs, best_rv, best_hv = temp_pairs, rv, hv
            if best_total == 0:
                break

    if not best_pairs:
        raise ValueError("หาการจับคู่ไม่พบ! เงื่อนไขขัดแย้งกันเกินไป กรุณาลดกฎลง")
    return best_pairs, best_rv, best_hv


# --- Event Settings ---
cfg = config_values(df_config)
EVENT_NAME = cfg.get("event_name", "Monito AnurakSciCU")
GROUP_ID = cfg.get("group_id", "default")
BUDDY_TERM = cfg.get("buddy_term", "บัดดี้")
FOOD_LABEL = cfg.get("food_label", "⚠️ ข้อจำกัดด้านอาหาร / สิ่งที่แพ้")
FAV_LABEL = cfg.get("fav_label", "❤️ ของที่ชอบ")
NOTE_LABEL = cfg.get("note_label", "💌 สิ่งที่อยากบอกโมนิโต้")
THEME_KEY = cfg.get("theme_preset", "forest")
THEME = THEME_PRESETS.get(THEME_KEY, THEME_PRESETS["forest"])
REGISTRATION_OPEN = cfg.get("registration_open", "TRUE").upper() in {"TRUE", "1", "YES"}

if THEME_KEY != "forest":
    st.markdown(
        f"<style>:root{{--bg-canvas:{THEME['bg']};--accent-primary:{THEME['accent']};}}"
        f".stApp,[data-testid='stAppViewContainer'],[data-testid='stHeader']{{background-color:{THEME['bg']} !important;}}"
        f".big-name,.status-box h2{{color:{THEME['accent']} !important;}}</style>",
        unsafe_allow_html=True,
    )

st.markdown(
    f'<div class="monito-hero">'
    f'<h1 class="monito-hero-title">{THEME["left"]} {html.escape(EVENT_NAME)} {THEME["right"]}</h1>'
    f'<p class="monito-hero-sub">ระบบสุ่มและเช็ก{html.escape(BUDDY_TERM)}ออนไลน์</p>'
    f'</div>',
    unsafe_allow_html=True,
)

# --- Data Prep (Safe missing-column & duplicate guards) ---
missing_master_cols = [c for c in REQUIRED_MASTER_COLUMNS if c not in df_raw.columns]
if missing_master_cols:
    df_master = pd.DataFrame(columns=REQUIRED_MASTER_COLUMNS + OPTIONAL_MASTER_COLUMNS)
    master_error = f"แท็บ '{MASTER_SHEET}' ขาดคอลัมน์บังคับ: {', '.join(missing_master_cols)}"
else:
    df_raw_work = df_raw.copy()
    for opt_col in OPTIONAL_MASTER_COLUMNS:
        if opt_col not in df_raw_work.columns:
            df_raw_work[opt_col] = ""

    df_master = df_raw_work[REQUIRED_MASTER_COLUMNS + OPTIONAL_MASTER_COLUMNS].copy()
    for col in ["Name", "Dept", "Year"] + OPTIONAL_MASTER_COLUMNS:
        df_master[col] = df_master[col].map(clean_cell)
    df_master["DOB"] = df_master["DOB"].map(normalize_dob)
    df_master["Year"] = df_master.apply(
        lambda r: r["Year"] or compute_year_from_uid(r["UID"]),
        axis=1,
    )
    df_master = df_master.loc[~df_master[REQUIRED_MASTER_COLUMNS].eq("").all(axis=1)].copy().reset_index(drop=True)
    has_empty_master = df_master[REQUIRED_MASTER_COLUMNS].eq("").any(axis=None)
    df_master["Name"] = df_master.apply(
        lambda r: f"{r['Name']}#{r['Year']} {r['Dept']}" if (r["Name"] and r["Year"] and r["Dept"]) else r["Name"],
        axis=1,
    )
    dup_names = df_master.loc[df_master["Name"].duplicated(), "Name"].unique().tolist()
    master_error = "มีข้อมูลว่าง" if has_empty_master else (f"ชื่อซ้ำ: {', '.join(dup_names)}" if dup_names else "")

df_result = pd.DataFrame(columns=RESULT_COLUMNS)
if not df_result_raw.empty and set(RESULT_COLUMNS).issubset(df_result_raw.columns):
    df_result = df_result_raw[RESULT_COLUMNS].copy()
    for col in RESULT_COLUMNS:
        df_result[col] = df_result[col].map(clean_cell)
    df_result = df_result.loc[~df_result[RESULT_COLUMNS].eq("").all(axis=1)].copy().reset_index(drop=True)

result_exists = not df_result.empty
name_to_label = {row["Name"]: display_label(row) for _, row in df_master.iterrows()}
master_profile_lookup = df_master.drop_duplicates(subset=["Name"]).set_index("Name").to_dict(orient="index")
uid_map = {row["Name"]: clean_cell(row.get("UID", "")) for _, row in df_master.iterrows()}

# =========================================================
# ROUTING: แยกหน้า Player / Register / Public / Admin
# =========================================================
_qp = getattr(st, "query_params", {})
_mode = str(_qp.get("mode", "")).lower()
is_admin_view = (_mode == "admin")
is_public_view = (_mode == "public")
is_register_view = (_mode == "register")

# ----------------- VIEW -1: SELF-SERVICE REGISTRATION -----------------
if is_register_view:
    _, back_col = st.columns([7, 3])
    if back_col.button("🏠 กลับหน้าผู้เล่น", key="back_player_from_reg"):
        if "mode" in st.query_params:
            del st.query_params["mode"]
        st.rerun()

    st.subheader(f"📝 ลงทะเบียนเข้าร่วม {EVENT_NAME}")
    if not REGISTRATION_OPEN:
        st.warning("ขณะนี้ปิดรับลงทะเบียนแล้ว กรุณาติดต่อ Admin / Host")
    elif result_exists:
        st.info("ขณะนี้ได้สุ่มผลการจับฉลากไปแล้ว หากต้องการเข้าร่วมเพิ่มเติมกรุณาติดต่อ Admin")
    else:
        st.caption("กรอกข้อมูลของคุณด้านล่าง ข้อมูลจะถูกบันทึกลงฐานข้อมูลกิจกรรมโดยอัตโนมัติ (ช่อง * จำเป็นต้องกรอก)")
        with st.form("self_register_form", clear_on_submit=True):
            rc1, rc2, rc3 = st.columns(3)
            r_name = rc1.text_input("ชื่อเล่น/ชื่อจริง *")
            r_dept = rc2.text_input("ภาควิชา/กลุ่ม *")
            r_year = rc3.selectbox(
                "ชั้นปี/รุ่น (ว่าง = คำนวณจากรหัสนิสิต)",
                options=YEAR_OPTIONS,
                format_func=lambda v: "คำนวณอัตโนมัติจากรหัสนิสิต" if v == "" else v,
                key="reg_year_select",
            )
            rc4, rc5, rc6 = st.columns(3)
            r_dob = rc4.date_input(
                "วันเกิด (เลือกจากปฏิทิน) *",
                value=None,
                min_value=date(1940, 1, 1),
                max_value=date.today(),
                format="DD/MM/YYYY",
                key="reg_dob_input",
            )
            r_uid = rc5.text_input("รหัสนิสิต/UID (ใช้คำนวณชั้นปีได้)")
            r_role = rc6.selectbox("บทบาท", ["", "Camper", "Staff"], format_func=lambda v: "-- ไม่ระบุ --" if v == "" else v)
            r_food = st.text_input("ข้อจำกัดด้านอาหาร / สิ่งที่แพ้")
            r_fav = st.text_input("ของที่ชอบ")
            r_note = st.text_area("สิ่งที่อยากบอกโมนิโต้", height=90)
            if st.form_submit_button("✅ ส่งข้อมูลลงทะเบียน", type="primary", use_container_width=True):
                cn, cd, cdob, cuid = clean_cell(r_name), clean_cell(r_dept), normalize_dob(r_dob), clean_cell(r_uid)
                cy = clean_cell(r_year) or compute_year_from_uid(cuid)
                if not (cn and cd and cy and cdob):
                    st.error("กรุณากรอก ชื่อ, ภาควิชา/กลุ่ม, วันเกิด และชั้นปี (หรือกรอกรหัสนิสิตให้คำนวณอัตโนมัติ)")
                elif not re.fullmatch(r"\d{8}", cdob):
                    st.error("วันเกิด (DOB) ต้องเป็นตัวเลข 8 หลัก เช่น 05052003")
                else:
                    candidate_key = f"{cn}#{cy} {cd}"
                    existing_uids = {u for u in uid_map.values() if u}
                    if candidate_key in set(df_master["Name"].tolist()):
                        st.error(f"ชื่อ '{candidate_key}' ถูกลงทะเบียนไว้แล้ว")
                    elif cuid and cuid in existing_uids:
                        st.error(f"UID / รหัสนิสิต '{cuid}' ถูกลงทะเบียนไว้แล้ว")
                    else:
                        try:
                            new_row = {
                                "Name": cn,
                                "Dept": cd,
                                "Year": cy,
                                "DOB": cdob,
                                "UID": cuid,
                                "Role": clean_cell(r_role),
                                "Food_Restriction": clean_cell(r_food),
                                "Favorites": clean_cell(r_fav),
                                "Note_To_Monito": clean_cell(r_note),
                            }
                            updated_raw = pd.concat([df_raw, pd.DataFrame([new_row])], ignore_index=True)
                            write_worksheet_df(MASTER_SHEET, updated_raw, spreadsheet_url=MASTER_SPREADSHEET_URL)
                            read_master_cached.clear()
                            write_log(f"Self-registered {candidate_key}")
                            st.success(f"ลงทะเบียน '{candidate_key}' สำเร็จแล้ว! 🎉")
                            st.balloons()
                        except Exception as e:
                            st.error(f"บันทึกข้อมูลไม่สำเร็จ ({type(e).__name__})")

# ----------------- VIEW 0: PUBLIC USE (Self-Serve / No Setup) -----------------
elif is_public_view:
    _, back_col = st.columns([7, 3])
    if back_col.button("🏠 กลับหน้าผู้เล่น", key="back_player_from_pub"):
        if "mode" in st.query_params:
            del st.query_params["mode"]
        st.rerun()

    st.subheader("🌐 โหมดทั่วไป (Public / สุ่มจับฉลากทันทีโดยไม่ต้องตั้งค่า Sheets)")
    st.caption("ดาวน์โหลดไฟล์ Template ไปกรอกรายชื่อ แล้วอัปโหลดกลับมาเพื่อสุ่มจับคู่แบบวงปิด (ไม่ยุ่งกับฐานข้อมูลชมรม)")

    tpl_df = pd.DataFrame([
        {"Name": "สมชาย", "Dept": "Team A", "Year": "1", "Role": "Member", "UID": "001", "Note": "ไม่ทานเผ็ด"},
        {"Name": "สมหญิง", "Dept": "Team B", "Year": "2", "Role": "Staff", "UID": "002", "Note": "ชอบช็อกโกแลต"},
        {"Name": "สมปอง", "Dept": "Team A", "Year": "1", "Role": "Member", "UID": "003", "Note": "-"},
    ])
    tpl_buf = io.BytesIO()
    with pd.ExcelWriter(tpl_buf, engine="openpyxl") as writer:
        tpl_df.to_excel(writer, index=False, sheet_name="Template")
    st.download_button(
        "⬇️ 1. ดาวน์โหลดไฟล์ Template (.xlsx)",
        data=tpl_buf.getvalue(),
        file_name="Monito_Public_Template.xlsx",
        use_container_width=True,
    )

    uploaded = st.file_uploader("📤 2. อัปโหลดไฟล์รายชื่อ (.xlsx หรือ .csv)", type=["xlsx", "csv"], key="pub_upload")
    if uploaded is not None:
        try:
            df_pub = pd.read_csv(uploaded) if uploaded.name.lower().endswith(".csv") else pd.read_excel(uploaded)
            if "Name" not in df_pub.columns:
                st.error("ไฟล์ต้องมีคอลัมน์ชื่อ 'Name'")
            else:
                for c in ["Dept", "Year", "Role", "UID", "Note"]:
                    if c not in df_pub.columns:
                        df_pub[c] = ""
                for c in ["Name", "Dept", "Year", "Role", "UID", "Note"]:
                    df_pub[c] = df_pub[c].map(clean_cell)
                df_pub = df_pub.loc[df_pub["Name"] != ""].reset_index(drop=True)
                pub_names = df_pub["Name"].tolist()
                if len(pub_names) < 3:
                    st.warning("ต้องมีรายชื่ออย่างน้อย 3 คนจึงจะสุ่มแบบวงปิดได้")
                elif len(set(pub_names)) != len(pub_names):
                    st.error("พบชื่อซ้ำในไฟล์ กรุณาแก้ไขคอลัมน์ Name ให้ไม่ซ้ำกัน")
                else:
                    st.success(f"โหลดรายชื่อสำเร็จ: {len(pub_names)} คน")
                    pc1, pc2 = st.columns(2)
                    pub_circles = pc1.slider("จำนวนวง", 1, max(1, len(pub_names) // 3), 1, key="pub_circles")
                    pub_start = pc2.selectbox("เริ่มลำดับจาก", [""] + pub_names, format_func=lambda x: "-- คนแรกในไฟล์ --" if not x else x, key="pub_start")
                    if st.button("🎲 สุ่มจับคู่ทันที", type="primary", use_container_width=True, key="pub_draw_btn"):
                        pairs_pub, _, _ = run_hamiltonian_draw(pub_names, num_circles=pub_circles)
                        chain_pub = order_pairs_by_chain(pairs_pub, pub_names, start_person=pub_start, start_mode="giver")
                        prof_pub = df_pub.set_index("Name").to_dict(orient="index")
                        out_rows = [
                            {
                                "วงที่": c_no,
                                "ลำดับ": o_no,
                                "ผู้จับ (Name)": g,
                                "จับได้ (Target)": t,
                                "ทีม/แผนกของเป้าหมาย": prof_pub.get(t, {}).get("Dept", ""),
                                "หมายเหตุของเป้าหมาย": prof_pub.get(t, {}).get("Note", ""),
                            }
                            for c_no, o_no, g, t in chain_pub
                        ]
                        st.session_state["pub_draw_result"] = pd.DataFrame(out_rows)

                    if "pub_draw_result" in st.session_state:
                        res_pub_df = st.session_state["pub_draw_result"]
                        st.dataframe(res_pub_df, use_container_width=True)
                        pub_xl = io.BytesIO()
                        with pd.ExcelWriter(pub_xl, engine="openpyxl") as writer:
                            res_pub_df.to_excel(writer, index=False, sheet_name="Results")
                        st.download_button(
                            "⬇️ ดาวน์โหลดผลลัพธ์ (.xlsx)",
                            data=pub_xl.getvalue(),
                            file_name="Monito_Public_Results.xlsx",
                            use_container_width=True,
                        )
        except Exception as e:
            st.error(f"อ่านไฟล์ไม่สำเร็จ: {type(e).__name__}")

# ----------------- VIEW 1: PLAYER -----------------
elif not is_admin_view:
    if not result_exists:
        st.info(f"ขณะนี้ยังไม่มีผลการจับฉลากในระบบ กรุณารอ Admin ดำเนินการสุ่มสำหรับกิจกรรม {EVENT_NAME}")
    elif master_error:
        st.error(f"ข้อมูลฐานชื่อมีปัญหา: {master_error}")
    else:
        st.markdown(
            f'<div class="status-box">'
            f'<span class="status-pill">● เปิดให้ดูผลแล้ว</span>'
            f'<p style="color:#64748b; margin:2px 0 0 0; font-size:0.92rem;">ผู้เข้าร่วมทั้งหมด</p>'
            f'<h2>{len(df_result)} คน</h2>'
            f'</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="tip-banner">💡 แนะนำให้เปิดลิงก์ผ่านเบราว์เซอร์หลัก (Safari หรือ Chrome) โดยตรง '
            'เนื่องจากระบบล็อกการดูผลไว้กับเบราว์เซอร์เครื่องแรกที่เปิด</div>',
            unsafe_allow_html=True,
        )

        result_lookup = df_result.drop_duplicates(subset=["Name"]).set_index("Name").to_dict(orient="index")
        dob_lookup = df_master.drop_duplicates(subset=["Name"]).set_index("Name")["DOB"].to_dict()

        # Pre-initialize browser device token cookie early so browser commits it before submit
        all_cookies = cookie_manager.get_all()
        cookie_token = clean_cell(cookie_manager.get("monito_device_token"))
        if cookie_token:
            st.session_state["local_device_token"] = cookie_token
        elif all_cookies is not None and not st.session_state.get("local_device_token"):
            fresh_token = str(uuid.uuid4())
            cookie_manager.set(
                "monito_device_token",
                fresh_token,
                expires_at=datetime.now() + timedelta(days=30),
            )
            st.session_state["local_device_token"] = fresh_token
        browser_token = clean_cell(cookie_token) or clean_cell(st.session_state.get("local_device_token", ""))

        selected_name = st.selectbox(
            "👤 เลือกชื่อของคุณ",
            options=[""] + df_result["Name"].tolist(),
            format_func=lambda v: "-- ค้นหาชื่อของคุณ --" if v == "" else name_to_label.get(v, v),
            key="player_name_select",
        )

        if selected_name:
            locked, remain_sec = is_dob_locked(selected_name)
            if locked:
                st.error(f"กรอกรหัสผิดเกินกำหนด กรุณารออีก {remain_sec} วินาที หรือติดต่อ Admin")
            else:
                with st.form("pwd_form", clear_on_submit=True):
                    pwd = st.date_input(
                        "🔑 รหัสผ่าน (เลือกวันเกิดจากปฏิทิน)",
                        value=None,
                        min_value=date(1940, 1, 1),
                        max_value=date.today(),
                        format="DD/MM/YYYY",
                        key="player_dob_input",
                    )
                    if st.form_submit_button("👀 ดูผลจับฉลาก"):
                        if normalize_dob(pwd) and hmac.compare_digest(normalize_dob(pwd), dob_lookup.get(selected_name, "")):
                            row_info = result_lookup[selected_name]
                            existing_token = clean_cell(row_info.get("Device_Token", ""))
                            existing_viewed = clean_cell(row_info.get("Viewed_At", ""))

                            if existing_token and existing_token != browser_token:
                                st.error("บัญชีนี้ถูกเปิดดูจากเครื่องอื่นไปแล้ว หากเปลี่ยนเครื่องกรุณาติดต่อ Admin เพื่อปลดล็อก")
                            else:
                                if not existing_token:
                                    if not browser_token:
                                        browser_token = str(uuid.uuid4())
                                        cookie_manager.set(
                                            "monito_device_token",
                                            browser_token,
                                            expires_at=datetime.now() + timedelta(days=30),
                                        )
                                        st.session_state["local_device_token"] = browser_token
                                    viewed_val = existing_viewed or get_bkk_time().strftime("%d/%m/%Y %H:%M:%S")
                                    try:
                                        update_view_and_device_batch(selected_name, viewed_val, browser_token)
                                    except Exception as e:
                                        logger.warning("Batch update error: %s", type(e).__name__)
                                elif not existing_viewed:
                                    viewed_val = get_bkk_time().strftime("%d/%m/%Y %H:%M:%S")
                                    try:
                                        update_view_and_device_batch(selected_name, viewed_val, existing_token)
                                    except Exception as e:
                                        logger.warning("Batch update error: %s", type(e).__name__)

                                reset_dob_attempts(selected_name)
                                st.session_state.update({
                                    "verified_user": selected_name,
                                    "verified_until": get_bkk_time().timestamp() + 300,
                                })
                                st.balloons()
                        else:
                            record_dob_failure(selected_name)
                            st.error("รหัสไม่ถูกต้อง")

            if st.session_state.get("verified_user") == selected_name and get_bkk_time().timestamp() <= float(st.session_state.get("verified_until", 0)):
                target = result_lookup[selected_name]["Monito"]
                st.markdown(
                    build_buddy_card_html(
                        target,
                        name_to_label,
                        master_profile_lookup,
                        buddy_term=BUDDY_TERM,
                        food_label=FOOD_LABEL,
                        fav_label=FAV_LABEL,
                        note_label=NOTE_LABEL,
                    ),
                    unsafe_allow_html=True,
                )
                offline_html = build_offline_card_html(
                    target,
                    name_to_label,
                    master_profile_lookup,
                    event_name=EVENT_NAME,
                    buddy_term=BUDDY_TERM,
                    food_label=FOOD_LABEL,
                    fav_label=FAV_LABEL,
                    note_label=NOTE_LABEL,
                )
                st.download_button(
                    "💾 บันทึกการ์ดบัดดี้เก็บไว้ออฟไลน์ (.html)",
                    data=offline_html.encode("utf-8"),
                    file_name=f"Monito_Buddy_{selected_name}.html",
                    mime="text/html",
                    use_container_width=True,
                )
                st.button("🙈 ซ่อนผลและออกจากระบบ", on_click=clear_player_state, use_container_width=True, type="primary")

    if REGISTRATION_OPEN and not result_exists:
        st.divider()
        if st.button("📝 ลงทะเบียนเข้าร่วม", key="goto_register_btn", use_container_width=True):
            st.query_params["mode"] = "register"
            st.rerun()

# ----------------- VIEW 2: ADMIN -----------------
else:
    _, back_col = st.columns([7, 3])
    if back_col.button("🏠 กลับหน้าผู้เล่น", key="back_player_btn"):
        if "mode" in st.query_params:
            del st.query_params["mode"]
        st.rerun()

    is_auth = st.session_state.get("is_admin", False) and get_bkk_time().timestamp() < st.session_state.get("admin_exp", 0)

    if not is_auth:
        st.subheader("🔐 เข้าสู่ระบบผู้ดูแล (Admin Console)")
        st.warning("กรุณาเข้าสู่ระบบด้วยรหัสผ่านสตาฟเพื่อจัดการการสุ่มและรายชื่อ")
        admin_pwd = st.text_input("Admin Password", type="password")
        if st.button("เข้าสู่ระบบ", type="primary", use_container_width=True):
            if verify_admin_auth(admin_pwd, cfg):
                st.session_state.update({"is_admin": True, "admin_exp": get_bkk_time().timestamp() + ADMIN_SESSION_SECONDS})
                write_log("Admin logged in")
                st.rerun()
            else:
                st.error("รหัสไม่ถูกต้อง")
    else:
        top_c1, top_c2, top_c3 = st.columns([5, 3, 2])
        top_c1.success("✅ เข้าสู่ระบบ Admin แล้ว")
        if top_c2.button("🔄 รีเฟรชข้อมูลล่าสุด"):
            st.cache_data.clear()
            st.rerun()
        if top_c3.button("ออกจากระบบ"):
            st.session_state.pop("is_admin", None)
            st.rerun()

        if master_error:
            st.error(f"ข้อมูลฐานชื่อมีปัญหา: {master_error}")

        if "draw_flash_warning" in st.session_state:
            st.warning(st.session_state.pop("draw_flash_warning"))

        c1, c2, c3 = st.columns(3)
        c1.metric("👥 ผู้เข้าร่วม", len(df_master))
        c2.metric("🔒 สถานะการสุ่ม", "เสร็จสิ้น" if result_exists else "รอการสุ่ม")
        c3.metric("📝 กฎที่มี", f"{len(st.session_state.get('locked_pairs', []))} Lock / {len(st.session_state.get('blocked_pairs', []))} Block")
        st.divider()

        sub_tab1, sub_tab2, sub_tab_roster, sub_tab3 = st.tabs([
            "🎯 สุ่มผล & ตั้งกฎ",
            "🔎 ตรวจสอบผล/สถานะ",
            "👥 จัดการรายชื่อ",
            "⚙️ ตั้งค่าระบบ",
        ])

        # ----- สุ่มผล -----
        with sub_tab1:
            if result_exists:
                st.info("มีการสุ่มผลแล้ว หากต้องการสุ่มใหม่ กรุณาล้างผลที่แท็บ 'ตั้งค่าระบบ' ก่อน")
            elif master_error:
                st.error(f"ไม่สามารถสุ่มได้จนกว่าจะแก้ไขฐานข้อมูล: {master_error}")
            elif len(df_master) < 3:
                st.warning("ต้องมีผู้เข้าร่วมอย่างน้อย 3 คนจึงจะสุ่มจับคู่ได้")
            else:
                if "locked_pairs" not in st.session_state:
                    st.session_state.locked_pairs = []
                if "blocked_pairs" not in st.session_state:
                    st.session_state.blocked_pairs = []

                st.markdown("##### 🔒 ล็อกคู่ (ต้องได้)")
                if st.session_state.locked_pairs:
                    for i, lock in enumerate(st.session_state.locked_pairs):
                        lc1, lc2, lc3 = st.columns([4, 4, 2])
                        lc1.write(f"**{name_to_label.get(lock['giver'], lock['giver'])}** ➡️")
                        lc2.write(f"**{name_to_label.get(lock['target'], lock['target'])}**")
                        if lc3.button("ลบ", key=f"del_lock_{i}"):
                            st.session_state.locked_pairs.pop(i)
                            st.rerun()
                with st.expander("➕ เพิ่มล็อกคู่"):
                    col1, col2 = st.columns(2)
                    avail_g = [n for n in df_master["Name"] if n not in [l["giver"] for l in st.session_state.locked_pairs]]
                    avail_t = [n for n in df_master["Name"] if n not in [l["target"] for l in st.session_state.locked_pairs]]
                    with col1:
                        giver = st.selectbox("ผู้จับ", [""] + avail_g, format_func=lambda x: name_to_label.get(x, x) if x else "-- เลือกผู้จับ --", key="lock_g")
                    with col2:
                        target = st.selectbox("จับได้ใคร", [""] + avail_t, format_func=lambda x: name_to_label.get(x, x) if x else "-- เลือกเป้าหมาย --", key="lock_t")
                    if st.button("บันทึกล็อกคู่", use_container_width=True):
                        if not giver or not target:
                            st.error("เลือกให้ครบ")
                        elif giver == target:
                            st.error("ห้ามจับตัวเอง")
                        else:
                            st.session_state.locked_pairs.append({"giver": giver, "target": target})
                            st.rerun()

                st.markdown("##### 🚫 ห้ามคู่ (ห้ามได้)")
                if st.session_state.blocked_pairs:
                    existing_block_set = {(b["giver"], b["target"]) for b in st.session_state.blocked_pairs}
                    seen_blocks = set()
                    for i, block in enumerate(st.session_state.blocked_pairs):
                        g, t = block["giver"], block["target"]
                        if (g, t) in seen_blocks:
                            continue
                        is_mutual = (t, g) in existing_block_set
                        seen_blocks.add((g, t))
                        if is_mutual:
                            seen_blocks.add((t, g))
                        bc1, bc2, bc3 = st.columns([4, 4, 2])
                        bc1.write(f"**{name_to_label.get(g, g)}** {'↔️ ❌' if is_mutual else '❌'}")
                        bc2.write(f"**{name_to_label.get(t, t)}**")
                        if bc3.button("ลบ", key=f"del_block_{i}"):
                            remove_set = {(g, t), (t, g)} if is_mutual else {(g, t)}
                            st.session_state.blocked_pairs = [
                                b for b in st.session_state.blocked_pairs
                                if (b["giver"], b["target"]) not in remove_set
                            ]
                            st.rerun()
                with st.expander("➖ เพิ่มห้ามคู่"):
                    col1, col2 = st.columns(2)
                    with col1:
                        b_giver = st.selectbox("ผู้จับ", [""] + df_master["Name"].tolist(), format_func=lambda x: name_to_label.get(x, x) if x else "-- เลือกผู้จับ --", key="block_g")
                    with col2:
                        b_target = st.selectbox("ห้ามจับได้ใคร", [""] + df_master["Name"].tolist(), format_func=lambda x: name_to_label.get(x, x) if x else "-- เลือกเป้าหมาย --", key="block_t")
                    mutual_block = st.checkbox("🔁 ห้ามทั้งสองฝั่ง (ห้าม ก ได้ ข และ ข ได้ ก พร้อมกัน)", value=True, key="block_mutual")
                    if st.button("บันทึกห้ามคู่", use_container_width=True):
                        if not b_giver or not b_target:
                            st.error("เลือกให้ครบ")
                        elif b_giver == b_target:
                            st.error("ระบบห้ามจับตัวเองอยู่แล้ว")
                        else:
                            existing_block_set = {(b["giver"], b["target"]) for b in st.session_state.blocked_pairs}
                            candidates = [{"giver": b_giver, "target": b_target}]
                            if mutual_block:
                                candidates.append({"giver": b_target, "target": b_giver})
                            added = 0
                            for item in candidates:
                                if (item["giver"], item["target"]) not in existing_block_set:
                                    st.session_state.blocked_pairs.append(item)
                                    existing_block_set.add((item["giver"], item["target"]))
                                    added += 1
                            if added == 0:
                                st.warning("คู่นี้มีอยู่ในรายการห้ามคู่แล้ว")
                            else:
                                st.rerun()

                st.markdown("##### 🎭 กฎตามบทบาท & ประวัติ (Soft Rules)")
                rc1, rc2 = st.columns(2)
                forbid_camper_camper = rc1.checkbox("ห้ามลูกค่ายจับได้ลูกค่ายกันเอง", value=False)
                forbid_staff_staff = rc2.checkbox("ห้ามสตาฟจับได้สตาฟกันเอง", value=False)
                avoid_history = st.checkbox(
                    f"📜 ห้ามจับได้คู่ซ้ำกับประวัติจริงที่ผ่านมา (Group: {GROUP_ID})",
                    value=False,
                    key="avoid_history_cb",
                )

                st.markdown("##### 🔗 การเรียงลำดับผลใน Google Sheet (เรียงตามลำดับการจับ)")
                oc1, oc2 = st.columns(2)
                draw_start_mode = oc1.radio(
                    "เริ่มลำดับจาก",
                    ["ผู้จับคนแรก (Giver)", "ผู้ถูกจับคนแรก (Target)"],
                    horizontal=True,
                    key="draw_start_mode",
                )
                draw_start_person = oc2.selectbox(
                    "เลือกคนเริ่มต้น (ไม่เลือก = เริ่มจากคนแรก)",
                    options=[""] + df_master["Name"].tolist(),
                    format_func=lambda x: name_to_label.get(x, x) if x else "-- เริ่มจากคนแรกในรายชื่อ --",
                    key="draw_start_person",
                )

                st.markdown("---")
                num_circles = st.slider("จำนวนวง", 1, max(1, len(df_master) // 3), 1)

                if st.button("🎲 เริ่มสุ่มจับคู่", type="primary", use_container_width=True):
                    with st.spinner("กำลังคำนวณและเขียนลง Sheets..."):
                        names = df_master["Name"].tolist()
                        role_map = {row["Name"]: normalize_role(row.get("Role", "")) for _, row in df_master.iterrows()}
                        hist_uid_pairs, hist_name_pairs = set(), set()
                        if avoid_history:
                            df_hist = read_history_cached()
                            hist_uid_pairs, hist_name_pairs = build_history_pair_checker(
                                df_hist, group_id=GROUP_ID, official_only=True
                            )
                        try:
                            best_pairs, best_rv, best_hv = run_hamiltonian_draw(
                                names=names,
                                locked_pairs=st.session_state.locked_pairs,
                                blocked_pairs=st.session_state.blocked_pairs,
                                num_circles=num_circles,
                                role_map=role_map,
                                forbid_camper_camper=forbid_camper_camper,
                                forbid_staff_staff=forbid_staff_staff,
                                uid_map=uid_map,
                                hist_uid_pairs=hist_uid_pairs,
                                hist_name_pairs=hist_name_pairs,
                            )
                        except ValueError as e:
                            st.error(str(e))
                            best_pairs = None

                        if best_pairs:
                            chain_rows = order_pairs_by_chain(
                                best_pairs,
                                names,
                                start_person=draw_start_person,
                                start_mode="target" if "Target" in draw_start_mode else "giver",
                            )
                            ordered_givers = [g for _, _, g, _ in chain_rows]
                            result_to_save = pd.DataFrame([
                                {
                                    "Name": g,
                                    "Dept": master_profile_lookup.get(g, {}).get("Dept", ""),
                                    "Year": master_profile_lookup.get(g, {}).get("Year", ""),
                                    "Monito": best_pairs[g],
                                    "Viewed_At": "",
                                    "Device_Token": "",
                                }
                                for g in ordered_givers
                            ])

                            try:
                                write_worksheet_df(RESULT_SHEET, result_to_save[RESULT_COLUMNS])
                                camo_ok = _set_monito_camouflage(hide=True)
                                read_result_cached.clear()
                                write_log(f"Draw generated successfully. (role_violations={best_rv}, history_repeats={best_hv})")

                                warnings = []
                                if best_rv > 0:
                                    warnings.append(f"⚠️ แหกกฎบทบาท {best_rv} คู่")
                                if best_hv > 0:
                                    warnings.append(f"⚠️ ซ้ำประวัติเก่า {best_hv} คู่")
                                if not camo_ok:
                                    warnings.append("⚠️ ซ่อนสีตัวอักษรใน Google Sheets ไม่สำเร็จ")
                                if warnings:
                                    st.session_state["draw_flash_warning"] = " | ".join(warnings)

                                st.success("สุ่มและบันทึกผลสำเร็จ!")
                                time.sleep(1.2)
                                st.rerun()
                            except Exception as e:
                                st.error(f"บันทึกผลไม่สำเร็จ ({type(e).__name__})")

        # ----- ค้นหาและดูสถานะ -----
        with sub_tab2:
            st.markdown("### 👁️ สถานะการเปิดดูผล (Read Receipt)")
            if result_exists:
                viewed_mask = (df_result["Viewed_At"].notna()) & (df_result["Viewed_At"] != "")
                viewed = df_result[viewed_mask]["Name"].tolist()
                not_viewed = df_result[~viewed_mask]["Name"].tolist()

                vc1, vc2 = st.columns(2)
                vc1.metric("✅ เปิดดูแล้ว", f"{len(viewed)} คน")
                vc2.metric("❌ ยังไม่เปิดดู", f"{len(not_viewed)} คน")

                with st.expander("รายชื่อคนที่ยังไม่เปิดดู", expanded=True):
                    if not_viewed:
                        not_viewed_labels = [name_to_label.get(n, n) for n in not_viewed]
                        st.error(", ".join(not_viewed_labels))
                    else:
                        st.success("ทุกคนเข้ามาดูผลครบแล้ว!")
            else:
                st.info("ยังไม่มีการสุ่มผล")

            st.divider()
            st.markdown("### 🔓 ปลดล็อกเครื่องผู้เล่น (Reset Device Token)")
            if result_exists:
                locked_players = df_result[df_result["Device_Token"].astype(str).str.strip() != ""]["Name"].tolist()
                if not locked_players:
                    st.info("ยังไม่มีผู้เล่นที่ถูกล็อกเครื่อง")
                else:
                    unlock_target = st.selectbox(
                        "เลือกผู้เล่นที่ต้องการปลดล็อกเครื่อง",
                        options=[""] + locked_players,
                        format_func=lambda v: "-- เลือกชื่อ --" if v == "" else name_to_label.get(v, v),
                        key="admin_unlock_select",
                    )
                    if unlock_target and st.button("🔓 ปลดล็อกเครื่อง", use_container_width=True):
                        try:
                            clear_player_device_token(unlock_target)
                            write_log(f"Unlocked device token for {unlock_target}")
                            st.success(f"ปลดล็อกเครื่องให้ {name_to_label.get(unlock_target, unlock_target)} เรียบร้อยแล้ว")
                            time.sleep(1)
                            st.rerun()
                        except Exception as e:
                            st.error(f"ปลดล็อกไม่สำเร็จ ({type(e).__name__})")
            else:
                st.info("ยังไม่มีการสุ่มผล")

            st.divider()
            st.markdown("### 🔎 ค้นหาผล (ไปข้างหน้า & ย้อนกลับ)")
            sc1, sc2 = st.columns(2)
            with sc1:
                admin_search = st.selectbox(
                    "ผู้จับ ➡️ จับได้ใคร?",
                    options=[""] + (df_result["Name"].tolist() if result_exists else []),
                    format_func=lambda v: "-- เลือกผู้จับ --" if v == "" else name_to_label.get(v, v),
                    key="admin_forward_search",
                )
                if admin_search and result_exists:
                    admin_res_map = df_result.drop_duplicates(subset=["Name"]).set_index("Name").to_dict(orient="index")
                    target = admin_res_map[admin_search]["Monito"]
                    st.success(f"**{name_to_label.get(admin_search, admin_search)}** จับได้ ➡️ **{name_to_label.get(target, target)}**")
            with sc2:
                admin_reverse_search = st.selectbox(
                    "เป้าหมาย ⬅️ ใครจับได้คนนี้?",
                    options=[""] + (df_result["Name"].tolist() if result_exists else []),
                    format_func=lambda v: "-- เลือกชื่อเป้าหมาย --" if v == "" else name_to_label.get(v, v),
                    key="admin_reverse_search",
                )
                if admin_reverse_search and result_exists:
                    givers = df_result.loc[df_result["Monito"] == admin_reverse_search, "Name"].tolist()
                    if givers:
                        giver_labels = ", ".join(name_to_label.get(g, g) for g in givers)
                        st.info(f"คนที่จับได้ **{name_to_label.get(admin_reverse_search, admin_reverse_search)}** คือ ➡️ **{giver_labels}**")
                    else:
                        st.warning("ไม่พบผู้ที่จับได้คนนี้")

            st.divider()
            st.markdown("### 👀 ทดลองดูหน้าจอผลลัพธ์ (Admin Demo Preview)")
            st.caption("จำลองมุมมองการ์ดบัดดี้ที่ผู้เล่นจะเห็น (ใช้เช็กการแสดงผลข้อความยาว/ข้อจำกัดอาหารได้แม้ยังไม่สุ่มผล)")
            demo_target = st.selectbox(
                "เลือกชื่อตัวอย่าง (จำลองว่าจับได้คนนี้)",
                options=[""] + df_master["Name"].tolist(),
                format_func=lambda v: "-- เลือกชื่อเพื่อดูตัวอย่างการ์ด --" if v == "" else name_to_label.get(v, v),
                key="admin_demo_preview_select",
            )
            if demo_target:
                st.markdown(
                    build_buddy_card_html(
                        demo_target,
                        name_to_label,
                        master_profile_lookup,
                        is_demo=True,
                        buddy_term=BUDDY_TERM,
                        food_label=FOOD_LABEL,
                        fav_label=FAV_LABEL,
                        note_label=NOTE_LABEL,
                    ),
                    unsafe_allow_html=True,
                )

        # ----- จัดการรายชื่อ (ตัดคนออก / แทรกคนเข้า / เพิ่มรายชื่อ) -----
        with sub_tab_roster:
            st.markdown("### ✂️ ตัดรายชื่อออกกลางคัน (ไม่ต้องสุ่มใหม่ทั้งวง)")
            st.caption("ระบบจะเชื่อมวงอัตโนมัติ (เช่น ก ➡️ ข ➡️ ค จะกลายเป็น ก ➡️ ค) โดยไม่กระทบคนอื่นในวง")
            if not result_exists:
                st.info("ยังไม่มีผลการจับฉลาก (หากต้องการลบคนก่อนสุ่ม สามารถแก้ใน Google Sheets แล้วกดรีเฟรช)")
            else:
                splice_target = st.selectbox(
                    "เลือกผู้เล่นที่ไม่มา / ต้องการตัดออกจากวง",
                    options=[""] + df_result["Name"].tolist(),
                    format_func=lambda v: "-- เลือกผู้เล่นที่ต้องการตัดออก --" if v == "" else name_to_label.get(v, v),
                    key="admin_splice_target",
                )
                also_remove_master = st.checkbox("ลบรายชื่อนี้ออกจากแท็บ 'รายชื่อ' ด้วย", value=False, key="splice_rm_master")
                if splice_target and st.button("✂️ ตัดรายชื่อออกและเชื่อมวงอัตโนมัติ", type="primary", use_container_width=True):
                    try:
                        df_spliced, giver, next_target, giver_viewed = splice_out_participant(df_result, splice_target)
                        write_worksheet_df(RESULT_SHEET, df_spliced[RESULT_COLUMNS])
                        camo_ok = _set_monito_camouflage(hide=True)

                        if also_remove_master:
                            raw_clean = df_raw.copy()
                            raw_keys = raw_clean.apply(
                                lambda r: f"{clean_cell(r.get('Name'))}#{clean_cell(r.get('Year'))} {clean_cell(r.get('Dept'))}"
                                if (clean_cell(r.get("Name")) and clean_cell(r.get("Year")) and clean_cell(r.get("Dept")))
                                else clean_cell(r.get("Name")),
                                axis=1,
                            )
                            raw_clean = raw_clean.loc[raw_keys != splice_target].copy()
                            write_worksheet_df(MASTER_SHEET, raw_clean, spreadsheet_url=MASTER_SPREADSHEET_URL)
                            read_master_cached.clear()

                        read_result_cached.clear()
                        write_log(f"Spliced out {splice_target}: {giver} -> {next_target}")
                        msg = (
                            f"✅ ตัด {name_to_label.get(splice_target, splice_target)} ออกแล้ว! "
                            f"เชื่อม {name_to_label.get(giver, giver)} ➡️ {name_to_label.get(next_target, next_target)}"
                        )
                        if giver_viewed:
                            msg += f" — ⚠️ {name_to_label.get(giver, giver)} เคยเปิดดูผลไปแล้ว กรุณาแจ้งให้เข้ามาดูบัดดี้ใหม่!"
                        if not camo_ok:
                            msg += " | ⚠️ ซ่อนสีคอลัมน์ D ไม่สำเร็จ"
                        st.session_state["draw_flash_warning"] = msg
                        st.rerun()
                    except Exception as e:
                        st.error(f"ไม่สามารถตัดรายชื่อออกได้: {e}")

                st.divider()
                st.markdown("### ➕ แทรกคนมาใหม่เข้าวงกลางคัน")
                not_in_result = [n for n in df_master["Name"].tolist() if n not in set(df_result["Name"].tolist())]
                if not not_in_result:
                    st.info("ผู้เข้าร่วมทุกคนในแท็บ 'รายชื่อ' อยู่ในผลการจับฉลากครบแล้ว (เพิ่มคนใหม่ด้านล่างก่อนจึงจะแทรกเข้าวงได้)")
                else:
                    ic1, ic2 = st.columns(2)
                    ins_person = ic1.selectbox(
                        "เลือกคนใหม่ที่ต้องการแทรกเข้าวง",
                        options=[""] + not_in_result,
                        format_func=lambda v: "-- เลือกคนใหม่ --" if v == "" else name_to_label.get(v, v),
                        key="admin_insert_person",
                    )
                    unviewed_givers = df_result[df_result["Viewed_At"].astype(str).str.strip() == ""]["Name"].tolist()
                    all_givers = df_result["Name"].tolist()
                    ordered_giver_opts = unviewed_givers + [g for g in all_givers if g not in unviewed_givers]
                    ins_after = ic2.selectbox(
                        "แทรกต่อจากผู้จับคนไหน (แนะนำคนที่ยังไม่ดูผล)",
                        options=[""] + ordered_giver_opts,
                        format_func=lambda v: "-- เลือกผู้จับ --" if v == "" else (
                            f"{name_to_label.get(v, v)} {'(ยังไม่ดูผล)' if v in unviewed_givers else '(ดูแล้ว)'}"
                        ),
                        key="admin_insert_after",
                    )
                    if ins_person and ins_after and st.button("➕ แทรกเข้าวงอัตโนมัติ", use_container_width=True):
                        try:
                            prof = master_profile_lookup.get(ins_person, {})
                            new_p = {"Name": ins_person, "Dept": prof.get("Dept", ""), "Year": prof.get("Year", "")}
                            df_inserted, old_target, giver_viewed = insert_into_cycle(df_result, new_p, ins_after)
                            write_worksheet_df(RESULT_SHEET, df_inserted[RESULT_COLUMNS])
                            camo_ok = _set_monito_camouflage(hide=True)
                            read_result_cached.clear()
                            write_log(f"Inserted {ins_person} after {ins_after} (old target: {old_target})")
                            msg = (
                                f"✅ แทรก {name_to_label.get(ins_person, ins_person)} เข้าวงสำเร็จ "
                                f"({name_to_label.get(ins_after, ins_after)} ➡️ {name_to_label.get(ins_person, ins_person)} ➡️ {name_to_label.get(old_target, old_target)})"
                            )
                            if giver_viewed:
                                msg += f" — ⚠️ แจ้ง {name_to_label.get(ins_after, ins_after)} ให้เข้ามาดูผลใหม่ด้วย!"
                            if not camo_ok:
                                msg += " | ⚠️ ซ่อนสีคอลัมน์ D ไม่สำเร็จ"
                            st.session_state["draw_flash_warning"] = msg
                            st.rerun()
                        except Exception as e:
                            st.error(f"ไม่สามารถแทรกเข้าวงได้: {e}")

            st.divider()
            st.markdown("### 📝 เพิ่มผู้เข้าร่วมใหม่ลงแท็บ 'รายชื่อ'")
            with st.form("add_master_person_form", clear_on_submit=True):
                ac1, ac2, ac3 = st.columns(3)
                new_p_name = ac1.text_input("ชื่อเล่น/ชื่อจริง *")
                new_p_dept = ac2.text_input("ภาควิชา/กลุ่ม *")
                new_p_year = ac3.selectbox(
                    "ชั้นปี/รุ่น (ว่าง = คำนวณจากรหัสนิสิต)",
                    options=YEAR_OPTIONS,
                    format_func=lambda v: "คำนวณอัตโนมัติจากรหัสนิสิต" if v == "" else v,
                    key="admin_add_year_select",
                )
                ac4, ac5, ac6 = st.columns(3)
                new_p_dob = ac4.date_input(
                    "วันเกิด (เลือกจากปฏิทิน) *",
                    value=None,
                    min_value=date(1940, 1, 1),
                    max_value=date.today(),
                    format="DD/MM/YYYY",
                    key="admin_add_dob_input",
                )
                new_p_role = ac5.text_input("บทบาท (Staff / Camper)")
                new_p_uid = ac6.text_input("UID / เลขนิสิต (ใช้คำนวณชั้นปีได้)")
                new_p_food = st.text_input("ข้อจำกัดด้านอาหาร / สิ่งที่แพ้")
                new_p_fav = st.text_input("ของที่ชอบ")
                new_p_note = st.text_area("สิ่งที่อยากบอกโมนิโต้", height=80)
                if st.form_submit_button("💾 บันทึกลงแท็บ 'รายชื่อ'", use_container_width=True):
                    n_name, n_dept, n_dob, n_uid = (
                        clean_cell(new_p_name),
                        clean_cell(new_p_dept),
                        normalize_dob(new_p_dob),
                        clean_cell(new_p_uid),
                    )
                    n_year = clean_cell(new_p_year) or compute_year_from_uid(n_uid)
                    if not (n_name and n_dept and n_year and n_dob):
                        st.error("กรุณากรอก ชื่อ, ภาควิชา, วันเกิด และชั้นปี (หรือกรอกรหัสนิสิตให้คำนวณอัตโนมัติ)")
                    elif not re.fullmatch(r"\d{8}", n_dob):
                        st.error("รหัสวันเกิด (DOB) ต้องเป็นตัวเลข 8 หลัก (เช่น 05052003)")
                    else:
                        candidate_key = f"{n_name}#{n_year} {n_dept}"
                        if candidate_key in set(df_master["Name"].tolist()):
                            st.error(f"มีชื่อ '{candidate_key}' อยู่ในระบบแล้ว")
                        else:
                            try:
                                new_row = {
                                    "Name": n_name,
                                    "Dept": n_dept,
                                    "Year": n_year,
                                    "DOB": n_dob,
                                    "UID": clean_cell(new_p_uid),
                                    "Role": clean_cell(new_p_role),
                                    "Food_Restriction": clean_cell(new_p_food),
                                    "Favorites": clean_cell(new_p_fav),
                                    "Note_To_Monito": clean_cell(new_p_note),
                                }
                                updated_raw = pd.concat([df_raw, pd.DataFrame([new_row])], ignore_index=True)
                                write_worksheet_df(MASTER_SHEET, updated_raw, spreadsheet_url=MASTER_SPREADSHEET_URL)
                                read_master_cached.clear()
                                write_log(f"Added participant {candidate_key}")
                                st.success(f"เพิ่ม {candidate_key} ลงแท็บ 'รายชื่อ' สำเร็จ!")
                                time.sleep(1)
                                st.rerun()
                            except Exception as e:
                                st.error(f"บันทึกรายชื่อไม่สำเร็จ ({type(e).__name__})")

        # ----- ตั้งค่าระบบ -----
        with sub_tab3:
            st.markdown("### ตั้งค่าข้อมูลค่าย")
            st.caption("สามารถเปลี่ยนชื่อค่ายได้โดยพิมพ์ `event_name` ในแท็บ 'ตั้งค่า' หรือตั้งค่าด้านล่าง")

            if result_exists:
                st.markdown("##### 📊 ดาวน์โหลด Excel สำรอง (เรียงตามลำดับการจับ)")
                ec1, ec2 = st.columns(2)
                excel_start_mode = ec1.radio(
                    "เริ่มลำดับใน Excel จาก",
                    ["ผู้จับคนแรก (Giver)", "ผู้ถูกจับคนแรก (Target)"],
                    horizontal=True,
                    key="excel_start_mode",
                )
                excel_start_person = ec2.selectbox(
                    "เลือกคนเริ่มต้นใน Excel",
                    options=[""] + df_result["Name"].tolist(),
                    format_func=lambda v: "-- เริ่มจากแถวแรก --" if v == "" else name_to_label.get(v, v),
                    key="excel_start_person",
                )

                result_pairs = dict(zip(df_result["Name"], df_result["Monito"]))
                chain_rows = order_pairs_by_chain(
                    result_pairs,
                    df_result["Name"].tolist(),
                    start_person=excel_start_person,
                    start_mode="target" if "Target" in excel_start_mode else "giver",
                )
                result_by_name = df_result.drop_duplicates(subset=["Name"]).set_index("Name").to_dict(orient="index")
                person_labels = {row["Name"]: display_label(row) for _, row in df_master.iterrows()}
                export_rows = []
                for circle_no, order_no, giver_name, target_name in chain_rows:
                    r_info = result_by_name.get(giver_name, {})
                    export_rows.append({
                        "วงที่": circle_no,
                        "ลำดับ": order_no,
                        "Name": giver_name,
                        "Dept": r_info.get("Dept", ""),
                        "Year": r_info.get("Year", ""),
                        "Monito": person_labels.get(target_name, target_name),
                        "Viewed_At": r_info.get("Viewed_At", ""),
                        "สถานะผูกเครื่อง": "ผูกเครื่องแล้ว" if clean_cell(r_info.get("Device_Token", "")) else "-",
                    })
                export_df = pd.DataFrame(export_rows)

                buffer = io.BytesIO()
                with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
                    export_df.to_excel(writer, index=False, sheet_name="ผลจับฉลาก")
                    ws_xl = writer.sheets["ผลจับฉลาก"]
                    ws_xl.freeze_panes = "A2"
                    ws_xl.column_dimensions["C"].width = 24
                    ws_xl.column_dimensions["F"].width = 32

                st.download_button(
                    "⬇️ ดาวน์โหลด Excel สำรอง (สำหรับหน้างานออฟไลน์)",
                    data=buffer.getvalue(),
                    file_name=f"Monito_{EVENT_NAME}.xlsx",
                )

            with st.expander("📌 บันทึกผลรอบนี้ลงประวัติ (History — กันจับซ้ำข้ามค่าย/รอบ)"):
                if not result_exists:
                    st.info("ยังไม่มีผลการจับฉลากในรอบนี้")
                else:
                    default_round_id = f"{GROUP_ID}_{get_bkk_time().strftime('%Y%m%d_%H%M')}"
                    round_id_input = st.text_input("ชื่อรอบ (Round_ID)", value=default_round_id, key="hist_round_id")
                    hist_is_official = st.checkbox("บันทึกเป็นรอบจริง (Official — รอบเทสไม่ควรติ๊ก)", value=True, key="hist_is_official")
                    if st.button("📌 บันทึกผลรอบนี้ลงแท็บ History", use_container_width=True):
                        try:
                            curr_hist = read_history_cached()
                            saved_at_str = get_bkk_time().strftime("%d/%m/%Y %H:%M:%S")
                            new_hist_rows = [
                                {
                                    "Round_ID": clean_cell(round_id_input) or default_round_id,
                                    "Group_ID": GROUP_ID,
                                    "Saved_At": saved_at_str,
                                    "Giver_UID": uid_map.get(r["Name"], ""),
                                    "Target_UID": uid_map.get(r["Monito"], ""),
                                    "Giver_Name": r["Name"],
                                    "Target_Name": r["Monito"],
                                    "Is_Official": "TRUE" if hist_is_official else "FALSE",
                                }
                                for _, r in df_result.iterrows()
                            ]
                            combined_hist = pd.concat([curr_hist, pd.DataFrame(new_hist_rows)], ignore_index=True)
                            write_worksheet_df(HISTORY_SHEET, combined_hist[HISTORY_COLUMNS])
                            read_history_cached.clear()
                            write_log(f"Saved {len(new_hist_rows)} pairs to History ({round_id_input}, official={hist_is_official})")
                            st.success(f"บันทึกผล {len(new_hist_rows)} คู่ลงแท็บ History สำเร็จ!")
                        except Exception as e:
                            st.error(f"บันทึกประวัติไม่สำเร็จ ({type(e).__name__})")

            with st.expander("🎨 ตั้งค่าชื่อกิจกรรม, ธีม & การรับลงทะเบียน (General Use)"):
                new_event_name = st.text_input("ชื่อกิจกรรม (event_name)", value=EVENT_NAME, key="cfg_event_name")
                new_group_id = st.text_input("รหัสกลุ่มสำหรับแยกประวัติ (group_id)", value=GROUP_ID, key="cfg_group_id")
                new_buddy_term = st.text_input("คำเรียกคู่จับฉลาก (เช่น บัดดี้, Secret Santa, คู่ของขวัญ)", value=BUDDY_TERM, key="cfg_buddy_term")
                theme_keys = list(THEME_PRESETS.keys())
                new_theme_key = st.selectbox(
                    "ธีมสีหน้าเว็บ (theme_preset)",
                    options=theme_keys,
                    index=theme_keys.index(THEME_KEY) if THEME_KEY in theme_keys else 0,
                    format_func=lambda k: THEME_PRESETS[k]["name"],
                    key="cfg_theme_preset",
                )
                new_reg_open = st.checkbox("เปิดรับลงทะเบียนออนไลน์ (?mode=register)", value=REGISTRATION_OPEN, key="cfg_reg_open")
                if st.button("💾 บันทึกการตั้งค่ากิจกรรม", use_container_width=True):
                    try:
                        curr_cfg_df = _read_ws_df(CONFIG_SHEET)
                        kept_rows = [
                            r for _, r in curr_cfg_df.iterrows()
                            if clean_cell(r.get("Key")) not in {"event_name", "group_id", "buddy_term", "theme_preset", "registration_open"}
                        ]
                        kept_rows.extend([
                            {"Key": "event_name", "Value": clean_cell(new_event_name) or EVENT_NAME},
                            {"Key": "group_id", "Value": clean_cell(new_group_id) or "default"},
                            {"Key": "buddy_term", "Value": clean_cell(new_buddy_term) or "บัดดี้"},
                            {"Key": "theme_preset", "Value": new_theme_key},
                            {"Key": "registration_open", "Value": "TRUE" if new_reg_open else "FALSE"},
                        ])
                        write_worksheet_df(CONFIG_SHEET, pd.DataFrame(kept_rows))
                        read_config_cached.clear()
                        st.success("บันทึกการตั้งค่ากิจกรรมสำเร็จ!")
                        time.sleep(1)
                        st.rerun()
                    except Exception as e:
                        st.error(f"บันทึกไม่สำเร็จ ({type(e).__name__})")

            with st.expander("📱 สร้าง QR Code สำหรับแชร์ลิงก์หน้างาน"):
                qr_url_input = st.text_input(
                    "วาง URL หน้าเว็บที่ต้องการทำ QR Code (เช่น หน้าผู้เล่น หรือเติม ?mode=register)",
                    value="https://monito-anurakscicu.streamlit.app/",
                    key="qr_url_input",
                )
                if qr_url_input.strip():
                    svg_bytes = generate_qr_svg(qr_url_input.strip())
                    if svg_bytes:
                        st.image(svg_bytes, caption=qr_url_input.strip(), width=240)
                        st.download_button(
                            "⬇️ ดาวน์โหลด QR Code (.svg)",
                            data=svg_bytes,
                            file_name="Monito_QRCode.svg",
                            mime="image/svg+xml",
                            use_container_width=True,
                        )
                    else:
                        st.info("กรุณาติดตั้งแพ็กเกจ segno เพื่อสร้าง QR Code")

            with st.expander("♻️ กู้คืนผลจากแท็บ Backup"):
                try:
                    backup_tabs = list_backup_tabs_cached()
                except Exception:
                    backup_tabs = []
                if not backup_tabs:
                    st.info("ยังไม่มีแท็บ Backup ใน Google Sheets")
                else:
                    chosen_bk = st.selectbox("เลือกแท็บ Backup ที่ต้องการกู้คืน", [""] + backup_tabs, key="restore_bk_select")
                    if chosen_bk and st.button("♻️ กู้คืนผลจาก Backup นี้", use_container_width=True):
                        try:
                            df_bk = _read_ws_df(chosen_bk)
                            for col in RESULT_COLUMNS:
                                if col not in df_bk.columns:
                                    df_bk[col] = ""
                            write_worksheet_df(RESULT_SHEET, df_bk[RESULT_COLUMNS])
                            camo_ok = _set_monito_camouflage(hide=True)
                            read_result_cached.clear()
                            write_log(f"Restored results from {chosen_bk}")
                            if not camo_ok:
                                st.session_state["draw_flash_warning"] = "⚠️ กู้คืนผลแล้ว แต่ซ่อนสีคอลัมน์ D ไม่สำเร็จ"
                            st.success(f"กู้คืนผลจาก {chosen_bk} สำเร็จแล้ว!")
                            time.sleep(1.2)
                            st.rerun()
                        except Exception as e:
                            st.error(f"กู้คืนไม่สำเร็จ ({type(e).__name__})")

            with st.expander("🔑 ตั้งค่า/เปลี่ยนรหัสผ่าน Admin (บันทึกเป็น PBKDF2 Hash ลงชีท)"):
                cur_admin_pwd = st.text_input("รหัสผ่าน Admin ปัจจุบัน", type="password", key="chg_cur_pwd")
                new_admin_pwd = st.text_input("รหัสผ่าน Admin ใหม่ (อย่างน้อย 6 ตัวอักษร)", type="password", key="chg_new_pwd")
                cfm_admin_pwd = st.text_input("ยืนยันรหัสผ่าน Admin ใหม่", type="password", key="chg_cfm_pwd")
                if st.button("💾 บันทึกรหัสผ่าน Admin ใหม่", use_container_width=True):
                    if not verify_admin_auth(cur_admin_pwd, cfg):
                        st.error("รหัสผ่านปัจจุบันไม่ถูกต้อง")
                    elif len(new_admin_pwd) < 6:
                        st.error("รหัสผ่านใหม่ต้องมีอย่างน้อย 6 ตัวอักษร")
                    elif new_admin_pwd != cfm_admin_pwd:
                        st.error("รหัสผ่านใหม่และการยืนยันไม่ตรงกัน")
                    else:
                        try:
                            new_salt = uuid.uuid4().hex
                            new_hash = hashlib.pbkdf2_hmac("sha256", new_admin_pwd.encode(), new_salt.encode(), PBKDF2_ITERATIONS).hex()
                            curr_cfg_df = _read_ws_df(CONFIG_SHEET)
                            kept_rows = [
                                r for _, r in curr_cfg_df.iterrows()
                                if clean_cell(r.get("Key")) not in {"admin_salt", "admin_hash", "admin_iterations"}
                            ]
                            kept_rows.extend([
                                {"Key": "admin_salt", "Value": new_salt},
                                {"Key": "admin_hash", "Value": new_hash},
                                {"Key": "admin_iterations", "Value": str(PBKDF2_ITERATIONS)},
                            ])
                            write_worksheet_df(CONFIG_SHEET, pd.DataFrame(kept_rows))
                            read_config_cached.clear()
                            write_log("Admin password hash updated.")
                            st.success("บันทึกรหัสผ่าน Admin แบบเข้ารหัส (PBKDF2 Hash) ลงชีทสำเร็จ!")
                            time.sleep(1.2)
                            st.rerun()
                        except Exception as e:
                            st.error(f"บันทึกรหัสผ่านไม่สำเร็จ ({type(e).__name__})")

            st.divider()
            st.markdown("### ⚠️ ล้างผลจับฉลาก (โซนอันตราย)")
            st.warning("การล้างผล ระบบจะเก็บผลปัจจุบันไปไว้ในแท็บ Backup อัตโนมัติ (และสถานะการเข้าดูรวมถึง Device Token จะถูกลบไปด้วย)")
            reset_pwd = st.text_input("กรอกรหัสผ่าน Admin เพื่อยืนยัน", type="password", key="reset_confirm_pwd")
            if st.button("🗑️ ยืนยันการล้างผล", type="primary"):
                if not verify_admin_auth(reset_pwd, cfg):
                    st.error("รหัสผ่านไม่ถูกต้อง")
                else:
                    try:
                        # 1. สร้าง Backup ก่อนเสมอ — หาก Backup ล้มเหลว ห้ามล้างผลเด็ดขาด
                        backup_sheet_name = f"Backup_{get_bkk_time().strftime('%d%b_%H%M')}"
                        sh = _get_gspread_spreadsheet()
                        if any(w.title == backup_sheet_name for w in sh.worksheets()):
                            backup_sheet_name = f"Backup_{get_bkk_time().strftime('%d%b_%H%M%S')}"
                        write_worksheet_df(
                            backup_sheet_name,
                            df_result_raw[RESULT_COLUMNS] if not df_result_raw.empty else pd.DataFrame(columns=RESULT_COLUMNS),
                        )

                        # 2. ล้างแท็บผลจับฉลาก (รีเซต Viewed_At และ Device_Token)
                        write_worksheet_df(RESULT_SHEET, pd.DataFrame(columns=RESULT_COLUMNS))
                        _set_monito_camouflage(hide=False)

                        st.cache_data.clear()
                        clear_player_state()
                        write_log(f"Results cleared and backed up to {backup_sheet_name}.")
                        st.success(f"ล้างผลและสถานะการเข้าดูสำเร็จ (สร้าง Backup ไว้ที่แท็บ {backup_sheet_name})")
                        time.sleep(1.5)
                        st.rerun()
                    except Exception as e:
                        st.error(f"ล้างผลไม่สำเร็จ (ข้อมูลเดิมยังไม่ถูกลบหาก Backup ล้มเหลว): {type(e).__name__}")
