import json
import gspread
import pandas as pd
import streamlit as st
from google.oauth2.service_account import Credentials

st.set_page_config(page_title="Test Connection (Read-Only)", layout="wide")
st.title("🧪 ระบบทดสอบการเชื่อมต่อ Google Sheets (Read-Only)")

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

try:
    SPREADSHEET_URL = str(st.secrets["app"]["spreadsheet_url"]).strip()
    st.info(f"🔗 **URL ที่อ่านได้จาก Secrets:** `{SPREADSHEET_URL}`")
except Exception:
    st.error("❌ ไม่พบ URL ใน Streamlit Secrets กรุณาตั้งค่า `[app]` และ `spreadsheet_url`")
    st.stop()


def _get_spreadsheet():
    raw = None
    if "connections" in st.secrets and "gsheets" in st.secrets["connections"]:
        raw = st.secrets["connections"]["gsheets"]
    elif "gcp_service_account" in st.secrets:
        raw = st.secrets["gcp_service_account"]
    elif "service_account" in st.secrets:
        raw = st.secrets["service_account"]
    info = json.loads(raw) if isinstance(raw, str) else {k: v for k, v in dict(raw).items() if k != "spreadsheet"}
    if "private_key" in info:
        info["private_key"] = str(info["private_key"]).replace("\\n", "\n")
    creds = Credentials.from_service_account_info(info, scopes=SCOPES)
    return gspread.authorize(creds).open_by_url(SPREADSHEET_URL)


if st.button("🚀 เริ่มการทดสอบแบบ Read-Only"):
    try:
        sh = _get_spreadsheet()
        titles = [w.title for w in sh.worksheets()]
        st.success(f"✅ เชื่อมต่อสำเร็จ! พบแท็บ: {', '.join(titles)}")

        ws_master = sh.worksheet("รายชื่อ")
        rows = ws_master.get_all_values()
        if rows:
            df = pd.DataFrame(rows[1:], columns=rows[0])
            st.success(f"✅ อ่านแท็บ 'รายชื่อ' สำเร็จ ({len(df)} แถว)")
            st.dataframe(df.head(3))
    except Exception as e:
        st.error(f"🚨 เชื่อมต่อล้มเหลว: `{type(e).__name__}: {e}`")
