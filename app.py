
import streamlit as st
import pandas as pd

from cleaner import (
    load_dataset,
    profile_dataset,
    clean_dataset,
    make_excel_bytes
)

st.set_page_config(
    page_title="DATAFORGE",
    page_icon="🧹",
    layout="wide"
)

st.title("🧹 DATAFORGE")
st.subheader("Smart Data Cleaning & Structural Validation Platform")
st.write("An intelligent platform to profile, clean and validate messy datasets.")

uploaded_file = st.sidebar.file_uploader(
    "Upload your dataset",
    type=["csv", "xlsx"]
)

if uploaded_file is None:
    st.info("Upload retail_orders_raw.csv or an Excel dataset to start.")
    st.stop()

try:
    raw_df = load_dataset(uploaded_file)
except Exception as error:
    st.error(f"File loading error: {error}")
    st.stop()

if raw_df.empty:
    st.error("The uploaded dataset is empty.")
    st.stop()

profile, summary = profile_dataset(raw_df)

st.success("Dataset uploaded successfully!")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Rows", summary["rows"])
c2.metric("Total Columns", summary["columns"])
c3.metric("Duplicates", summary["exact_duplicates"])
c4.metric("Missing Cells", summary["missing_cells"])

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Raw Dataset",
    "Data Profile",
    "Cleaning",
    "Validation",
    "Cleaning Log"
])

with tab1:
    st.header("Original Dataset")
    st.dataframe(raw_df, use_container_width=True)

with tab2:
    st.header("Dataset Quality Report")
    st.dataframe(profile, use_container_width=True)

    st.subheader("Missing Values")
    st.bar_chart(profile.set_index("Column")["Missing Values"])

with tab3:
    st.header("Data Cleaning")

    strategy = st.selectbox(
        "Missing Value Handling",
        [
            "Keep and flag",
            "Fill numeric median and text Unknown",
            "Drop rows with missing values"
        ]
    )

    if st.button("Start Data Cleaning", type="primary"):
        cleaned, log, validation, final_summary = clean_dataset(
            raw_df, strategy
        )

        st.session_state["cleaned"] = cleaned
        st.session_state["log"] = log
        st.session_state["validation"] = validation
        st.session_state["final_summary"] = final_summary

    if "cleaned" in st.session_state:
        st.success("Cleaning completed successfully!")

        st.subheader("Cleaned Dataset")
        st.dataframe(st.session_state["cleaned"], use_container_width=True)

        st.download_button(
            "Download Cleaned CSV",
            data=st.session_state["cleaned"].to_csv(index=False).encode("utf-8"),
            file_name="retail_orders_cleaned.csv",
            mime="text/csv"
        )

with tab4:
    st.header("Structural Validation")

    if "final_summary" in st.session_state:
        for key, value in st.session_state["final_summary"].items():
            st.write(f"**{key}:** {value}")

        st.subheader("Range Validation")
        st.dataframe(
            st.session_state["validation"],
            use_container_width=True
        )

        if st.session_state["final_summary"]["Exact Duplicates Remaining"] == 0:
            st.success("No exact duplicate rows remain.")

        if st.session_state["final_summary"]["Range Validation Errors"] == 0:
            st.success("No numeric range errors detected.")

    else:
        st.info("Run data cleaning first.")

with tab5:
    st.header("Cleaning Activity Log")

    if "log" in st.session_state:
        st.dataframe(st.session_state["log"], use_container_width=True)

        st.download_button(
            "Download Cleaning Log",
            data=st.session_state["log"].to_csv(index=False).encode("utf-8"),
            file_name="cleaning_log.csv",
            mime="text/csv"
        )
    else:
        st.info("Cleaning log will appear after cleaning.")

if "cleaned" in st.session_state:
    st.divider()
    st.header("Download Complete Excel Report")

    excel_file = make_excel_bytes(
        raw_df,
        st.session_state["cleaned"],
        st.session_state["log"],
        profile,
        st.session_state["validation"]
    )

    st.download_button(
        "Download DATAFORGE Excel Report",
        data=excel_file,
        file_name="DATAFORGE_Report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

st.divider()
st.caption("DATAFORGE | Smart Data Cleaning & Structural Validation")
