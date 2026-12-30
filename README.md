
# DATAFORGE

## Smart Data Cleaning & Structural Validation Platform

DATAFORGE is a Python-based application that identifies, cleans and validates inconsistent datasets.

## Features

- CSV and Excel upload
- Dataset profiling
- Missing-value identification
- Duplicate detection and removal
- Text and whitespace normalization
- City spelling normalization
- Date standardization
- Numeric format normalization
- Missing-value handling
- Numeric range validation
- Cleaning activity log
- CSV and Excel report downloads

## Technologies

- Python
- Streamlit
- Pandas
- NumPy
- OpenPyXL

## Installation

Install dependencies:

    pip install -r requirements.txt

## Dataset

Place the assignment-provided retail_orders_raw.csv inside the data folder.

The dataset must contain at least 500 rows.

Dataset source: Add the original dataset source or public dataset URL here.

## Run

    streamlit run app.py

## Output

The downloadable Excel workbook contains:

1. Raw Data
2. Clean Data
3. Profile
4. Cleaning Log
5. Validation

The original raw dataset is preserved and is never overwritten.
