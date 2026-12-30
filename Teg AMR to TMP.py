"""Input data ke Google Sheet: buat/isi sheet detail dari CSV/Excel dan update sheet 'Rekap'.

Usage:
    python "Teg AMR to TMP.py" <service_account_json> [input_file] [detail_sheet_name] [month_label]
"""
import os
import sys
import pandas as pd
import gspread
from gspread.utils import rowcol_to_a1

SPREADSHEET_ID = "1i2N_fEZMt0M6tg-p5xmVFjdID4QSMH23Qd0TBkrNLpw"
DEFAULT_SHEET_NAME = "Pel des 26"
DEFAULT_INPUT_PATH = "/media/data/roniwel/Dropbox/python/dil_nov_data.csv"
DEFAULT_MONTH_LABEL = "Desember 2026"


def clean_rows(df):
    rows = []
    for _, row in df.iterrows():
        rows.append([None if pd.isna(v) else v for v in row])
    return rows


def load_dataframe(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".xlsx", ".xls"):
        return pd.read_excel(path)
    return pd.read_csv(path)


def find_target_col(month_row, header_row, data_row, month_label, default_col, block_width):
    # 1. Jika label bulan sudah ada di month_row, pakai kolom itu
    for idx, val in enumerate(month_row, start=1):
        if idx >= default_col and str(val).strip().lower() == month_label.strip().lower():
            return idx

    # 2. Cari blok tabel yang sudah ada tapi datanya masih kosong
    max_len = max(len(header_row), len(data_row), default_col)
    col = default_col
    while col <= max_len:
        has_header = any(
            str(header_row[c - 1]).strip() != ""
            for c in range(col, min(col + block_width, len(header_row) + 1))
        )
        has_data = any(
            str(data_row[c - 1]).strip() != ""
            for c in range(col, min(col + block_width, len(data_row) + 1))
        )
        if has_header and not has_data:
            return col
        if not has_header and not has_data:
            return col
        col += block_width

    # 3. Jika semua blok sudah terisi, sambung di kanan
    return col


def update_rekap(sh, df, month_label):
    ws = sh.worksheet("Rekap")
    all_vals = ws.get_all_values()
    row4 = all_vals[3] if len(all_vals) >= 4 else []
    row5 = all_vals[4] if len(all_vals) >= 5 else []
    row6 = all_vals[5] if len(all_vals) >= 6 else []
    row16 = all_vals[15] if len(all_vals) >= 16 else []
    row17 = all_vals[16] if len(all_vals) >= 17 else []
    row18 = all_vals[17] if len(all_vals) >= 18 else []

    t1_col = find_target_col(row4, row5, row6, month_label, default_col=3, block_width=6)
    t2_col = find_target_col(row16, row17, row18, month_label, default_col=3, block_width=9)

    needed_cols = max(t1_col + 5, t2_col + 8)
    if needed_cols > ws.col_count:
        ws.add_cols(needed_cols - ws.col_count)

    work = df.copy()
    work["UP3_NORM"] = (
        work["Site Name"]
        .astype(str)
        .str.strip()
        .str.replace("SUBULUS SALAM", "SUBULUSSALAM", regex=False)
    )
    up3_list = ["BANDA ACEH", "LHOKSEUMAWE", "LANGSA", "MEULABOH", "SUBULUSSALAM", "SIGLI"]

    t1_rows = []
    t2_rows = []
    for up3 in up3_list:
        sub = work[work["UP3_NORM"] == up3]
        tm = sub[sub["Power"] >= 200000]
        tr = sub[sub["Power"] < 200000]
        tm_teg = tm["Average Teg"].dropna()
        tr_teg = tr["Average Teg"].dropna()

        t1_rows.append([
            int(len(tm)),
            int((tm_teg >= 20000).sum()),
            int((tm_teg < 20000).sum()),
            int(len(tr)),
            int((tr_teg >= 225).sum()),
            int((tr_teg < 225).sum()),
        ])

        t2_rows.append([
            int(len(tm)),
            int(len(tr)),
            int((tm_teg > 20000).sum()),
            int(((tm_teg >= 19000) & (tm_teg <= 20000)).sum()),
            int(((tm_teg >= 18000) & (tm_teg < 19000)).sum()),
            int((tm_teg < 18000).sum()),
            int((tr_teg > 225).sum()),
            int(((tr_teg >= 200) & (tr_teg <= 225)).sum()),
            int((tr_teg < 200).sum()),
        ])

    t1_total = [sum(r[i] for r in t1_rows) for i in range(6)]
    t2_total = [sum(r[i] for r in t2_rows) for i in range(9)]

    t1_headers = [
        ["SEBARAN TEGANGAN LAYANAN PLG TM", "", "", "SEBARAN TEGANGAN LAYANAN PLG TR", "", ""],
        [month_label, "", "", month_label, "", ""],
        ["JUMLAH PLG AMR TM", "PLG TM >= 20KV", "PLG TM < 20 KV", "JUMLAH PLG AMR TR", "PLG TR >= 225V", "PLG TR < 225 V"],
    ]
    t2_headers = [
        ["JUMLAH PELANGGAN TM", "", "TEGANGAN TM \n(kV)", "", "", "", "TEGANGAN TR \n(V)", "", ""],
        [month_label, "", month_label, "", "", "", month_label, "", ""],
        ["TM", "TR", ">20 kV", "20-19 kV", "<19 -18kV", "<18kV", ">225", "200 -225", "<200"],
    ]

    t1_range = f"{rowcol_to_a1(3, t1_col)}:{rowcol_to_a1(12, t1_col + 5)}"
    t2_range = f"{rowcol_to_a1(15, t2_col)}:{rowcol_to_a1(24, t2_col + 8)}"

    ws.update(range_name=t1_range, values=t1_headers + t1_rows + [t1_total])
    ws.update(range_name=t2_range, values=t2_headers + t2_rows + [t2_total])
    print("Sheet 'Rekap' sudah diisi untuk '%s' (Tabel 1: %s, Tabel 2: %s)" % (month_label, t1_range, t2_range))


