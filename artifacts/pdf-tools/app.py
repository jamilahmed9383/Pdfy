"""PDFY — Fully-Python PDF toolkit (Streamlit).

UI features:
- Floating top pill navigation
- Light / dark mode toggle (top-right)
- Soft animated gradient background (sky → cream → blush in light;
  navy → indigo → plum in dark)
- 4-column tool card grid on the home page (clickable cards)
- Smooth CSS transitions on cards, buttons, inputs, and theme switches
"""

from __future__ import annotations

import io
from pathlib import Path

import streamlit as st
from PIL import Image

import pdf_ops as ops


st.set_page_config(
    page_title="PDFY — The PDF toolkit you'll love",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# ---------------------------------------------------------------------------
# Theme tokens (recomputed each rerun based on dark_mode)
# ---------------------------------------------------------------------------

if "dark_mode" not in st.session_state:
    st.session_state["dark_mode"] = False

DARK = st.session_state["dark_mode"]

ACCENT = "#6366F1" if DARK else "#4338CA"          # indigo
ACCENT_HOVER = "#818CF8" if DARK else "#3730A3"
ACCENT_SOFT = "rgba(99, 102, 241, 0.18)" if DARK else "#EEF2FF"
INK = "#E2E8F0" if DARK else "#0F172A"
MUTED = "#94A3B8" if DARK else "#475569"
CARD_BG = "#1E293B" if DARK else "#FFFFFF"
CARD_BG_HOVER = "#273449" if DARK else "#FBFBFE"
PANEL_BG = "#1E293B" if DARK else "#FFFFFF"
BORDER = "#334155" if DARK else "#E2E8F0"
SOFT_BG = "#0F172A" if DARK else "#F8FAFC"

if DARK:
    BG_GRADIENT = (
        "linear-gradient(135deg, #0B1023 0%, #1E1B4B 45%, #3B0764 100%)"
    )
else:
    BG_GRADIENT = (
        "linear-gradient(135deg, #DBEAFE 0%, #FEF3C7 50%, #FBCFE8 100%)"
    )


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

/* Hide default Streamlit chrome we don't want */
[data-testid="stSidebar"], [data-testid="collapsedControl"] {{ display: none !important; }}
[data-testid="stHeader"] {{ background: transparent; }}
#MainMenu, footer {{ visibility: hidden; }}

html, body, [data-testid="stAppViewContainer"] {{
    transition: background 0.5s ease, color 0.4s ease;
}}

.stApp {{
    background: {BG_GRADIENT};
    background-attachment: fixed;
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    color: {INK};
    transition: background 0.5s ease, color 0.4s ease;
}}

.block-container {{
    max-width: 1180px;
    padding-top: 1rem;
    padding-bottom: 4rem;
}}

/* Headings */
h1, h2, h3, h4, p, span, label, div {{
    color: {INK};
    transition: color 0.4s ease;
}}
h1, h2, h3, h4 {{
    font-family: 'Plus Jakarta Sans', sans-serif;
    letter-spacing: -0.02em;
}}
h1 {{ font-weight: 800; font-size: 3rem; line-height: 1.1; }}
h2 {{ font-weight: 700; }}
h3 {{ font-weight: 600; }}

.pdfy-sub {{ color: {MUTED}; font-size: 1.02rem; line-height: 1.6; }}

/* Floating pill nav (st.pills) */
[data-testid="stPills"] {{
    display: flex;
    justify-content: center;
    margin-bottom: 1.75rem;
}}
[data-testid="stPills"] > div {{
    background: {CARD_BG};
    padding: 8px;
    border-radius: 999px;
    box-shadow: 0 12px 40px rgba(15, 23, 42, 0.10), 0 2px 8px rgba(15, 23, 42, 0.04);
    border: 1px solid {BORDER};
    transition: all 0.3s ease;
}}
[data-testid="stPills"] button {{
    border-radius: 999px !important;
    border: none !important;
    background: transparent !important;
    color: {INK} !important;
    font-weight: 600 !important;
    padding: 0.55rem 1.1rem !important;
    transition: all 0.2s ease;
}}
[data-testid="stPills"] button:hover {{
    background: {ACCENT_SOFT} !important;
    transform: translateY(-1px);
}}

/* Theme toggle button (top right) */
.theme-toggle button {{
    border-radius: 999px !important;
    width: 44px !important;
    height: 44px !important;
    padding: 0 !important;
    background: {CARD_BG} !important;
    color: {INK} !important;
    border: 1px solid {BORDER} !important;
    box-shadow: 0 6px 20px rgba(15, 23, 42, 0.08);
    font-size: 1.15rem !important;
    transition: all 0.25s ease;
}}
.theme-toggle button:hover {{
    transform: rotate(20deg) scale(1.08);
    box-shadow: 0 10px 25px rgba(15, 23, 42, 0.14);
    border-color: {ACCENT} !important;
}}

/* Page wrapper card — used on each tool page so content sits in a panel */
.pdfy-panel {{
    background: {PANEL_BG};
    border-radius: 28px;
    padding: 2rem 2.25rem;
    border: 1px solid {BORDER};
    box-shadow: 0 14px 40px rgba(15, 23, 42, 0.08);
    margin-bottom: 1.25rem;
    transition: background 0.4s ease, border-color 0.4s ease;
}}

.pdfy-icon {{
    width: 44px; height: 44px;
    border-radius: 14px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 22px;
    background: {ACCENT_SOFT};
    color: {ACCENT};
    transition: all 0.3s ease;
}}

/* ---------------- Tool cards (home grid) ---------------- */
.tool-card {{
    text-align: center;
    padding: 1.4rem 0.6rem 0.4rem;
    position: relative;
}}
.tool-icon {{
    font-size: 2.6rem;
    font-weight: 800;
    line-height: 1;
    margin-bottom: 0.85rem;
    display: inline-block;
    transition: transform 0.3s ease;
}}
.tool-title {{
    font-size: 1.05rem;
    font-weight: 700;
    color: {INK};
    margin-bottom: 0.35rem;
}}
.tool-desc {{
    font-size: 0.85rem;
    color: {MUTED};
    line-height: 1.45;
    min-height: 2.4em;
    padding: 0 0.4rem;
}}
.tool-new {{
    position: absolute;
    top: -8px; right: -4px;
    background: linear-gradient(135deg, #F43F5E, #DB2777);
    color: white;
    font-size: 0.65rem;
    font-weight: 700;
    padding: 3px 9px;
    border-radius: 999px;
    box-shadow: 0 6px 14px rgba(244, 63, 94, 0.35);
    letter-spacing: 0.04em;
}}

/* Style st.container(border=True) so it acts as a hover-able tool card */
[data-testid="stVerticalBlockBorderWrapper"] {{
    border-radius: 22px !important;
    border: 1px solid {BORDER} !important;
    background: {CARD_BG};
    box-shadow: 0 6px 18px rgba(15, 23, 42, 0.05);
    transition: all 0.28s cubic-bezier(.2,.8,.2,1);
    overflow: hidden;
}}
[data-testid="stVerticalBlockBorderWrapper"]:hover {{
    transform: translateY(-4px);
    box-shadow: 0 18px 40px rgba(67, 56, 202, 0.18), 0 4px 14px rgba(15, 23, 42, 0.06);
    border-color: {ACCENT} !important;
    background: {CARD_BG_HOVER};
}}
[data-testid="stVerticalBlockBorderWrapper"]:hover .tool-icon {{
    transform: scale(1.12) translateY(-2px);
}}

/* The Open button inside each card */
.tool-open .stButton > button {{
    border-radius: 0 0 22px 22px !important;
    border: none !important;
    border-top: 1px solid {BORDER} !important;
    background: transparent !important;
    color: {ACCENT} !important;
    font-weight: 700 !important;
    padding: 0.6rem 0 !important;
    transition: all 0.25s ease;
}}
.tool-open .stButton > button:hover {{
    background: {ACCENT_SOFT} !important;
    color: {ACCENT} !important;
}}

/* File uploader to match palette */
[data-testid="stFileUploader"] section {{
    background: {ACCENT_SOFT};
    border: 1.5px dashed {ACCENT};
    border-radius: 18px;
    color: {INK};
    transition: all 0.3s ease;
}}
[data-testid="stFileUploader"] section:hover {{
    background: {CARD_BG};
    border-color: {ACCENT_HOVER};
    transform: translateY(-1px);
}}
[data-testid="stFileUploader"] section * {{ color: {INK} !important; }}
[data-testid="stFileUploader"] button {{
    background: {CARD_BG} !important;
    color: {ACCENT} !important;
    border: 1px solid {BORDER} !important;
    border-radius: 999px !important;
    font-weight: 600 !important;
    transition: all 0.25s ease;
}}

/* Buttons */
.stButton > button, .stDownloadButton > button {{
    border-radius: 999px;
    font-weight: 600;
    border: 1px solid {BORDER};
    background: {CARD_BG};
    color: {INK};
    transition: all 0.22s ease;
}}
.stButton > button:hover, .stDownloadButton > button:hover {{
    transform: translateY(-1px);
    border-color: {ACCENT};
}}
.stButton > button[kind="primary"],
.stDownloadButton > button[kind="primary"] {{
    background: {ACCENT};
    color: white;
    border-color: {ACCENT};
    box-shadow: 0 6px 18px rgba(67, 56, 202, 0.30);
}}
.stButton > button[kind="primary"]:hover,
.stDownloadButton > button[kind="primary"]:hover {{
    background: {ACCENT_HOVER};
    border-color: {ACCENT_HOVER};
    transform: translateY(-2px);
    box-shadow: 0 10px 25px rgba(67, 56, 202, 0.4);
}}

/* Inputs */
.stTextInput input, .stTextArea textarea {{
    border-radius: 12px !important;
    background: {CARD_BG} !important;
    color: {INK} !important;
    border: 1px solid {BORDER} !important;
    transition: all 0.25s ease;
}}
.stTextInput input:focus, .stTextArea textarea:focus {{
    border-color: {ACCENT} !important;
    box-shadow: 0 0 0 3px {ACCENT_SOFT} !important;
}}
.stSelectbox div[data-baseweb="select"] > div {{
    border-radius: 12px !important;
    background: {CARD_BG} !important;
}}

.stRadio > div {{ gap: 0.5rem; }}

/* Footer */
.pdfy-footer {{
    text-align: center;
    color: {MUTED};
    font-size: 0.85rem;
    margin-top: 3rem;
    padding-top: 1.5rem;
    border-top: 1px solid {BORDER};
    transition: color 0.4s ease, border-color 0.4s ease;
}}

/* Status & alert tweaks */
[data-testid="stAlert"] {{
    border-radius: 16px !important;
    border: 1px solid {BORDER} !important;
    background: {CARD_BG} !important;
    transition: all 0.3s ease;
}}

/* Smooth fade-in for blocks */
@keyframes pdfyFadeIn {{
    from {{ opacity: 0; transform: translateY(6px); }}
    to {{ opacity: 1; transform: translateY(0); }}
}}
.block-container > div {{
    animation: pdfyFadeIn 0.4s ease both;
}}
</style>
"""

st.markdown(CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Top bar — theme toggle + pill navigation
# ---------------------------------------------------------------------------

NAV = ["🏠 Home", "🧩 Merge", "✂️ Split", "📑 Extract", "🖼️ to JPG", "📝 to Word", "📊 to Slides", "🖊️ Edit"]
NAV_TO_PAGE = {
    "🏠 Home": "Home",
    "🧩 Merge": "Merge PDF",
    "✂️ Split": "Split PDF",
    "📑 Extract": "Extract Pages",
    "🖼️ to JPG": "PDF to JPG",
    "📝 to Word": "PDF to Word",
    "📊 to Slides": "PDF to PowerPoint",
    "🖊️ Edit": "Edit PDF",
}


PAGE_TO_NAV = {v: k for k, v in NAV_TO_PAGE.items()}


def top_bar() -> str:
    if "current_page" not in st.session_state:
        st.session_state["current_page"] = "Home"
    if "nav_token" not in st.session_state:
        st.session_state["nav_token"] = 0

    # Top-right theme toggle
    spacer, toggle_col = st.columns([10, 1])
    with toggle_col:
        st.markdown('<div class="theme-toggle">', unsafe_allow_html=True)
        icon = "☀️" if st.session_state["dark_mode"] else "🌙"
        if st.button(icon, key="theme_toggle_btn", help="Toggle light / dark mode"):
            st.session_state["dark_mode"] = not st.session_state["dark_mode"]
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    # The pill widget's key is versioned with `nav_token` so a programmatic
    # navigation (Open button on a tool card) can change the selected pill
    # without violating Streamlit's "can't mutate widget key after render" rule.
    pill_key = f"nav_pill_{st.session_state['nav_token']}"
    default_pill = PAGE_TO_NAV[st.session_state["current_page"]]

    selection = st.pills(
        "Navigation",
        NAV,
        default=default_pill,
        selection_mode="single",
        label_visibility="collapsed",
        key=pill_key,
    )
    if selection is None:
        selection = default_pill
    st.session_state["current_page"] = NAV_TO_PAGE[selection]
    return st.session_state["current_page"]


def goto(page_label: str):
    st.session_state["current_page"] = page_label
    # Bump the token so the pill widget is re-instantiated with the new default.
    st.session_state["nav_token"] = st.session_state.get("nav_token", 0) + 1
    st.rerun()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _safe_name(filename: str) -> str:
    return Path(filename).stem


def _show_first_page_preview(pdf_bytes: bytes, label: str = "Preview of first page"):
    try:
        img = ops.first_page_preview(pdf_bytes, dpi=80)
        st.caption(label)
        st.image(img, width=260)
    except Exception:
        pass


def panel_open():
    st.markdown('<div class="pdfy-panel">', unsafe_allow_html=True)


def panel_close():
    st.markdown('</div>', unsafe_allow_html=True)


def page_header(emoji: str, title: str, sub: str):
    st.markdown(
        f"""
        <div style="margin-bottom: 1.25rem;">
            <div style="display:flex; align-items:center; gap:0.75rem; margin-bottom:0.4rem;">
                <span class="pdfy-icon">{emoji}</span>
                <h2 style="margin:0;">{title}</h2>
            </div>
            <p class="pdfy-sub" style="margin:0; max-width:720px;">{sub}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Home — hero + 4-column tool grid
# ---------------------------------------------------------------------------


TOOL_CARDS = [
    {"key": "Merge PDF",         "icon": "⊕",  "color": "#DC2626", "desc": "Combine PDFs in the order you want."},
    {"key": "Split PDF",         "icon": "✂",  "color": "#EF4444", "desc": "Separate one page or a whole set."},
    {"key": "Extract Pages",     "icon": "↓",  "color": "#16A34A", "desc": "Pull specific pages out as a new PDF."},
    {"key": "PDF to Word",       "icon": "W",  "color": "#2563EB", "desc": "Convert PDF to editable DOCX."},
    {"key": "PDF to PowerPoint", "icon": "P",  "color": "#E11D48", "desc": "Turn PDF into PPTX slideshows."},
    {"key": "PDF to JPG",        "icon": "🖼", "color": "#F59E0B", "desc": "Convert each PDF page into a JPG."},
    {"key": "Edit PDF",          "icon": "✎",  "color": "#7C3AED", "desc": "Add text, draw, highlight, place images, reorder pages.", "new": True},
]


def _tool_card(card: dict):
    with st.container(border=True):
        new_badge = '<div class="tool-new">NEW</div>' if card.get("new") else ""
        html = (
            f'<div class="tool-card">'
            f'{new_badge}'
            f'<div class="tool-icon" style="color: {card["color"]};">{card["icon"]}</div>'
            f'<div class="tool-title">{card["key"]}</div>'
            f'<div class="tool-desc">{card["desc"]}</div>'
            f'</div>'
        )
        st.markdown(html, unsafe_allow_html=True)
        st.markdown('<div class="tool-open">', unsafe_allow_html=True)
        if st.button("Open →", key=f"tool_btn_{card['key']}", use_container_width=True):
            goto(card["key"])
        st.markdown("</div>", unsafe_allow_html=True)


def render_home():
    st.markdown(
        f"""
        <div style="text-align:center; padding: 1.75rem 0 1.25rem 0;">
            <h1>The PDF toolkit<br/>you'll <span style="color:{ACCENT};">love</span>.</h1>
            <p class="pdfy-sub" style="margin: 1rem auto 0; max-width: 580px;">
                Merge, split, extract, convert, and edit PDFs — all powered by pure
                Python on a fast server. No file size hassle, no ads, just the tools
                you need in one calm, friendly place.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
    st.markdown(
        f"""
        <div style="text-align:center; margin-bottom:1.4rem;">
            <h2 style="margin:0;">Every tool you need</h2>
            <p class="pdfy-sub" style="margin-top:0.4rem;">Pick a tool to get started — every one is fully Python under the hood.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    n_cols = 4
    for i in range(0, len(TOOL_CARDS), n_cols):
        row = TOOL_CARDS[i : i + n_cols]
        cols = st.columns(n_cols, gap="small")
        for col, card in zip(cols, row):
            with col:
                _tool_card(card)
        # Fill the remaining columns to keep the grid even
        for j in range(len(row), n_cols):
            with cols[j]:
                st.markdown("<div style='height:1px;'></div>", unsafe_allow_html=True)

    st.markdown(
        """
        <div class="pdfy-footer">
            © 2026 PDFY · Built fully in Python with Streamlit, pypdf, pdf2image, pdf2docx, python-pptx, PyMuPDF, and Pillow.
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Merge
# ---------------------------------------------------------------------------


def render_merge():
    page_header("🧩", "Merge PDF", "Combine multiple PDFs into a single document, in any order.")
    panel_open()

    uploaded = st.file_uploader(
        "Select PDF files",
        type=["pdf"],
        accept_multiple_files=True,
        key="merge_uploader",
    )

    if not uploaded:
        st.info("Upload two or more PDFs to merge them.")
        panel_close()
        return

    seen: set[tuple[str, int]] = set()
    files: list = []
    for f in uploaded:
        key = (f.name, f.size)
        if key in seen:
            continue
        seen.add(key)
        files.append(f)

    st.caption(f"{len(files)} file(s) selected.")

    order_state_key = "merge_order"
    if order_state_key not in st.session_state or set(st.session_state[order_state_key]) != set(
        f.name for f in files
    ):
        st.session_state[order_state_key] = [f.name for f in files]

    name_to_file = {f.name: f for f in files}
    ordered_names = [n for n in st.session_state[order_state_key] if n in name_to_file]
    for f in files:
        if f.name not in ordered_names:
            ordered_names.append(f.name)
    st.session_state[order_state_key] = ordered_names

    st.write("**Order**")
    for idx, name in enumerate(list(ordered_names)):
        c1, c2, c3, c4 = st.columns([6, 1, 1, 1])
        c1.write(f"{idx + 1}. {name}")
        if c2.button("⬆️", key=f"up_{name}", disabled=idx == 0):
            new = list(ordered_names)
            new[idx - 1], new[idx] = new[idx], new[idx - 1]
            st.session_state[order_state_key] = new
            st.rerun()
        if c3.button("⬇️", key=f"down_{name}", disabled=idx == len(ordered_names) - 1):
            new = list(ordered_names)
            new[idx + 1], new[idx] = new[idx], new[idx + 1]
            st.session_state[order_state_key] = new
            st.rerun()
        if c4.button("✖", key=f"del_{name}"):
            new = [n for n in ordered_names if n != name]
            st.session_state[order_state_key] = new
            st.rerun()

    if len(files) < 2:
        st.warning("Add at least two PDFs to merge.")
        panel_close()
        return

    if st.button("Merge PDFs", type="primary"):
        with st.status("Merging...", expanded=False) as status:
            try:
                payload = [(name, name_to_file[name].getvalue()) for name in ordered_names]
                merged = ops.merge_pdfs(payload)
                status.update(label="Merged successfully!", state="complete")
                st.success("Merge complete.")
                _show_first_page_preview(merged)
                st.download_button(
                    "Download merged PDF",
                    data=merged,
                    file_name="merged.pdf",
                    mime="application/pdf",
                    type="primary",
                )
            except Exception as e:
                status.update(label="Failed", state="error")
                st.error(f"Could not merge: {e}")
    panel_close()


# ---------------------------------------------------------------------------
# Split
# ---------------------------------------------------------------------------


def render_split():
    page_header("✂️", "Split PDF", "Split a PDF into multiple files using page ranges (e.g. `1-3, 4-5, 6-8`).")
    panel_open()

    file = st.file_uploader("Select a PDF file", type=["pdf"], key="split_uploader")
    if not file:
        panel_close()
        return

    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(file.getvalue()))
        total = len(reader.pages)
    except Exception as e:
        st.error(f"Could not read PDF: {e}")
        panel_close()
        return

    st.caption(f"This PDF has {total} page(s).")
    spec = st.text_input("Page ranges", value=f"1-{total}", key="split_spec")

    if st.button("Split PDF", type="primary"):
        with st.status("Splitting...", expanded=False) as status:
            try:
                parts = ops.split_pdf(file.getvalue(), spec, base_name=_safe_name(file.name))
                status.update(label=f"Created {len(parts)} part(s).", state="complete")
                st.success(f"Created {len(parts)} part(s).")
                zip_bytes = ops.parts_to_zip(parts)
                st.download_button(
                    "Download all as ZIP",
                    data=zip_bytes,
                    file_name=f"{_safe_name(file.name)}_split.zip",
                    mime="application/zip",
                    type="primary",
                )
                st.write("**Or download individually:**")
                for p in parts:
                    st.download_button(
                        f"⬇️ {p.name}  (pages {p.pages[0]}–{p.pages[-1]})",
                        data=p.data,
                        file_name=p.name,
                        mime="application/pdf",
                        key=f"dl_{p.name}",
                    )
            except Exception as e:
                status.update(label="Failed", state="error")
                st.error(f"Could not split: {e}")
    panel_close()


# ---------------------------------------------------------------------------
# Extract
# ---------------------------------------------------------------------------


def render_extract():
    page_header("📑", "Extract Pages", "Pick specific page numbers (e.g. `1, 3, 5-7`) and download them as a single new PDF.")
    panel_open()

    file = st.file_uploader("Select a PDF file", type=["pdf"], key="extract_uploader")
    if not file:
        panel_close()
        return

    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(file.getvalue()))
        total = len(reader.pages)
    except Exception as e:
        st.error(f"Could not read PDF: {e}")
        panel_close()
        return

    st.caption(f"This PDF has {total} page(s).")
    spec = st.text_input("Pages to extract", value="1", key="extract_spec")

    if st.button("Extract pages", type="primary"):
        with st.status("Extracting...", expanded=False) as status:
            try:
                out = ops.extract_pages(file.getvalue(), spec)
                status.update(label="Done.", state="complete")
                st.success("Pages extracted.")
                _show_first_page_preview(out)
                st.download_button(
                    "Download extracted PDF",
                    data=out,
                    file_name=f"{_safe_name(file.name)}_extracted.pdf",
                    mime="application/pdf",
                    type="primary",
                )
            except Exception as e:
                status.update(label="Failed", state="error")
                st.error(f"Could not extract: {e}")
    panel_close()


# ---------------------------------------------------------------------------
# PDF -> JPG
# ---------------------------------------------------------------------------


def render_pdf_to_jpg():
    page_header("🖼️", "PDF to JPG", "Convert every page of your PDF into a high-quality JPG image.")
    panel_open()

    file = st.file_uploader("Select a PDF file", type=["pdf"], key="jpg_uploader")
    if not file:
        panel_close()
        return

    dpi = st.slider("Image quality (DPI)", min_value=72, max_value=300, value=200, step=10)

    if st.button("Convert to JPG", type="primary"):
        with st.status("Rendering pages...", expanded=False) as status:
            try:
                zip_bytes = ops.pdf_to_jpg_zip(
                    file.getvalue(), dpi=dpi, base_name=_safe_name(file.name)
                )
                status.update(label="Done.", state="complete")
                st.success("Pages converted to JPG.")
                _show_first_page_preview(file.getvalue(), label="First page preview")
                st.download_button(
                    "Download all JPGs (ZIP)",
                    data=zip_bytes,
                    file_name=f"{_safe_name(file.name)}_images.zip",
                    mime="application/zip",
                    type="primary",
                )
            except Exception as e:
                status.update(label="Failed", state="error")
                st.error(f"Could not convert: {e}")
    panel_close()


# ---------------------------------------------------------------------------
# PDF -> Word
# ---------------------------------------------------------------------------


def render_pdf_to_word():
    page_header(
        "📝",
        "PDF to Word",
        "Convert your PDF to a fully editable Word (.docx) file — text, fonts, and layout are preserved.",
    )
    panel_open()

    file = st.file_uploader("Select a PDF file", type=["pdf"], key="word_uploader")
    if not file:
        panel_close()
        return

    if st.button("Convert to Word", type="primary"):
        with st.status("Converting (this may take a moment)...", expanded=False) as status:
            try:
                docx = ops.pdf_to_docx(file.getvalue())
                status.update(label="Done.", state="complete")
                st.success("Conversion complete. The text in the Word file is fully editable.")
                st.download_button(
                    "Download Word document",
                    data=docx,
                    file_name=f"{_safe_name(file.name)}.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    type="primary",
                )
            except Exception as e:
                status.update(label="Failed", state="error")
                st.error(f"Could not convert: {e}")
    panel_close()


# ---------------------------------------------------------------------------
# PDF -> PowerPoint
# ---------------------------------------------------------------------------


def render_pdf_to_pptx():
    page_header(
        "📊",
        "PDF to PowerPoint",
        "Convert your PDF to PowerPoint (.pptx). Each page becomes a slide with editable text boxes.",
    )
    panel_open()

    file = st.file_uploader("Select a PDF file", type=["pdf"], key="pptx_uploader")
    if not file:
        panel_close()
        return

    dpi = st.slider("Slide background quality (DPI)", min_value=100, max_value=250, value=150, step=10)

    if st.button("Convert to PowerPoint", type="primary"):
        with st.status("Building slides...", expanded=False) as status:
            try:
                pptx = ops.pdf_to_pptx(file.getvalue(), dpi=dpi)
                status.update(label="Done.", state="complete")
                st.success("Conversion complete.")
                st.download_button(
                    "Download PowerPoint",
                    data=pptx,
                    file_name=f"{_safe_name(file.name)}.pptx",
                    mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
                    type="primary",
                )
            except Exception as e:
                status.update(label="Failed", state="error")
                st.error(f"Could not convert: {e}")
    panel_close()


# ---------------------------------------------------------------------------
# Edit PDF
# ---------------------------------------------------------------------------


def _ensure_edit_state(pdf_bytes: bytes):
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(pdf_bytes))
    n = len(reader.pages)
    st.session_state["edit_pdf_bytes"] = pdf_bytes
    st.session_state["edit_total"] = n
    st.session_state["edit_order"] = list(range(n))
    st.session_state["edit_deleted"] = set()
    st.session_state["edit_rotations"] = {i: 0 for i in range(n)}
    st.session_state["edit_annotations"] = {i: [] for i in range(n)}
    st.session_state["edit_current"] = 0


def render_edit():
    page_header(
        "🖊️",
        "Edit PDF",
        "Add text, draw, highlight, place images, rotate, delete, and reorder pages — then save your changes as a new PDF.",
    )
    panel_open()

    file = st.file_uploader("Select a PDF file", type=["pdf"], key="edit_uploader")
    if file is None:
        st.session_state.pop("edit_pdf_bytes", None)
        panel_close()
        return

    incoming = file.getvalue()
    if st.session_state.get("edit_source_name") != file.name or st.session_state.get(
        "edit_pdf_bytes"
    ) != incoming:
        st.session_state["edit_source_name"] = file.name
        _ensure_edit_state(incoming)

    pdf_bytes: bytes = st.session_state["edit_pdf_bytes"]
    order: list[int] = st.session_state["edit_order"]
    deleted: set[int] = st.session_state["edit_deleted"]
    rotations: dict[int, int] = st.session_state["edit_rotations"]
    annotations: dict[int, list[dict]] = st.session_state["edit_annotations"]

    left, right = st.columns([1, 3], gap="medium")

    with left:
        st.subheader("Pages")
        for new_pos, orig_idx in enumerate(list(order)):
            is_deleted = orig_idx in deleted
            with st.container(border=True):
                label = f"Page {new_pos + 1}" + (" — deleted" if is_deleted else "")
                st.caption(label)
                try:
                    img = ops.render_page_preview(pdf_bytes, orig_idx, dpi=60)
                    if rotations.get(orig_idx, 0):
                        img = img.rotate(-rotations[orig_idx], expand=True)
                    if is_deleted:
                        img = img.convert("RGBA")
                        overlay = Image.new("RGBA", img.size, (255, 0, 0, 60))
                        img = Image.alpha_composite(img, overlay)
                    st.image(img, width=130)
                except Exception:
                    st.write("(preview unavailable)")

                c1, c2, c3, c4, c5 = st.columns(5)
                if c1.button("↻", key=f"rot_{orig_idx}", help="Rotate 90°"):
                    rotations[orig_idx] = (rotations.get(orig_idx, 0) + 90) % 360
                    st.rerun()
                if c2.button("⬆", key=f"u_{orig_idx}", help="Move up", disabled=new_pos == 0):
                    order[new_pos - 1], order[new_pos] = order[new_pos], order[new_pos - 1]
                    st.rerun()
                if c3.button("⬇", key=f"d_{orig_idx}", help="Move down", disabled=new_pos == len(order) - 1):
                    order[new_pos + 1], order[new_pos] = order[new_pos], order[new_pos + 1]
                    st.rerun()
                if is_deleted:
                    if c4.button("♻", key=f"r_{orig_idx}", help="Restore"):
                        deleted.discard(orig_idx)
                        st.rerun()
                else:
                    if c4.button("✖", key=f"x_{orig_idx}", help="Delete"):
                        deleted.add(orig_idx)
                        st.rerun()
                if c5.button("✎", key=f"e_{orig_idx}", help="Edit this page"):
                    st.session_state["edit_current"] = orig_idx
                    st.rerun()

    with right:
        current = st.session_state.get("edit_current", order[0] if order else 0)
        if current in deleted:
            st.warning("This page is marked for deletion. Restore it to edit.")
        else:
            st.subheader(f"Annotate page (original page #{current + 1})")
            page_w_pt, _ = ops.get_page_size(pdf_bytes, current)
            preview_dpi = 130
            bg = ops.render_page_preview(pdf_bytes, current, dpi=preview_dpi)

            tool = st.selectbox(
                "Tool",
                ["Freedraw", "Text", "Rectangle (highlight)", "Line", "Image overlay"],
                key="edit_tool",
            )
            color = st.color_picker("Color", value="#4338CA", key="edit_color")
            stroke_width = st.slider("Stroke width", 1, 12, 3, key="edit_stroke")

            text_value = ""
            text_size = 16
            if tool == "Text":
                text_value = st.text_input("Text to add", key="edit_text_value")
                text_size = st.slider("Text size", 8, 72, 16, key="edit_text_size")

            uploaded_image_bytes: bytes | None = None
            if tool == "Image overlay":
                img_file = st.file_uploader(
                    "Choose an image (PNG / JPG)",
                    type=["png", "jpg", "jpeg"],
                    key="edit_image_upload",
                )
                if img_file is not None:
                    uploaded_image_bytes = img_file.getvalue()

            try:
                from streamlit_drawable_canvas import st_canvas
                drawable_ok = True
            except Exception:
                drawable_ok = False
                st_canvas = None  # type: ignore
                st.warning(
                    "Drawing canvas component is unavailable. You can still rotate, "
                    "delete, reorder, and save pages."
                )

            if drawable_ok:
                drawing_mode_map = {
                    "Freedraw": "freedraw",
                    "Text": "point",
                    "Rectangle (highlight)": "rect",
                    "Line": "line",
                    "Image overlay": "point",
                }
                drawing_mode = drawing_mode_map[tool]

                canvas_w = bg.width
                canvas_h = bg.height
                max_w = 900
                if canvas_w > max_w:
                    ratio = max_w / canvas_w
                    canvas_w = max_w
                    canvas_h = int(canvas_h * ratio)

                canvas_result = st_canvas(  # type: ignore[misc]
                    fill_color=f"{color}55",
                    stroke_width=stroke_width,
                    stroke_color=color,
                    background_image=bg,
                    height=canvas_h,
                    width=canvas_w,
                    drawing_mode=drawing_mode,
                    update_streamlit=True,
                    key=f"canvas_{current}_{tool}",
                )

                px_to_pt = page_w_pt / canvas_w

                if st.button("Apply drawing to page", type="primary"):
                    new_annos = []
                    if canvas_result is not None and canvas_result.json_data is not None:
                        for obj in canvas_result.json_data.get("objects", []):
                            otype = obj.get("type")
                            if otype == "path":
                                path = obj.get("path", [])
                                pts = []
                                for seg in path:
                                    if len(seg) >= 3:
                                        x = seg[-2] * px_to_pt
                                        y = seg[-1] * px_to_pt
                                        pts.append([x, y])
                                if len(pts) >= 2:
                                    new_annos.append(
                                        {
                                            "type": "draw",
                                            "points": pts,
                                            "color": ops.hex_to_rgb01(color),
                                            "width": stroke_width,
                                        }
                                    )
                            elif otype == "rect":
                                left = obj.get("left", 0) * px_to_pt
                                top = obj.get("top", 0) * px_to_pt
                                w = obj.get("width", 0) * obj.get("scaleX", 1) * px_to_pt
                                h = obj.get("height", 0) * obj.get("scaleY", 1) * px_to_pt
                                new_annos.append(
                                    {
                                        "type": "rect",
                                        "x": left,
                                        "y": top,
                                        "w": w,
                                        "h": h,
                                        "color": ops.hex_to_rgb01(color),
                                        "fill": True,
                                    }
                                )
                            elif otype == "line":
                                x1 = obj.get("x1", 0) * px_to_pt
                                y1 = obj.get("y1", 0) * px_to_pt
                                x2 = obj.get("x2", 0) * px_to_pt
                                y2 = obj.get("y2", 0) * px_to_pt
                                new_annos.append(
                                    {
                                        "type": "line",
                                        "x1": x1,
                                        "y1": y1,
                                        "x2": x2,
                                        "y2": y2,
                                        "color": ops.hex_to_rgb01(color),
                                        "width": stroke_width,
                                    }
                                )
                            elif otype == "circle" and tool == "Text" and text_value:
                                x = obj.get("left", 0) * px_to_pt
                                y = obj.get("top", 0) * px_to_pt
                                new_annos.append(
                                    {
                                        "type": "text",
                                        "x": x,
                                        "y": y,
                                        "text": text_value,
                                        "size": text_size,
                                        "color": ops.hex_to_rgb01(color),
                                    }
                                )
                            elif otype == "circle" and tool == "Image overlay" and uploaded_image_bytes:
                                x = obj.get("left", 0) * px_to_pt
                                y = obj.get("top", 0) * px_to_pt
                                size = 150
                                new_annos.append(
                                    {
                                        "type": "image",
                                        "x": x,
                                        "y": y,
                                        "w": size,
                                        "h": size,
                                        "bytes": uploaded_image_bytes,
                                    }
                                )

                    if new_annos:
                        annotations.setdefault(current, []).extend(new_annos)
                        st.success(f"Added {len(new_annos)} annotation(s) to this page.")
                    else:
                        st.info("Draw something on the canvas first, then click Apply.")

            existing = annotations.get(current, [])
            if existing:
                st.write(f"**Pending annotations on this page: {len(existing)}**")
                if st.button("Clear annotations on this page"):
                    annotations[current] = []
                    st.rerun()

        st.divider()
        if st.button("💾 Save edited PDF", type="primary"):
            with st.status("Building PDF...", expanded=False) as status:
                try:
                    out = ops.apply_edits(
                        pdf_bytes,
                        page_order=order,
                        deleted=deleted,
                        rotations=rotations,
                        annotations=annotations,
                    )
                    status.update(label="Done.", state="complete")
                    st.success("PDF saved.")
                    _show_first_page_preview(out)
                    st.download_button(
                        "Download edited PDF",
                        data=out,
                        file_name=f"{_safe_name(file.name)}_edited.pdf",
                        mime="application/pdf",
                        type="primary",
                    )
                except Exception as e:
                    status.update(label="Failed", state="error")
                    st.error(f"Could not save: {e}")
    panel_close()


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------


def main():
    page = top_bar()
    if page == "Home":
        render_home()
    elif page == "Merge PDF":
        render_merge()
    elif page == "Split PDF":
        render_split()
    elif page == "Extract Pages":
        render_extract()
    elif page == "PDF to JPG":
        render_pdf_to_jpg()
    elif page == "PDF to Word":
        render_pdf_to_word()
    elif page == "PDF to PowerPoint":
        render_pdf_to_pptx()
    elif page == "Edit PDF":
        render_edit()


if __name__ == "__main__":
    main()
