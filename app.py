import streamlit as st
import pandas as pd
import io
import requests

st.set_page_config(page_title="TAK Screening Tool", layout="wide")

# Helper function to fetch DOI metadata
@st.cache_data
def fetch_doi_metadata(doi):
    if not doi or pd.isna(doi) or str(doi).strip() == "":
        return None
    try:
        # Clean DOI if it's a URL
        clean_doi = str(doi).replace("https://doi.org/", "").replace("http://dx.doi.org/", "")

        url = f"https://api.crossref.org/works/{clean_doi}"
        headers = {"User-Agent": "TAKScreeningTool/1.0 (mailto:user@example.com)"}
        response = requests.get(url, headers=headers, timeout=5)
        if response.status_code == 200:
            return response.json().get('message', {})
    except Exception as e:
        # Fail silently or log
        pass
    return None

st.title("TAK Screening Tool")

# Sidebar for configuration
st.sidebar.header("Configuration")
user = st.sidebar.selectbox("Select Reviewer", ["Reviewer 1", "Reviewer 2", "Final Decider"])

# Map user to column name
user_column_map = {
    "Reviewer 1": "user 1",
    "Reviewer 2": "user 2",
    "Final Decider": "Final Decision (TAK)"
}
current_user_col = user_column_map[user]

# File uploader
uploaded_file = st.sidebar.file_uploader("Upload Excel File", type=["xlsx"])

# Initialize session state
if "data" not in st.session_state:
    st.session_state.data = None

if "current_index" not in st.session_state:
    st.session_state.current_index = 0

# Load Data Logic
if uploaded_file is not None:
    if st.session_state.data is None:
        try:
            df = pd.read_excel(uploaded_file)

            required_columns = ["Authors", "Article Title", "Abstract", "Publication Year", "DOI"]
            missing_cols = [c for c in required_columns if c not in df.columns]

            if missing_cols:
                st.error(f"The uploaded file is missing required columns: {', '.join(missing_cols)}")
            else:
                for col in ["user 1", "user 2", "Final Decision (TAK)"]:
                    if col not in df.columns:
                        df[col] = ""

                for col in ["user 1", "user 2", "Final Decision (TAK)"]:
                    df[col] = df[col].astype(str).replace("nan", "")

                st.session_state.data = df
                st.sidebar.success("File loaded successfully!")

        except Exception as e:
            st.error(f"Error loading file: {e}")

    if st.sidebar.button("Reload File"):
        st.session_state.data = None
        st.rerun()
else:
    if st.session_state.data is not None:
        st.session_state.data = None
        st.rerun()

# Main Interface
if st.session_state.data is not None:
    df = st.session_state.data

    # Progress Info
    total_papers = len(df)
    reviewed_count = df[df[current_user_col].isin(["Accept", "Reject"])].shape[0]
    st.sidebar.markdown(f"**Progress:** {reviewed_count} / {total_papers}")

    # Export
    st.sidebar.markdown("---")
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, index=False)
    processed_data = output.getvalue()

    st.sidebar.download_button(
        label="Download Results (Excel)",
        data=processed_data,
        file_name="tak_screening_results.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    st.sidebar.markdown("---")

    # Navigation and Index Management
    col_ctrl1, col_ctrl2, col_ctrl3 = st.columns([1, 3, 1])

    with col_ctrl1:
        if st.button("Previous Paper"):
            st.session_state.current_index = max(0, st.session_state.current_index - 1)

    with col_ctrl3:
        if st.button("Next Paper"):
            st.session_state.current_index = min(total_papers - 1, st.session_state.current_index + 1)

    # Jump to first pending
    if st.sidebar.button("Jump to Next Pending"):
        # Find first index where current user decision is empty
        pending_indices = df[df[current_user_col] == ""].index
        if not pending_indices.empty:
            # Find the first one that is >= current_index, else wrap around
            next_indices = pending_indices[pending_indices >= st.session_state.current_index]
            if not next_indices.empty:
                st.session_state.current_index = next_indices[0]
            else:
                 st.session_state.current_index = pending_indices[0]
            st.rerun()
        else:
            st.sidebar.info("No pending papers found!")

    # Conflict Navigation
    if st.sidebar.button("Jump to Next Conflict"):
        # Conflict: Both have decided, but decisions differ
        mask = (df["user 1"] != "") & (df["user 2"] != "") & (df["user 1"] != df["user 2"])
        conflict_indices = df[mask].index

        if not conflict_indices.empty:
            next_indices = conflict_indices[conflict_indices >= st.session_state.current_index]
            if not next_indices.empty:
                st.session_state.current_index = next_indices[0]
            else:
                 st.session_state.current_index = conflict_indices[0]
            st.rerun()
        else:
            st.sidebar.success("No conflicts found!")

    # Current Paper Display
    idx = st.session_state.current_index
    if 0 <= idx < total_papers:
        paper = df.iloc[idx]

        st.markdown("---")
        st.subheader(f"Paper {idx + 1}: {paper['Article Title']}")

        col_meta, col_abstract = st.columns([1, 2])

        with col_meta:
            st.markdown(f"**Authors:** {paper['Authors']}")
            st.markdown(f"**Year:** {paper['Publication Year']}")
            st.markdown(f"**DOI:** `{paper['DOI']}`")

            # DOI Enrichment
            if paper['DOI'] and str(paper['DOI']).lower() != "nan":
                with st.expander("Show Detailed Metadata (Crossref)", expanded=False):
                    with st.spinner("Fetching..."):
                        meta = fetch_doi_metadata(paper['DOI'])
                        if meta:
                            st.markdown(f"**Journal:** {meta.get('container-title', ['N/A'])[0]}")
                            st.markdown(f"**Publisher:** {meta.get('publisher', 'N/A')}")
                            st.markdown(f"**Type:** {meta.get('type', 'N/A')}")
                            # st.json(meta) # Debug
                        else:
                            st.warning("Metadata not found.")

        with col_abstract:
            st.markdown("**Abstract:**")
            st.info(paper['Abstract'] if pd.notna(paper['Abstract']) else "No Abstract Available")

        # Decision Section
        st.markdown("---")

        # Conflict Display
        u1_dec = paper["user 1"]
        u2_dec = paper["user 2"]
        if u1_dec and u2_dec and u1_dec != u2_dec:
            st.warning(f"⚠️ Conflict Detected! Reviewer 1: **{u1_dec}** vs Reviewer 2: **{u2_dec}**")
        elif u1_dec and u2_dec:
            st.info(f"Consensus: {u1_dec}")

        st.markdown(f"### Decision for {user}")

        current_decision = paper[current_user_col]
        if current_decision == "Accept":
            st.success(f"Current Decision: {current_decision}")
        elif current_decision == "Reject":
            st.error(f"Current Decision: {current_decision}")
        else:
            st.warning("Current Decision: Pending")

        col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 4])
        with col_btn1:
            if st.button("Accept", key=f"acc_{idx}", type="primary"):
                st.session_state.data.at[idx, current_user_col] = "Accept"
                # Auto-advance
                if idx < total_papers - 1:
                    st.session_state.current_index += 1
                st.rerun()

        with col_btn2:
            if st.button("Reject", key=f"rej_{idx}"):
                st.session_state.data.at[idx, current_user_col] = "Reject"
                # Auto-advance
                if idx < total_papers - 1:
                    st.session_state.current_index += 1
                st.rerun()

    else:
        st.error("Index out of bounds.")

else:
    st.write("Welcome to the TAK Screening Tool. Please upload a file to start.")
