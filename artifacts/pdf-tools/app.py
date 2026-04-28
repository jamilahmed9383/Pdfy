"""PDFY — Fully-Python PDF toolkit (Streamlit).

UI is restyled with a custom CSS layer: a soft sky → cream → blush gradient
background, a floating top pill navigation, and a hero/drop-card layout.
All PDF operations live in pdf_ops.py and use only Python libraries.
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
# Theme + Custom CSS
# ---------------------------------------------------------------------------

ACCENT = "#4338CA"           # indigo-700
ACCENT_SOFT = "#EEF2FF"      # indigo-50
INK = "#0F172A"              # slate-900
MUTED = "#475569"            # slate-600
BORDER = "#E2E8F0"           # slate-200

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

/* Hide default Streamlit chrome we don't want */
[data-testid="stSidebar"], [data-testid="collapsedControl"] {{ display: none !important; }}
[data-testid="stHeader"] {{ background: transparent; }}
#MainMenu, footer {{ visibility: hidden; }}

/* Page background — soft sky → cream → blush gradient (unique palette) */
.stApp {{
    background: linear-gradient(135deg, #DBEAFE 0%, #FEF3C7 50%, #FBCFE8 100%);
    background-attachment: fixed;
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    color: {INK};
}}

.block-container {{
    max-width: 1180px;
    padding-top: 1.5rem;
    padding-bottom: 4rem;
}}

/* Headings */
h1, h2, h3, h4 {{
    color: {INK};
    font-family: 'Plus Jakarta Sans', sans-serif;
    letter-spacing: -0.02em;
}}
h1 {{ font-weight: 800; font-size: 3rem; line-height: 1.1; }}
h2 {{ font-weight: 700; }}
h3 {{ font-weight: 600; }}

/* Floating pill nav (st.pills) */
[data-testid="stPills"] {{
    display: flex;
    justify-content: center;
    margin-bottom: 2.25rem;
}}
[data-testid="stPills"] > div {{
    background: white;
    padding: 8px;
    border-radius: 999px;
    box-shadow: 0 12px 40px rgba(15, 23, 42, 0.08), 0 2px 8px rgba(15, 23, 42, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.8);
}}
[data-testid="stPills"] button {{
    border-radius: 999px !important;
    border: none !important;
    background: transparent !important;
    color: {INK} !important;
    font-weight: 600 !important;
    padding: 0.55rem 1.1rem !important;
    transition: all 0.15s ease;
}}
[data-testid="stPills"] button:hover {{
    background: {ACCENT_SOFT} !important;
}}
[data-testid="stPills"] button[aria-pressed="true"],
[data-testid="stPills"] button[kind="primary"] {{
    background: {ACCENT} !important;
    color: white !important;
    box-shadow: 0 6px 18px rgba(67, 56, 202, 0.35);
}}

/* Cards */
.pdfy-card {{
    background: white;
    border-radius: 24px;
    padding: 1.6rem;
    border: 1px solid {BORDER};
    box-shadow: 0 10px 30px rgba(15, 23, 42, 0.05);
    height: 100%;
}}
.pdfy-card h4 {{
    margin: 0.6rem 0 0.3rem 0;
    font-size: 1.1rem;
}}
.pdfy-card p {{
    color: {MUTED};
    font-size: 0.92rem;
    margin: 0;
    line-height: 1.5;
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
}}

/* Hero drop card */
.pdfy-drop {{
    background: white;
    border-radius: 28px;
    padding: 3rem 2rem;
    border: 1.5px dashed #C7D2FE;
    text-align: center;
    box-shadow: 0 14px 40px rgba(15, 23, 42, 0.06);
    min-height: 280px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
}}
.pdfy-drop .ico {{
    width: 64px; height: 64px;
    border-radius: 999px;
    background: {ACCENT};
    color: white;
    display: inline-flex; align-items: center; justify-content: center;
    font-size: 28px;
    margin-bottom: 0.75rem;
    box-shadow: 0 12px 30px rgba(67, 56, 202, 0.35);
}}
.pdfy-drop h3 {{
    margin: 0.3rem 0 0.2rem 0;
    color: {INK};
    font-size: 1.25rem;
}}
.pdfy-drop p {{
    color: {MUTED}; margin: 0; font-size: 0.92rem;
}}

/* Page wrapper card — used on each tool page so content sits in white */
.pdfy-panel {{
    background: white;
    border-radius: 28px;
    padding: 2rem 2.25rem;
    border: 1px solid {BORDER};
    box-shadow: 0 14px 40px rgba(15, 23, 42, 0.06);
    margin-bottom: 1.25rem;
}}

/* Hero subtitle */
.pdfy-sub {{
    color: {MUTED};
    font-size: 1.02rem;
    line-height: 1.6;
    max-width: 460px;
}}

/* Style file uploader to match */
[data-testid="stFileUploader"] section {{
    background: {ACCENT_SOFT};
    border: 1.5px dashed #C7D2FE;
    border-radius: 18px;
    color: {INK};
}}
[data-testid="stFileUploader"] section:hover {{
    background: white;
    border-color: {ACCENT};
}}
[data-testid="stFileUploader"] button {{
    background: white !important;
    color: {ACCENT} !important;
    border: 1px solid {BORDER} !important;
    border-radius: 999px !important;
    font-weight: 600 !important;
}}

/* Buttons */
.stButton > button, .stDownloadButton > button {{
    border-radius: 999px;
    font-weight: 600;
    border: 1px solid {BORDER};
    transition: all 0.15s ease;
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
    background: #3730A3;
    border-color: #3730A3;
}}

/* Inputs */
.stTextInput input, .stSelectbox div[data-baseweb="select"] > div {{
    border-radius: 12px !important;
}}

/* Radio horizontal as chips (for tool sub-options) */
.stRadio > div {{ gap: 0.5rem; }}

/* Footer */
.pdfy-footer {{
    text-align: center;
    color: {MUTED};
    font-size: 0.85rem;
    margin-top: 3rem;
    padding-top: 1.5rem;
    border-top: 1px solid rgba(15, 23, 42, 0.08);
}}

/* Container border tweak */
[data-testid="stContainer"] [data-testid="stVerticalBlockBorderWrapper"] {{
    border-radius: 20px !important;
}}
</style>
"""

