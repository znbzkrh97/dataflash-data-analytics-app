import streamlit as st
import numpy as np
import pandas as pd
import os
import io
import csv
from io import StringIO
import plotly.express as px

st.set_page_config(page_title="DataFlash", layout="wide", page_icon="⚡")

# -----------------------------------------
# THEME DETECTION & COLOUR PALETTE
# -----------------------------------------
theme = st.get_option("theme.base")
is_dark = theme == "dark"

C_BG2      = "#1e293b" if is_dark else "#f8fafc"
C_BORDER   = "#334155" if is_dark else "#e2e8f0"
C_TEXT     = "#f1f5f9" if is_dark else "#1e293b"
C_TEXT2    = "#94a3b8" if is_dark else "#475569"
C_ACCENT   = "#3b82f6"
C_SIDEBAR  = "#0f172a" if is_dark else "#f8fafc"
C_SB_BORD  = "#1e293b" if is_dark else "#e2e8f0"

# -----------------------------------------
# GLOBAL CSS
# -----------------------------------------
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}}

.main .block-container {{
    padding-top: 1.5rem;
    padding-bottom: 3rem;
    max-width: 1100px;
}}

/* Sidebar — no background override; let Streamlit theme it natively */
section[data-testid="stSidebar"] {{
    border-right: 1px solid {C_BORDER};
}}

/* Tabs — clean underline, no boxes */
div[data-baseweb="tab-list"] {{
    gap: 0 !important;
    border-bottom: 2px solid {C_BORDER};
    background: transparent !important;
}}

button[data-baseweb="tab"] {{
    background: transparent !important;
    border: none !important;
    border-radius: 0 !important;
    border-bottom: 3px solid transparent !important;
    color: {C_TEXT2} !important;
    font-weight: 500 !important;
    padding: 10px 22px !important;
    margin-bottom: -2px;
    font-size: 0.9rem !important;
    transform: none !important;
    box-shadow: none !important;
    transition: color 0.15s ease !important;
}}

button[data-baseweb="tab"]:hover {{
    color: {C_ACCENT} !important;
    background: transparent !important;
    transform: none !important;
    box-shadow: none !important;
}}

button[aria-selected="true"] {{
    color: {C_ACCENT} !important;
    border-bottom: 3px solid {C_ACCENT} !important;
    background: transparent !important;
    transform: none !important;
    box-shadow: none !important;
}}

/* Metric cards */
[data-testid="metric-container"] {{
    background: {C_BG2};
    border: 1px solid {C_BORDER};
    border-radius: 12px;
    padding: 1rem 1.25rem;
}}

/* Expanders */
div[data-testid="stExpander"] {{
    border: 1px solid {C_BORDER} !important;
    border-radius: 10px !important;
    background-color: {C_BG2} !important;
    margin-bottom: 0.5rem;
}}

/* Buttons */
.stButton > button {{
    border-radius: 8px !important;
    font-weight: 500 !important;
    font-size: 0.875rem !important;
    transition: box-shadow 0.2s ease !important;
}}

.stButton > button:hover {{
    box-shadow: 0 2px 8px rgba(0,0,0,0.15) !important;
}}

/* Alerts */
div[data-testid="stAlert"] {{
    border-radius: 8px !important;
}}

hr {{
    border-color: {C_BORDER};
}}
</style>
""", unsafe_allow_html=True)

# App header
st.markdown(f"""
<div style="padding:1.5rem 0 0.5rem 0; border-bottom:1px solid {C_BORDER}; margin-bottom:1.75rem;">
    <span style="font-size:1.6rem; font-weight:700; color:inherit; letter-spacing:-0.3px;">⚡ DataFlash</span>
    <p style="color:{C_TEXT2}; margin:0.3rem 0 1rem 0; font-size:0.93rem;">
        Simplifies data cleaning and visualization, especially for users without strong technical background.
    </p>
