import os

import streamlit as st
from dotenv import load_dotenv
from fpdf import FPDF

from agent import run_research

load_dotenv()
st.set_page_config(page_title="Research Desk", page_icon="🔎", layout="centered")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@500;800&family=Figtree:wght@400;600&display=swap');
html, body, .stApp, p, li, input, button { font-family: 'Figtree', sans-serif; }
h1, h2, h3 { font-family: 'Bricolage Grotesque', sans-serif !important; letter-spacing: -0.02em; }
.block-container { max-width: 760px; padding-top: 4rem; }
.hero { background: #232765; border-radius: 20px; padding: 2.2rem 2rem; margin-bottom: 1.5rem; }
.hero h1 { color: #FFFFFF; font-size: clamp(2rem, 6vw, 3.2rem); margin: 0; padding: 0; }
.hero p { color: #DADCFF; margin: .6rem 0 0; font-size: 1.1rem; }
.hero .line { width: 90px; height: 8px; background: #FFE45C; margin-top: 1.2rem; }
.stButton button, .stDownloadButton button, .stFormSubmitButton button { border-radius: 10px; font-weight: 600; }
.st-key-report { background: #FFFFFF; border-left: 6px solid #FFE45C; border-radius: 4px 16px 16px 4px; padding: 1.5rem; }
</style>
<div class="hero">
  <h1>Research Desk</h1>
  <p>Give me a topic. I’ll read the web and write you a report.</p>
  <div class="line"></div>
</div>
""", unsafe_allow_html=True)


def secret(name, default=None):
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name, default)


def make_pdf(text):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    for old, new in {"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", "•": "-"}.items():
        text = text.replace(old, new)
    # The built-in PDF font supports English and Western European characters only
    text = text.encode("latin-1", "replace").decode("latin-1")
    for line in text.split("\n"):
        pdf.multi_cell(0, 6, line or " ", new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


with st.form("research"):
    topic = st.text_input("Topic", placeholder="Instagram post trends for beauty salons")
    depth = st.radio("Report length", ["short", "detailed"], horizontal=True)
    go = st.form_submit_button("Start research", type="primary", use_container_width=True)

if go:
    api_key = secret("GEMINI_API_KEY")
    if not api_key:
        st.error("Gemini key is missing. Add GEMINI_API_KEY in your app’s secrets.")
    elif not topic.strip():
        st.warning("Type a topic first.")
    else:
        try:
            with st.spinner("Reading sources and writing. This can take a few minutes."):
                st.session_state.report = run_research(
                    topic.strip(), depth, api_key,
                    secret("MODEL", "gemini/gemini-3.5-flash"),
                )
        except Exception as error:
            st.error(f"Research stopped: {error}")

if "report" in st.session_state:
    report = st.session_state.report
    with st.container(key="report"):
        st.markdown(report)
    left, right = st.columns(2)
    left.download_button("Download PDF", make_pdf(report), "report.pdf",
                         "application/pdf", use_container_width=True)
    right.download_button("Download text", report, "report.txt", use_container_width=True)
    st.caption("Check the source links before using this for a client.")