def update_rekap_tmp(sh, df, month_label):
    ws = sh.worksheet("Rekap TMP")
    all_vals = ws.get_all_values()
    if len(all_vals) < 8:
        return

    row5 = all_vals[4]
    row7 = all_vals[6] if len(all_vals) >= 7 else []
    row8 = all_vals[7] if len(all_vals) >= 8 else []
    # Cari kolom bulan yang cocok, blok kosong, atau kolom paling kanan mulai dari col M (13)
    target_col = find_target_col(row5, row7, row8, month_label, default_col=13, block_width=2)
    if target_col + 1 > ws.col_count:
        ws.add_cols(target_col + 1 - ws.col_count)

    # Bangun lookup Location Code -> (max_teg, min_teg) dari Voltage L1, L2, L3
    lookup = {}
    for _, r in df.iterrows():
        loc = str(r.get("Location Code", "")).strip()
        if not loc or loc == "nan":
            continue
        vals = []
        for col_name in ("Voltage L1", "Voltage L2", "Voltage L3"):
            v = r.get(col_name)
            if pd.notna(v):
                try:
                    vals.append(float(v))
                except (TypeError, ValueError):
                    pass
        if vals:
            lookup[loc] = (round(max(vals), 2), round(min(vals), 2))

    header_rows = [
        [month_label, ""],
        ["TEGANGAN TR (V)", ""],
        ["TERTINGGI", "TERENDAH"],
    ]
    data_rows = []
    matched = 0
    for r in all_vals[7:]:
        id_pel = str(r[11]).strip() if len(r) > 11 else ""
        if id_pel in lookup:
            hi, lo = lookup[id_pel]
            data_rows.append([hi, lo])
            matched += 1
        else:
            data_rows.append(["", ""])

    target_range = f"{rowcol_to_a1(5, target_col)}:{rowcol_to_a1(7 + len(data_rows), target_col + 1)}"
    ws.update(range_name=target_range, values=header_rows + data_rows)
    print("Sheet 'Rekap TMP' sudah diisi untuk '%s' (%s, %d/%d ID Pel cocok)" % (month_label, target_range, matched, len(data_rows)))


def main():
    if len(sys.argv) < 2:
        print('Usage: python "Teg AMR to TMP.py" <service_account_json> [input_file] [detail_sheet_name] [month_label]')
        sys.exit(1)

    sa_json = sys.argv[1]
    input_path = sys.argv[2] if len(sys.argv) >= 3 else DEFAULT_INPUT_PATH
    sheet_name = sys.argv[3] if len(sys.argv) >= 4 else DEFAULT_SHEET_NAME
    month_label = sys.argv[4] if len(sys.argv) >= 5 else DEFAULT_MONTH_LABEL

    from google.oauth2.service_account import Credentials
    import google.auth.transport.requests
    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive",
        "https://www.googleapis.com/auth/spreadsheets",
    ]
    creds = Credentials.from_service_account_file(sa_json, scopes=scope)
    auth_req = google.auth.transport.requests.Request()
    creds.refresh(auth_req)
    client = gspread.authorize(creds)
    sh = client.open_by_key(SPREADSHEET_ID)

    try:
        ws = sh.worksheet(sheet_name)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(title=sheet_name, rows=1, cols=50)

    df = load_dataframe(input_path)
    data = [list(df.columns)] + clean_rows(df)
    ws.clear()
    ws.update(range_name="A1", values=data)
    print("Sheet '%s' sudah diisi: %d baris x %d kolom" % (sheet_name, len(data), len(df.columns)))
    update_rekap(sh, df, month_label)
    update_rekap_tmp(sh, df, month_label)


if __name__ == "__main__":
    main()