</div>
""", unsafe_allow_html=True)

# -----------------------------------------
# SESSION STATE
# -----------------------------------------
if "cleaned_df" not in st.session_state:
    st.session_state.cleaned_df = None

if "cleaning_done" not in st.session_state:
    st.session_state.cleaning_done = False

if "undo_stack" not in st.session_state:
    st.session_state.undo_stack = []

if "change_log" not in st.session_state:
    st.session_state.change_log = []

if "original_df" not in st.session_state:
    st.session_state.original_df = None

if "uploaded_file_key" not in st.session_state:
    st.session_state.uploaded_file_key = None

if "cleaning_stage" not in st.session_state:
    st.session_state.cleaning_stage = 1

if "main_tab" not in st.session_state:
    st.session_state.main_tab = "Data Cleaning"

if "nav_to" not in st.session_state:
    st.session_state.nav_to = None

# -----------------------------------------
# FILE PARSING FUNCTIONS
# -----------------------------------------
def normalize_wrapped_csv_text(text):
    fixed_lines = []
    for line in text.splitlines():
        if not line.strip():
            continue
        cleaned = line.strip()
        if len(cleaned) >= 2 and cleaned.startswith('"') and cleaned.endswith('"'):
            cleaned = cleaned[1:-1]
        cleaned = cleaned.replace('""', '"')
        fixed_lines.append(cleaned)
    return "\n".join(fixed_lines)

def detect_separator(first_line):
    sep_counts = {
        ";": first_line.count(";"),
        ",": first_line.count(","),
        "\t": first_line.count("\t"),
        "|": first_line.count("|")
    }
    sep = max(sep_counts, key=sep_counts.get)
    if sep_counts[sep] == 0:
        return None
    return sep

def get_first_line(text):
    for line in text.splitlines():
        if line.strip():
            return line.strip()
    return ""

def load_csv_txt_file(uploaded_file):
    raw_bytes = uploaded_file.getvalue()
    encodings = ["utf-8-sig", "utf-8", "latin-1", "cp1252"]

    for enc in encodings:
        try:
            text = raw_bytes.decode(enc)
        except:
            continue

        first_line_original = get_first_line(text)
        sep = detect_separator(first_line_original)

        if sep:
            try:
                df = pd.read_csv(StringIO(text), sep=sep, engine="python", skipinitialspace=True, on_bad_lines="skip")
                if df.shape[1] > 1:
                    return df, sep, enc, first_line_original
            except:
                pass

        normalized_text = normalize_wrapped_csv_text(text)
        first_line_fixed = get_first_line(normalized_text)
        sep = detect_separator(first_line_fixed)

        if sep:
            try:
                df = pd.read_csv(StringIO(normalized_text), sep=sep, engine="python", skipinitialspace=True, on_bad_lines="skip")
                if df.shape[1] > 1:
                    return df, sep, enc, first_line_fixed
            except:
                pass

    raise ValueError("Unable to parse CSV/TXT file")


# -----------------------------------------
# UPLOAD HANDLER
# -----------------------------------------
def upload_and_load_file():
    uploaded_file = st.file_uploader(
        "Upload your file (CSV or Excel)",
        type=["csv", "txt", "xlsx", "xls", "xlsm", "xlsb"]
    )

    if uploaded_file is None:
        return None, None

    try:
        file_name = uploaded_file.name.lower()

        if file_name.endswith((".xlsx", ".xls", ".xlsm", ".xlsb")):
            df = pd.read_excel(uploaded_file, engine="openpyxl")
            st.success("Excel file loaded successfully")
        else:
            df, sep, enc, first_line = load_csv_txt_file(uploaded_file)
            st.success(f"File loaded — separator: `{sep}` — encoding: `{enc}`")

        df = df.apply(lambda col: pd.to_numeric(col, errors='coerce').fillna(col) if col.dtype == 'object' else col)
        return df, uploaded_file

    except Exception as e:
        st.error("Unable to read this file. Please check the format and try again.")
        st.exception(e)
        return None, None


# -----------------------------------------
# SNAPSHOT HELPER
# -----------------------------------------
def save_snapshot(label):
    from datetime import datetime
    st.session_state.undo_stack.append({
        "label": label,
        "df": st.session_state.cleaned_df.copy()
    })
    if len(st.session_state.undo_stack) > 5:
        st.session_state.undo_stack.pop(0)
    ts = datetime.now().strftime("%H:%M:%S")
    st.session_state.change_log.append(f"[{ts}]  {label}")


# -----------------------------------------
# STEP INDICATOR HELPER
# -----------------------------------------
def step_indicator(stage):
    steps = ["Review Data", "Clean Data", "Download"]
    parts = []
    for i, name in enumerate(steps, 1):
        done   = i < stage
        active = i == stage
        dot_bg = C_ACCENT if (done or active) else C_BORDER
        dot_fg = "white"  if (done or active) else C_TEXT2
        dot_lbl = "✓" if done else str(i)
        dot = (f'<span style="background:{dot_bg};color:{dot_fg};border-radius:50%;'
               f'width:24px;height:24px;display:inline-flex;align-items:center;'
               f'justify-content:center;font-size:0.75rem;font-weight:700;'
               f'margin-right:6px;">{dot_lbl}</span>')
        color  = C_ACCENT if (done or active) else C_TEXT2
        weight = "600" if active else "500"
        parts.append(
            f'<span style="display:inline-flex;align-items:center;color:{color};'
            f'font-weight:{weight};font-size:0.85rem;">{dot}{name}</span>'
        )
        if i < 3:
            parts.append(f'<span style="color:{C_TEXT2};margin:0 14px;font-size:0.8rem;">→</span>')

    st.markdown(
        f'<div style="display:flex;align-items:center;padding:0.75rem 1.25rem;'
        f'background:{C_BG2};border:1px solid {C_BORDER};border-radius:10px;'
        f'margin-bottom:1.75rem;">{"".join(parts)}</div>',
        unsafe_allow_html=True
    )


# -----------------------------------------
# SIDEBAR NAVIGATION
# -----------------------------------------
st.sidebar.markdown(f"""
<div style="padding:0.5rem 0 1.25rem 0; border-bottom:1px solid {C_SB_BORD}; margin-bottom:1rem;">
    <span style="font-size:1.1rem; font-weight:700; color:inherit;">⚡ DataFlash</span>
