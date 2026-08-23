import streamlit as st
from anthropic import Anthropic
from dotenv import load_dotenv
from datetime import datetime
import pypdf
import io

# Load API key
load_dotenv()

# Set up Anthropic client
client = Anthropic()

def extract_text_from_pdf(uploaded_file):
    pdf_reader = pypdf.PdfReader(io.BytesIO(uploaded_file.read()))
    text = ""
    for page in pdf_reader.pages:
        text += page.extract_text() + "\n"
    return text

def analyze_release_notes(text):
    prompt = f"""
    You are an SAP SuccessFactors expert. Analyze these release notes and return a structured summary.

    For each module mentioned, provide:

    1. MODULE NAME
       - What changed
       - Why it matters
       - Any action required by the implementation team

    Focus on these modules if present:
    - Employee Central
    - Recruiting Management
    - Recruiting Marketing
    - Onboarding
    - Learning
    - Performance & Goals
    - Compensation
    - Succession & Development
    - Reporting & Analytics
    - Platform & Integration

    At the end provide:
    - CRITICAL CHANGES — anything that requires immediate attention or configuration changes
    - RECOMMENDED ACTIONS — prioritized list of what the implementation team should do next

    Release Notes:
    {text}
    """

    response = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=4000,
        temperature=0.2,
        system="You are an expert SAP SuccessFactors consultant with 10 years of experience in HR technology implementations across APAC. You specialize in translating complex release notes into clear, actionable summaries for enterprise IT teams. Always respond in a structured, professional format.",
        messages=[
            {"role": "user", "content": prompt}
        ]
    )
    

    return response.content[0].text

def prepare_download(result):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    content = f"""=== SF RELEASE NOTES ANALYSIS ===
Generated: {timestamp}
{'=' * 40}

{result}
"""
    return content

# --- Streamlit UI ---
st.set_page_config(page_title="SF Release Analyzer", page_icon="📋")

st.title("📋 SuccessFactors Release Notes Analyzer")
st.write("Upload a SuccessFactors release notes PDF to get a structured module-by-module summary.")

uploaded_file = st.file_uploader("Upload Release Notes PDF", type="pdf")

if uploaded_file is not None:
    st.success(f"File uploaded: {uploaded_file.name}")

    if st.button("Analyze Release Notes", type="primary"):
        with st.spinner("Extracting text from PDF..."):
            pdf_text = extract_text_from_pdf(uploaded_file)

        if pdf_text.strip() == "":
            st.error("Could not extract text from this PDF. It may be a scanned image. Please try a text-based PDF.")
        else:
            st.info(f"Extracted {len(pdf_text)} characters from PDF. Analyzing...")

            with st.spinner("Analyzing release notes... this may take a moment"):
                result = analyze_release_notes(pdf_text)

            st.success("Analysis complete!")
            st.markdown("---")
            st.markdown(result)
            st.markdown("---")

            download_content = prepare_download(result)
            st.download_button(
                label="📥 Download Summary",
                data=download_content,
                file_name=f"sf_release_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                mime="text/plain"
            )