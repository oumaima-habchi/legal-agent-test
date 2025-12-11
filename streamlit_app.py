import streamlit as st
from dotenv import load_dotenv
from legal_team import run_legal_analysis
import io
from pypdf import PdfReader

# Load environment variables
load_dotenv()

# Streamlit page configuration
st.set_page_config(page_title="AI Contract Reviewer", layout="wide")

# Page title
st.title("AI Contract Reviewer")
st.write(
    "This tool uses AI to review contracts and provide insights on their "
    "structure, legal context, and negotiation recommendations."
)

# File uploader
uploaded_file = st.file_uploader(
    "Upload a contract",
    type=["pdf"],
    help="Limit: 200MB per file • PDF format",
)

# Show selected file name
if uploaded_file is not None:
    st.write(f"📄 **Selected file:** {uploaded_file.name}")

# Button to process
if st.button("Review Contract", type="primary", disabled=uploaded_file is None):
    if uploaded_file is None:
        st.warning("Please upload a PDF file.")
    else:
        with st.spinner("Analyzing contract..."):
            # Read PDF text
            reader = PdfReader(io.BytesIO(uploaded_file.read()))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)

            # Run multi-agent analysis
            result = run_legal_analysis(text)
            raw_output = result["raw"]

        # Display analysis (markdown)
        st.subheader("Analysis")
        st.markdown(raw_output)