</div>
""", unsafe_allow_html=True)

page = st.sidebar.radio("Navigate to", ["PROJECT INFO", "DATA ANALYTICS"])


# -----------------------------------------
# PAGE 1 — PROJECT INFO
# -----------------------------------------
if page == "PROJECT INFO":
    st.markdown(f"""
<style>
.pi-label {{
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: {C_TEXT2};
    margin-bottom: 0.5rem;
}}
.pi-text {{
    font-size: 0.93rem;
    line-height: 1.75;
    color: inherit;
}}
.pi-divider {{
    border: none;
    border-top: 1px solid {C_BORDER};
    margin: 1.75rem 0;
}}
.pi-social-btn {{
    display: inline-flex;
    align-items: center;
    padding: 0.4rem 1.1rem;
    border: 1px solid {C_BORDER};
    border-radius: 6px;
    color: inherit !important;
    text-decoration: none !important;
    font-size: 0.85rem;
    font-weight: 500;
    margin-right: 0.6rem;
}}
.pi-social-btn:hover {{
    border-color: {C_ACCENT};
    color: {C_ACCENT} !important;
}}
.pi-pill {{
    display: inline-block;
    padding: 0.28rem 0.85rem;
    background: {C_BG2};
    border: 1px solid {C_BORDER};
    border-radius: 20px;
    font-size: 0.82rem;
    color: {C_TEXT};
    margin: 0.2rem 0.25rem 0.2rem 0;
    font-weight: 500;
}}
</style>

<!-- Developer -->
<div>
    <div class="pi-label">Developer</div>
    <div style="font-size:1.25rem; font-weight:700; color:inherit; margin-bottom:0.3rem;">
        Zainab Zakirah Binti Abdul Halim
    </div>
    <div style="margin-top:0.9rem;">
        <a class="pi-social-btn" href="https://www.linkedin.com/in/zainab-zakirah/" target="_blank">LinkedIn</a>
        <a class="pi-social-btn" href="https://github.com/znbzkrh97" target="_blank">GitHub</a>
    </div>
</div>

<hr class="pi-divider">