st.markdown(CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Top floating pill navigation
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


def top_nav() -> str:
    if "nav_choice" not in st.session_state:
        st.session_state["nav_choice"] = NAV[0]
    selection = st.pills(
        "Navigation",
        NAV,
        default=st.session_state["nav_choice"],
        selection_mode="single",
        label_visibility="collapsed",
        key="nav_pill",
    )
    if selection is None:
        selection = st.session_state["nav_choice"]
    st.session_state["nav_choice"] = selection
    return NAV_TO_PAGE[selection]


def goto(page_label: str):
    """Programmatically switch to a page (matches the keys in NAV_TO_PAGE)."""
    reverse = {v: k for k, v in NAV_TO_PAGE.items()}
    nav_key = reverse[page_label]
    st.session_state["nav_choice"] = nav_key
    st.session_state["nav_pill"] = nav_key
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
            <p style="color:{MUTED}; margin:0; max-width:720px;">{sub}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Home
# ---------------------------------------------------------------------------


def render_home():
    left, right = st.columns([1.05, 1], gap="large")

    with left:
        st.markdown(
            f"""
            <div style="padding-top: 2.5rem;">
                <h1>The PDF toolkit<br/>you'll <span style="color:{ACCENT};">love</span>.</h1>
                <p class="pdfy-sub" style="margin-top:1rem;">
                    Merge, split, extract, convert, and edit PDFs — all powered by pure
                    Python on a fast server. No file size hassle, no ads, just the tools
                    you need in one calm, friendly place.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right:
        st.markdown(
            """
            <div class="pdfy-drop">
                <div class="ico">↑</div>
                <h3>Drop or pick a PDF to get started</h3>
                <p>Then choose what you want to do with it.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        uploaded = st.file_uploader(
            "Upload PDF",
            type=["pdf"],
            label_visibility="collapsed",
            key="home_uploader",
        )
        if uploaded is not None:
            st.session_state["home_pdf_bytes"] = uploaded.getvalue()
            st.session_state["home_pdf_name"] = uploaded.name
            st.success(f"Loaded **{uploaded.name}** — pick a tool below.")
            qa = st.columns(4)
            with qa[0]:
                if st.button("🧩 Merge", use_container_width=True):
                    goto("Merge PDF")
            with qa[1]:
                if st.button("✂️ Split", use_container_width=True):
                    goto("Split PDF")
            with qa[2]:
                if st.button("🔄 Convert", use_container_width=True):
                    goto("PDF to JPG")
            with qa[3]:
                if st.button("🖊️ Edit", use_container_width=True, type="primary"):
                    goto("Edit PDF")

    st.markdown("<div style='height:2.5rem;'></div>", unsafe_allow_html=True)
    st.markdown(
        f"""
        <div style="text-align:center; margin-bottom:1.5rem;">
            <h2 style="margin:0;">PDFY supports…</h2>
            <p style="color:{MUTED}; margin-top:0.4rem;">A handful of focused tools, grouped by what you want to do.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cards = [
        ("🧩", "Combine & Split", "Merge PDFs, split a doc by page ranges, or extract a few pages.",
         ["Merge PDF", "Split PDF", "Extract Pages"]),
        ("🔄", "Convert", "Turn PDFs into JPG images, editable Word documents, or PowerPoint slides.",
         ["PDF to JPG", "PDF to Word", "PDF to PowerPoint"]),
        ("🖊️", "Edit", "Add text, draw, highlight, place images, and rotate, delete or reorder pages.",
         ["Edit PDF"]),
    ]
    cols = st.columns(3, gap="medium")
    for col, (emoji, title, desc, links) in zip(cols, cards):
        with col:
            with st.container(border=False):
                st.markdown(
                    f"""
                    <div class="pdfy-card">
                        <span class="pdfy-icon">{emoji}</span>
                        <h4>{title}</h4>
                        <p>{desc}</p>
                        <div style="margin-top:0.75rem;">
                            {' '.join(f'<span style="display:inline-block; background:{ACCENT_SOFT}; color:{ACCENT}; padding:3px 10px; border-radius:999px; font-size:0.78rem; font-weight:600; margin:2px 4px 2px 0;">{l}</span>' for l in links)}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    st.markdown(
        f"""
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
    page = top_nav()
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
