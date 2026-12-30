import io
import os
import pandas as pd
import streamlit as st
import gspread
from google.oauth2.service_account import Credentials

SPREADSHEET_ID = "1i2N_fEZMt0M6tg-p5xmVFjdID4QSMH23Qd0TBkrNLpw"
SA_JSON_PATH = "/home/roniwel/Dropbox/python/sukses.json"

USERS = {
    "admin": {"password": "admin123", "role": "ADMIN", "label": "Admin (Input, Analisa & Download)"},
    "user": {"password": "user123", "role": "USER", "label": "User (Analisa & Download)"},
    "pengguna": {"password": "", "role": "PENGGUNA", "label": "Pengguna (Lihat Saja)"},
}

UP3_LIST = ["BANDA ACEH", "LHOKSEUMAWE", "LANGSA", "MEULABOH", "SUBULUSSALAM", "SIGLI"]

st.set_page_config(
    page_title="MONTEGAMR - Monitoring Tegangan AMR",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Modern Dark Glassmorphism + Background Peta Aceh, Pulau Weh & Pulau Simeulue
CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', sans-serif;
}

.stApp {
    background: radial-gradient(circle at 15% 15%, #0f2942 0%, #071321 55%, #040b14 100%);
    color: #e2e8f0;
}

/* Subtle SVG Map Background: Aceh, Pulau Weh, Pulau Simeulue */
.aceh-bg {
    position: fixed;
    inset: 0;
    z-index: 0;
    pointer-events: none;
    opacity: 0.12;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1200 800'%3E%3Cg fill='none' stroke='%2338bdf8' stroke-width='2'%3E%3C!-- Pulau Weh --%3E%3Cpath d='M260,85 C272,78 286,84 282,96 C276,104 260,100 260,85 Z' fill='%230284c7' fill-opacity='0.35'/%3E%3Ctext x='292' y='95' fill='%237dd3fc' font-size='14' font-family='sans-serif'%3EPulau Weh%3C/text%3E%3C!-- Daratan Aceh --%3E%3Cpath d='M280,125 L360,135 L470,155 L580,210 L690,285 L780,380 L835,480 L800,540 L720,515 L630,455 L520,395 L415,340 L330,265 L270,185 Z' fill='%230ea5e9' fill-opacity='0.18'/%3E%3Ctext x='470' y='290' fill='%23bae6fd' font-size='28' font-weight='bold' font-family='sans-serif' letter-spacing='6'%3EACEH%3C/text%3E%3C!-- Pulau Simeulue --%3E%3Cpath d='M285,435 C305,425 340,450 355,485 C348,505 325,500 305,475 C288,458 278,442 285,435 Z' fill='%2338bdf8' fill-opacity='0.45'/%3E%3Ctext x='235' y='525' fill='%237dd3fc' font-size='15' font-weight='bold' font-family='sans-serif'%3EPulau Simeulue%3C/text%3E%3C/g%3E%3C/svg%3E");
    background-size: cover;
    background-position: center;
}

.hero-header {
    background: linear-gradient(135deg, rgba(14, 165, 233, 0.16), rgba(15, 23, 42, 0.85));
    border: 1px solid rgba(56, 189, 248, 0.28);
    border-radius: 18px;
    padding: 18px 24px;
    margin-bottom: 18px;
    backdrop-filter: blur(12px);
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 14px;
}

.brand-title {
    font-size: 1.75rem;
    font-weight: 800;
    letter-spacing: 1px;
    background: linear-gradient(90deg, #38bdf8, #facc15);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0;
}

.brand-sub {
    font-size: 0.88rem;
    color: #94a3b8;
    margin: 2px 0 0 0;
}

.logo-group {
    display: flex;
    align-items: center;
    gap: 12px;
}

.logo-pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 7px 14px;
    border-radius: 999px;
    font-weight: 700;
    font-size: 0.82rem;
    letter-spacing: 0.5px;
    border: 1px solid rgba(255,255,255,0.16);
}

.logo-pln {
    background: linear-gradient(135deg, #0284c7, #0369a1);
    color: #fef08a;
}

.logo-danantara {
    background: linear-gradient(135deg, #b91c1c, #7f1d1d);
    color: #ffffff;
}

.metric-card {
    background: rgba(15, 23, 42, 0.72);
    border: 1px solid rgba(56, 189, 248, 0.2);
    border-radius: 14px;
    padding: 14px 18px;
    backdrop-filter: blur(8px);
}
</style>
<div class="aceh-bg"></div>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

st.markdown(
    """
    <div class="hero-header">
        <div>
            <p class="brand-title">⚡ MONTEGAMR</p>
            <p class="brand-sub">Monitoring Tegangan AMR &bull; UID Aceh (Aceh, Pulau Weh &amp; Pulau Simeulue)</p>
        </div>
        <div class="logo-group">
            <span class="logo-pill logo-pln">⚡ PLN</span>
            <span class="logo-pill logo-danantara">🏛️ DANANTARA</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_gspread_client():
    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive",
        "https://www.googleapis.com/auth/spreadsheets",
    ]
    if "gcp_service_account" in st.secrets:
        creds = Credentials.from_service_account_info(dict(st.secrets["gcp_service_account"]), scopes=scope)
    else:
        creds = Credentials.from_service_account_file(SA_JSON_PATH, scopes=scope)
    return gspread.authorize(creds)


@st.cache_data(ttl=120)
def list_detail_sheets():
    sh = get_gspread_client().open_by_key(SPREADSHEET_ID)
    ignore = {"Rekap", "Rekap TMP", "Salinan dari teg pelanggan amr", "Input Data Instant", "dil amr"}
    return [w.title for w in sh.worksheets() if w.title not in ignore]


@st.cache_data(ttl=120)
def load_sheet_df(sheet_name):
    sh = get_gspread_client().open_by_key(SPREADSHEET_ID)
    ws = sh.worksheet(sheet_name)
    vals = ws.get_all_values()
    if len(vals) < 2:
        return pd.DataFrame()
    df = pd.DataFrame(vals[1:], columns=vals[0])
    for col in ("Power", "Voltage L1", "Voltage L2", "Voltage L3", "Konversi Teg L1", "Konversi Teg L2", "Konversi Teg L3", "Average Teg"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df["UP3_NORM"] = (
        df["Site Name"].astype(str).str.strip().str.replace("SUBULUS SALAM", "SUBULUSSALAM", regex=False)
    )
    return df


@st.cache_data(ttl=120)
def load_rekap_tmp():
    sh = get_gspread_client().open_by_key(SPREADSHEET_ID)
    ws = sh.worksheet("Rekap TMP")
    vals = ws.get_all_values()
    if len(vals) < 8:
        return pd.DataFrame()
    headers = vals[4]
    sub_headers = vals[6]
    cols = []
    for i, h in enumerate(headers):
        sh_val = sub_headers[i] if i < len(sub_headers) else ""
        cols.append(f"{h} ({sh_val})".strip() if sh_val else h.strip())
    return pd.DataFrame(vals[7:], columns=cols)


def build_rekap_tables(df):
    t1_rows, t2_rows = [], []
    for up3 in UP3_LIST:
        sub = df[df["UP3_NORM"] == up3]
        tm = sub[sub["Power"] >= 200000]
        tr = sub[sub["Power"] < 200000]
        tm_teg = tm["Average Teg"].dropna()
        tr_teg = tr["Average Teg"].dropna()
        t1_rows.append({
            "UP3": up3,
            "PLG AMR TM": int(len(tm)),
            "TM >= 20kV": int((tm_teg >= 20000).sum()),
            "TM < 20kV": int((tm_teg < 20000).sum()),
            "PLG AMR TR": int(len(tr)),
            "TR >= 225V": int((tr_teg >= 225).sum()),
            "TR < 225V": int((tr_teg < 225).sum()),
        })
        t2_rows.append({
            "UP3": up3,
            "TM": int(len(tm)),
            "TR": int(len(tr)),
            ">20 kV": int((tm_teg > 20000).sum()),
            "20-19 kV": int(((tm_teg >= 19000) & (tm_teg <= 20000)).sum()),
            "<19-18 kV": int(((tm_teg >= 18000) & (tm_teg < 19000)).sum()),
            "<18 kV": int((tm_teg < 18000).sum()),
            ">225 V": int((tr_teg > 225).sum()),
            "200-225 V": int(((tr_teg >= 200) & (tr_teg <= 225)).sum()),
            "<200 V": int((tr_teg < 200).sum()),
        })
    return pd.DataFrame(t1_rows), pd.DataFrame(t2_rows)


def filter_drilldown(df, up3, category):
    sub = df if up3 == "ACEH (SEMUA)" else df[df["UP3_NORM"] == up3]
    tm = sub[sub["Power"] >= 200000]
    tr = sub[sub["Power"] < 200000]
    mapping = {
        "PLG AMR TM": tm,
        "TM >= 20kV": tm[tm["Average Teg"] >= 20000],
        "TM < 20kV": tm[tm["Average Teg"] < 20000],
        "PLG AMR TR": tr,
        "TR >= 225V": tr[tr["Average Teg"] >= 225],
        "TR < 225V": tr[tr["Average Teg"] < 225],
        ">20 kV": tm[tm["Average Teg"] > 20000],
        "20-19 kV": tm[(tm["Average Teg"] >= 19000) & (tm["Average Teg"] <= 20000)],
        "<19-18 kV": tm[(tm["Average Teg"] >= 18000) & (tm["Average Teg"] < 19000)],
        "<18 kV": tm[tm["Average Teg"] < 18000],
        ">225 V": tr[tr["Average Teg"] > 225],
        "200-225 V": tr[(tr["Average Teg"] >= 200) & (tr["Average Teg"] <= 225)],
        "<200 V": tr[tr["Average Teg"] < 200],
    }
    return mapping.get(category, sub)


def to_excel_bytes(df):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False)
    return buf.getvalue()


# --- Sidebar Login ---
if "auth_user" not in st.session_state:
    st.session_state.auth_user = "pengguna"
    st.session_state.auth_role = "PENGGUNA"

with st.sidebar:
    st.markdown("### 🔐 Akses Pengguna")
    st.info(f"Aktif: **{st.session_state.auth_user}** (`{st.session_state.auth_role}`)")
    selected_user = st.selectbox("Pilih Akun", list(USERS.keys()), format_func=lambda k: USERS[k]["label"])
    pwd = st.text_input("Password (kosongkan untuk Pengguna)", type="password")
    if st.button("Masuk / Ganti Akun", use_container_width=True):
        if pwd == USERS[selected_user]["password"]:
            st.session_state.auth_user = selected_user
            st.session_state.auth_role = USERS[selected_user]["role"]
            st.success(f"Login sebagai {st.session_state.auth_role}")
            st.rerun()
        else:
            st.error("Password salah!")

role = st.session_state.auth_role

# --- Tabs ---
tabs = ["📊 Analisa Rekap & Drill-Down", "📋 Rekap TMP"]
if role == "ADMIN":
    tabs.append("⬆️ Input Data Excel / CSV")

active_tabs = st.tabs(tabs)

# --- Tab 1: Analisa Rekap & Drill-Down ---
with active_tabs[0]:
    sheets = list_detail_sheets()
    selected_sheet = st.selectbox("Pilih Sheet Data Pelanggan", sheets, index=len(sheets) - 1 if sheets else 0)
    if selected_sheet:
        df_detail = load_sheet_df(selected_sheet)
        if not df_detail.empty:
            t1_df, t2_df = build_rekap_tables(df_detail)
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Total Pelanggan", f"{len(df_detail):,}")
            c2.metric("Pelanggan TM", f"{int(t1_df['PLG AMR TM'].sum()):,}")
            c3.metric("Pelanggan TR", f"{int(t1_df['PLG AMR TR'].sum()):,}")
            c4.metric("UP3 Terpantau", f"{len(UP3_LIST)}")

            st.subheader("Tabel 1: Sebaran Tegangan Layanan PLG TM & TR")
            st.dataframe(t1_df, use_container_width=True, hide_index=True)

            st.subheader("Tabel 2: Rincian Rentang Tegangan TM (kV) & TR (V)")
            st.dataframe(t2_df, use_container_width=True, hide_index=True)

            st.markdown("---")
            st.subheader("🔍 Drill-Down Detail Pelanggan")
            col_a, col_b = st.columns(2)
            up3_pick = col_a.selectbox("Pilih UP3", ["ACEH (SEMUA)"] + UP3_LIST)
            cat_pick = col_b.selectbox(
                "Pilih Kategori Tegangan",
                ["TM < 20kV", "TM >= 20kV", "TR < 225V", "TR >= 225V", ">20 kV", "20-19 kV", "<19-18 kV", "<18 kV", ">225 V", "200-225 V", "<200 V", "PLG AMR TM", "PLG AMR TR"],
            )
            filtered = filter_drilldown(df_detail, up3_pick, cat_pick)
            st.caption(f"Menampilkan **{len(filtered):,}** pelanggan untuk **{up3_pick}** — kategori **{cat_pick}**")
            show_cols = [c for c in ["Site Name", "Location Code", "Location Name", "Meter No", "Power", "Voltage L1", "Voltage L2", "Voltage L3", "Average Teg"] if c in filtered.columns]
            st.dataframe(filtered[show_cols], use_container_width=True, hide_index=True)

            if role in ("ADMIN", "USER"):
                st.download_button(
                    "⬇️ Download Detail Pelanggan (Excel)",
                    data=to_excel_bytes(filtered[show_cols]),
                    file_name=f"MONTEGAMR_{up3_pick}_{cat_pick}.xlsx".replace(" ", "_"),
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )

# --- Tab 2: Rekap TMP ---
with active_tabs[1]:
    st.subheader("📋 Rekap TMP (Tegangan Tertinggi & Terendah)")
    df_tmp = load_rekap_tmp()
    if not df_tmp.empty:
        st.dataframe(df_tmp, use_container_width=True, hide_index=True)
        if role in ("ADMIN", "USER"):
            st.download_button(
                "⬇️ Download Rekap TMP (Excel)",
                data=to_excel_bytes(df_tmp),
                file_name="MONTEGAMR_Rekap_TMP.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

# --- Tab 3: Admin Upload ---
if role == "ADMIN":
    with active_tabs[2]:
        st.subheader("⬆️ Input File Excel / CSV Baru (Admin)")
        uploaded = st.file_uploader("Upload file (11 INSTANT & Detail berhasil EOB)", type=["xlsx", "xls", "csv"])
        new_sheet = st.text_input("Nama Sheet Detail Baru", value="Pel jan 27")
        new_month = st.text_input("Label Bulan di Rekap & Rekap TMP", value="Januari 2027")
        if uploaded and st.button("🚀 Proses & Upload ke Google Sheets", type="primary"):
            with st.spinner("Mengunggah dan memperbarui Rekap..."):
                tmp_path = os.path.join("/tmp", uploaded.name)
                with open(tmp_path, "wb") as f:
                    f.write(uploaded.getbuffer())
                import importlib.util
                spec = importlib.util.spec_from_file_location("teg_amr", "/home/roniwel/Dropbox/python/Teg AMR to TMP.py")
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                sh = get_gspread_client().open_by_key(SPREADSHEET_ID)
                df_in = mod.load_dataframe(tmp_path)
                try:
                    ws = sh.worksheet(new_sheet)
                except gspread.WorksheetNotFound:
                    ws = sh.add_worksheet(title=new_sheet, rows=1, cols=50)
                ws.clear()
                ws.update(range_name="A1", values=[list(df_in.columns)] + mod.clean_rows(df_in))
                mod.update_rekap(sh, df_in, new_month)
                mod.update_rekap_tmp(sh, df_in, new_month)
                st.cache_data.clear()
                st.success(f"Selesai! Sheet '{new_sheet}', 'Rekap', dan 'Rekap TMP' untuk '{new_month}' sudah diperbarui.")