<!-- About -->
<div>
    <div class="pi-label">About DataFlash</div>
    <div class="pi-text">
        DataFlash is a web app that lets you upload a CSV or Excel file and clean it without writing any code.
        You can remove missing values, fill them in, drop duplicates, rename columns, and change data types.
        Every change is tracked so you can undo it or reset to the original at any time.
        Once your data is ready, you can build charts to spot patterns and compare columns.
    </div>
</div>

<hr class="pi-divider">

<!-- Tech Stack -->
<div>
    <div class="pi-label">Built with</div>
    <span class="pi-pill">Python</span>
    <span class="pi-pill">Streamlit</span>
    <span class="pi-pill">Pandas</span>
    <span class="pi-pill">NumPy</span>
    <span class="pi-pill">Plotly</span>
    <span class="pi-pill">openpyxl</span>
</div>
""", unsafe_allow_html=True)


# -----------------------------------------
# PAGE 2 — DATA ANALYTICS
# -----------------------------------------
elif page == "DATA ANALYTICS":

    df, uploaded_file = upload_and_load_file()

    if df is None:
        st.markdown(f"""
        <div style="text-align:center; padding:3rem 1rem; color:{C_TEXT2};">
            <div style="font-size:2.5rem; margin-bottom:1rem;">📂</div>
            <div style="font-size:1.1rem; font-weight:500; color:{C_TEXT};">Upload a file to get started</div>
            <div style="font-size:0.9rem; margin-top:0.5rem;">Supports CSV, TXT, and Excel files</div>
        </div>
        """, unsafe_allow_html=True)
        st.stop()

    # Reset everything when a new file is uploaded
    file_key = f"{uploaded_file.name}_{uploaded_file.size}"
    if file_key != st.session_state.uploaded_file_key:
        st.session_state.cleaned_df = df.copy()
        st.session_state.original_df = df.copy()
        st.session_state.undo_stack = []
        st.session_state.change_log = []
        st.session_state.cleaning_done = False
        st.session_state.cleaning_stage = 1
        st.session_state.main_tab = "Data Cleaning"
        st.session_state.uploaded_file_key = file_key

    cleaned_df = st.session_state.cleaned_df

    # Apply any programmatic navigation before the widget is instantiated
    if st.session_state.nav_to:
        st.session_state.main_tab = st.session_state.nav_to
        st.session_state.nav_to = None

    main_tab = st.radio(
        "section",
        ["Data Cleaning", "Data Visualization"],
        horizontal=True,
        label_visibility="collapsed",
        key="main_tab"
    )
    st.markdown(f'<hr style="border:none;border-top:2px solid {C_BORDER};margin:-0.5rem 0 1.5rem 0;">', unsafe_allow_html=True)

    # =========================================================
    # DATA CLEANING (STAGED)
    # =========================================================
    if main_tab == "Data Cleaning":

        stage = st.session_state.cleaning_stage
        step_indicator(stage)

        # ── Stage 1: Review Data ──────────────────────────────
        if stage == 1:

            st.subheader("Your Data at a Glance")

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Rows", cleaned_df.shape[0])
            m2.metric("Columns", cleaned_df.shape[1])
            m3.metric("Missing Values", int(cleaned_df.isnull().sum().sum()))
            m4.metric("Duplicate Rows", int(cleaned_df.duplicated().sum()))

            st.markdown("")
            st.markdown("**Preview** — first 10 rows")
            st.dataframe(cleaned_df.head(10), use_container_width=True)

            st.markdown("")
            st.markdown("**Column Summary**")
            summary = pd.DataFrame({
                "Type": cleaned_df.dtypes.values,
                "Missing": cleaned_df.isnull().sum().values,
                "Unique Values": cleaned_df.nunique().values
            }, index=cleaned_df.columns)
            st.dataframe(summary, use_container_width=True)

            st.markdown("")
            col_a, col_b = st.columns([1, 5])
            with col_a:
                if st.button("Start Cleaning →", type="primary", key="to_stage2"):
                    st.session_state.cleaning_stage = 2
                    st.rerun()
            with col_b:
                if st.button("Skip to Visualization →", key="skip_to_viz"):
                    st.session_state.nav_to = "Data Visualization"
                    st.rerun()

        # ── Stage 2: Clean Data ───────────────────────────────
        elif stage == 2:

            cleaned_df = st.session_state.cleaned_df

            m1, m2, m3 = st.columns(3)
            m1.metric("Rows", cleaned_df.shape[0])
            m2.metric("Columns", cleaned_df.shape[1])
            m3.metric("Missing Values", int(cleaned_df.isnull().sum().sum()))

            st.markdown("")

            with st.expander("Change History", expanded=False):
                if not st.session_state.change_log:
                    st.caption("No changes made yet.")
                else:
                    for entry in reversed(st.session_state.change_log):
                        st.write(f"✓ {entry}")
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("Undo Last Change",
                                 disabled=len(st.session_state.undo_stack) == 0,
                                 key="undo_btn"):
                        last = st.session_state.undo_stack.pop()
                        st.session_state.cleaned_df = last["df"]
                        if st.session_state.change_log:
                            st.session_state.change_log.pop()
                        st.rerun()
                with c2:
                    if st.button("Reset to Original",
                                 disabled=len(st.session_state.change_log) == 0,
                                 key="reset_btn"):
                        st.session_state.cleaned_df = st.session_state.original_df.copy()
                        st.session_state.undo_stack = []
                        st.session_state.change_log = []
                        st.rerun()

            st.markdown("")

            tab1_c, tab2_c, tab3_c, tab4_c, tab5_c = st.tabs([
                "Remove Missing Values",
                "Handle Missing Values",
                "Remove Duplicate Rows",
                "Rename Columns",
                "Convert Data Types"
            ])

            with tab1_c:
                st.markdown("""
