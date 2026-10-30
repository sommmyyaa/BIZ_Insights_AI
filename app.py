
import streamlit as st

st.set_page_config(
    page_title="Retail AI Decision Support System",
    page_icon="📊",
    layout="wide",
)

st.title("Retail AI Decision Support System")

st.write(
    "Upload your clean retail CSV files to begin "
    "data analysis and decision-making."
)

st.subheader("Upload Retail Datasets")

uploaded_files = st.file_uploader(
    "Select CSV files",
    type=["csv"],
    accept_multiple_files=True,
)

if uploaded_files:
    st.success(f"{len(uploaded_files)} file(s) uploaded successfully!")

    for file in uploaded_files:
        st.write(f"📄 {file.name}")