- Best used when missing values are scattered randomly and affect less than 5% of rows in a column.
- If a column is more than 20 to 30% empty, filling the values is a safer option than removing rows.
""")
                use_all = st.checkbox("All Columns", key="rmv_use_all")
                select_col = st.multiselect("Select columns", cleaned_df.columns, key="rmv_cols") if not use_all else None
                if st.button("Apply", key="apply_rmv"):
                    if not use_all and not select_col:
                        st.warning("No columns selected.")
                    else:
                        target = "all columns" if use_all else select_col
                        save_snapshot(f"Removed missing values — {target}")
                        cleaned_df = cleaned_df.dropna() if use_all else cleaned_df.dropna(subset=select_col)
                        st.session_state.cleaned_df = cleaned_df
                        st.session_state.cleaning_done = True
                        st.success(f"Done. Missing values removed from {target}")

            with tab2_c:
                st.markdown("""
- **Fill with values**: use when you know what the value should be, like 0 or Unknown.
- **Forward Fill**: best for time series data, copies the last known value forward.
- **Backward Fill**: similar to forward fill, but uses the next available value instead.
- **Interpolate**: best for gradual numeric changes like temperatures or prices.
""")
                method = st.selectbox("Method", ["Fill with values", "Interpolate", "Forward Fill", "Backward Fill"], key="hmv_method")
                use_all = st.checkbox("All Columns", key="hmv_use_all")
                if not use_all:
                    select_col = st.multiselect("Select Columns", cleaned_df.columns, key="hmv_cols")
                else:
                    select_col = list(cleaned_df.columns)
                if method == "Fill with values":
                    fill_value = st.text_input("Value to fill with", key="fill_val")
                if st.button("Apply", key="apply_hmv"):
                    if not use_all and not select_col:
                        st.warning("No columns selected.")
                    else:
                        cols = select_col if select_col else list(cleaned_df.columns)
                        target = "all columns" if use_all else cols
                        save_snapshot(f"{method} — {target}")
                        if method == "Fill with values":
                            cleaned_df[cols] = cleaned_df[cols].fillna(fill_value)
                        elif method == "Interpolate":
                            cleaned_df[cols] = cleaned_df[cols].interpolate()
                        elif method == "Forward Fill":
                            cleaned_df[cols] = cleaned_df[cols].ffill()
                        elif method == "Backward Fill":
                            cleaned_df[cols] = cleaned_df[cols].bfill()
                        st.session_state.cleaned_df = cleaned_df
                        st.session_state.cleaning_done = True
                        st.success(f"Done. {method} applied to {target}")

            with tab3_c:
                st.markdown("""
- Duplicates often appear when data is pulled from multiple sources or imported more than once.
- Safe to remove when rows are completely identical across every column.
""")
                n_dupes = cleaned_df.duplicated().sum()
                st.metric("Duplicate rows found", n_dupes)
                if st.button("Remove Duplicates", key="apply_dup"):
                    if n_dupes == 0:
                        st.info("No duplicate rows to remove.")
                    else:
                        save_snapshot(f"Removed {n_dupes} duplicate rows")
                        cleaned_df = cleaned_df.drop_duplicates()
                        st.session_state.cleaned_df = cleaned_df
                        st.session_state.cleaning_done = True
                        st.success(f"Done. {n_dupes} duplicate rows removed.")

            with tab4_c:
                st.markdown("""
- Rename columns to make them easier to read and understand.
- Avoid spaces and special characters. Use underscores instead, for example change Sales Amount to sales_amount.
""")
                col_to_rename = st.selectbox("Column to rename", cleaned_df.columns, key="ren_col")
                new_name = st.text_input("New name", key="ren_name")
                if st.button("Rename", key="apply_ren"):
                    if not new_name.strip():
                        st.warning("Please enter a new column name.")
                    elif new_name.strip() in cleaned_df.columns:
                        st.warning(f"'{new_name.strip()}' already exists.")
                    else:
                        save_snapshot(f"Renamed '{col_to_rename}' to '{new_name.strip()}'")
                        cleaned_df = cleaned_df.rename(columns={col_to_rename: new_name.strip()})
                        st.session_state.cleaned_df = cleaned_df
                        st.success(f"Done. '{col_to_rename}' renamed to '{new_name.strip()}'")

            with tab5_c:
                st.markdown("""
- **String**: IDs, codes, or labels that are not used in calculations.
- **Int**: Whole numbers. Decimals will be dropped.
- **Float**: Numbers with decimal precision, like prices or measurements.
- **Datetime**: Required for any date or time column before making time-based charts.
""")
                col_to_convert = st.selectbox("Column to convert", cleaned_df.columns, key="conv_col")
                target_type = st.selectbox("Convert to", ["string", "int", "float", "datetime"], key="conv_type")
                if st.button("Convert", key="apply_conv"):
                    try:
                        save_snapshot(f"Converted '{col_to_convert}' to {target_type}")
                        if target_type == "string":
                            cleaned_df[col_to_convert] = cleaned_df[col_to_convert].astype(str)
                        elif target_type == "int":
                            cleaned_df[col_to_convert] = pd.to_numeric(cleaned_df[col_to_convert], errors="coerce").astype("Int64")
                        elif target_type == "float":
                            cleaned_df[col_to_convert] = pd.to_numeric(cleaned_df[col_to_convert], errors="coerce")
                        elif target_type == "datetime":
                            cleaned_df[col_to_convert] = pd.to_datetime(cleaned_df[col_to_convert], errors="coerce")
                        st.session_state.cleaned_df = cleaned_df
                        st.success(f"Done. '{col_to_convert}' converted to {target_type}")
                    except Exception as e:
                        st.session_state.undo_stack.pop()
                        st.session_state.change_log.pop()
                        st.error(f"Conversion failed: {e}")

            st.markdown("")
            with st.expander("View current data"):
                st.dataframe(st.session_state.cleaned_df.head(10), use_container_width=True)

            st.markdown("")
            col_back, _, col_next = st.columns([1, 4, 1])
            with col_back:
                if st.button("← Back", key="back_to_1"):
                    st.session_state.cleaning_stage = 1
                    st.rerun()
            with col_next:
                if st.button("Download →", type="primary", key="to_stage3"):
                    st.session_state.cleaning_stage = 3
                    st.rerun()

        # ── Stage 3: Download ─────────────────────────────────
        elif stage == 3:

            final_df = st.session_state.cleaned_df

            st.subheader("Download Your Data")

            m1, m2, m3 = st.columns(3)
            m1.metric("Final Rows", final_df.shape[0])
            m2.metric("Final Columns", final_df.shape[1])
            m3.metric("Missing Values Left", int(final_df.isnull().sum().sum()))

            st.markdown("")

            if st.session_state.change_log:
                st.markdown("**Changes applied:**")
                for entry in st.session_state.change_log:
                    st.caption(f"✓ {entry}")
                st.markdown("")
            else:
                st.info("No cleaning was applied. You can still download the original data.")

            org_name = os.path.splitext(uploaded_file.name)[0]
            file_format = st.radio("File format", ["CSV", "Excel"], horizontal=True, key="dl_format")

            if file_format == "CSV":
                file_data = final_df.to_csv(index=False).encode("utf-8")
                file_name = f"{org_name}_cleaned.csv"
                mime_type = "text/csv"
            else:
                buffer = io.BytesIO()
                with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
                    final_df.to_excel(writer, index=False)
                file_data = buffer.getvalue()
                file_name = f"{org_name}_cleaned.xlsx"
                mime_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

            st.download_button(
                "Download File",
                data=file_data,
                file_name=file_name,
                mime=mime_type,
                type="primary"
            )

            st.markdown("")
            if st.button("← Back to Cleaning", key="back_to_2"):
                st.session_state.cleaning_stage = 2
                st.rerun()

    # =========================================================
    # DATA VISUALIZATION
    # =========================================================
    elif main_tab == "Data Visualization":

        df = st.session_state.cleaned_df
        num_cols = df.select_dtypes(include=np.number).columns.tolist()
        cat_cols = df.select_dtypes(exclude=np.number).columns.tolist()

        st.subheader("Quick Overview")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Rows", df.shape[0])
        m2.metric("Columns", df.shape[1])
        m3.metric("Numeric Columns", len(num_cols))
        m4.metric("Missing Values", int(df.isnull().sum().sum()))
        st.dataframe(df.describe(include="all").T, use_container_width=True)

        st.divider()

        st.subheader("Build Your Chart")

        st.markdown(f"""
<div style="background:{C_BG2}; border:1px solid {C_BORDER}; border-radius:10px; padding:1rem 1.25rem; margin-bottom:1rem;">
    <div style="font-size:0.72rem; font-weight:700; letter-spacing:0.08em; text-transform:uppercase; color:{C_TEXT2}; margin-bottom:0.6rem;">Chart Guide</div>
    <ul style="margin:0; padding-left:1.2rem; font-size:0.88rem; line-height:1.9; color:{C_TEXT};">
        <li><b>Bar</b>: Compare values across categories. Example: sales by region, headcount by department.</li>
        <li><b>Line</b>: Show how something changes over time. X axis should be a date or sequence.</li>
        <li><b>Scatter</b>: Look for a relationship between two numeric columns. Each dot is one row.</li>
        <li><b>Box</b>: Compare distributions across groups, including the median and outliers.</li>
        <li><b>Pie</b>: Show share of a total. Use only with fewer than 6 categories.</li>
    </ul>
</div>
""", unsafe_allow_html=True)

        chart_type = st.selectbox("Chart Type", ["Bar", "Line", "Scatter", "Box", "Pie"], key="chart_type")

        cx, cy, cz = st.columns(3)
        with cx:
            x = st.selectbox("X Axis", df.columns, key="viz_x")
        with cy:
            y = st.selectbox("Y Axis", df.columns,
                             index=1 if len(df.columns) > 1 else 0, key="viz_y")
        with cz:
            color = st.selectbox("Color / Group by (optional)", ["None"] + list(df.columns), key="viz_color")
        color_col = None if color == "None" else color

        if chart_type == "Bar":
            fig = px.bar(df, x=x, y=y, color=color_col, title=f"{y} by {x}")
        elif chart_type == "Line":
            fig = px.line(df, x=x, y=y, color=color_col, title=f"{y} over {x}")
        elif chart_type == "Scatter":
            fig = px.scatter(df, x=x, y=y, color=color_col, title=f"{x} vs {y}")
        elif chart_type == "Box":
            fig = px.box(df, x=x, y=y, color=color_col, title=f"{y} by {x}")
        elif chart_type == "Pie":
            fig = px.pie(df, names=x, values=y, title=f"{y} by {x}")

        st.plotly_chart(fig, use_container_width=True)
