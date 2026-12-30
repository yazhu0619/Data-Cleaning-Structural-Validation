
import re
from io import BytesIO

import numpy as np
import pandas as pd


CITY_MAP = {
    "bangalore": "Bengaluru",
    "bengaluru": "Bengaluru",
    "madras": "Chennai",
    "chennai": "Chennai",
    "bombay": "Mumbai",
    "mumbai": "Mumbai",
    "calcutta": "Kolkata",
    "kolkata": "Kolkata",
    "new delhi": "Delhi",
    "delhi": "Delhi"
}

NUMERIC_KEYWORDS = (
    "quantity", "qty", "price", "amount",
    "total", "tax", "discount", "stock", "sales"
)


def load_dataset(file):
    name = file.name.lower()

    if name.endswith(".csv"):
        return pd.read_csv(file)

    if name.endswith(".xlsx"):
        return pd.read_excel(file)

    raise ValueError("Only CSV and XLSX files are supported.")


def profile_dataset(df):
    report = pd.DataFrame({
        "Column": df.columns,
        "Data Type": [str(df[c].dtype) for c in df.columns],
        "Missing Values": [int(df[c].isna().sum()) for c in df.columns],
        "Missing Percentage": [
            round(df[c].isna().mean() * 100, 2) for c in df.columns
        ],
        "Unique Values": [int(df[c].nunique()) for c in df.columns],
        "Duplicate Values": [int(df[c].duplicated().sum()) for c in df.columns]
    })

    summary = {
        "rows": len(df),
        "columns": len(df.columns),
        "exact_duplicates": int(df.duplicated().sum()),
        "missing_cells": int(df.isna().sum().sum())
    }

    return report, summary


def clean_text(value):
    if pd.isna(value):
        return np.nan

    value = re.sub(r"\s+", " ", str(value).strip())

    if value.lower() in ["", "na", "n/a", "null", "none", "nan", "-"]:
        return np.nan

    return value


def clean_dataset(df, missing_strategy="Keep and flag"):
    cleaned = df.copy(deep=True)
    original_rows = len(cleaned)
    log = []

    # 1. Remove exact duplicate records
    duplicate_count = int(cleaned.duplicated().sum())
    cleaned = cleaned.drop_duplicates().copy()

    log.append({
        "Problem": "Exact duplicate records",
        "Rule Applied": "Removed identical duplicate rows",
        "Rows Changed": duplicate_count
    })

    # 2. Standardize missing values
    missing_before = int(cleaned.isna().sum().sum())

    for col in cleaned.columns:
        cleaned[col] = cleaned[col].apply(clean_text)

    missing_after = int(cleaned.isna().sum().sum())

    log.append({
        "Problem": "Blank and inconsistent missing values",
        "Rule Applied": "Converted blank, NA, N/A, null and dash values to missing",
        "Rows Changed": max(0, missing_after - missing_before)
    })

    # 3. Normalize text and city names
    text_changes = 0

    for col in cleaned.columns:
        if cleaned[col].dtype == "object":
            before = cleaned[col].copy()

            if "city" in col.lower():
                cleaned[col] = cleaned[col].apply(
                    lambda x: CITY_MAP.get(str(x).strip().lower(), str(x).strip().title())
                    if pd.notna(x) else x
                )
            else:
                cleaned[col] = cleaned[col].apply(
                    lambda x: str(x).title() if pd.notna(x) else x
                )

            text_changes += int(
                (
                    before.fillna("").astype(str)
                    != cleaned[col].fillna("").astype(str)
                ).sum()
            )

    log.append({
        "Problem": "Inconsistent text and city spellings",
        "Rule Applied": "Standardized text case and common city variants",
        "Rows Changed": text_changes
    })

    # 4. Normalize date columns
    date_changes = 0

    for col in cleaned.columns:
        if "date" in col.lower() or "time" in col.lower():
            before = cleaned[col].copy()
            parsed = pd.to_datetime(
                cleaned[col], errors="coerce", dayfirst=True
            )
            cleaned[col] = parsed.dt.strftime("%Y-%m-%d")

            date_changes += int(
                (
                    before.fillna("").astype(str)
                    != cleaned[col].fillna("").astype(str)
                ).sum()
            )

    log.append({
        "Problem": "Inconsistent date formats",
        "Rule Applied": "Standardized recognized dates to YYYY-MM-DD",
        "Rows Changed": date_changes
    })

    # 5. Normalize numeric columns
    numeric_changes = 0

    for col in cleaned.columns:
        if any(word in col.lower() for word in NUMERIC_KEYWORDS):
            before = cleaned[col].copy()

            values = (
                cleaned[col]
                .astype("string")
                .str.replace(",", "", regex=False)
                .str.replace("₹", "", regex=False)
                .str.replace("$", "", regex=False)
                .str.replace("%", "", regex=False)
                .str.strip()
            )

            converted = pd.to_numeric(values, errors="coerce")

            numeric_changes += int(
                (
                    before.fillna("").astype(str)
                    != converted.fillna("").astype(str)
                ).sum()
            )

            cleaned[col] = converted

    log.append({
        "Problem": "Numeric format inconsistencies",
        "Rule Applied": "Removed common currency and separator symbols and converted numeric values",
        "Rows Changed": numeric_changes
    })

    # 6. Handle missing values
    missing_changes = 0

    if missing_strategy == "Fill numeric median and text Unknown":
        for col in cleaned.columns:
            count = int(cleaned[col].isna().sum())

            if pd.api.types.is_numeric_dtype(cleaned[col]):
                median = cleaned[col].median()

                if pd.notna(median):
                    cleaned[col] = cleaned[col].fillna(median)
                    missing_changes += count
            else:
                cleaned[col] = cleaned[col].fillna("Unknown")
                missing_changes += count

        rule = "Numeric values filled with median and text values filled with Unknown"

    elif missing_strategy == "Drop rows with missing values":
        before = len(cleaned)
        cleaned = cleaned.dropna().copy()
        missing_changes = before - len(cleaned)
        rule = "Dropped rows containing missing values"

    else:
        rule = "Retained missing values for review and reporting"

    log.append({
        "Problem": "Missing values",
        "Rule Applied": rule,
        "Rows Changed": missing_changes
    })

    # 7. Validate numeric ranges
    validation = []

    for col in cleaned.columns:
        if not pd.api.types.is_numeric_dtype(cleaned[col]):
            continue

        name = col.lower()
        invalid = pd.Series(False, index=cleaned.index)
        rule = None

        if any(x in name for x in ["quantity", "qty", "stock", "price", "amount", "total", "tax", "sales"]):
            invalid = cleaned[col].notna() & (cleaned[col] < 0)
            rule = "Value must be zero or greater"

        elif "discount" in name:
            invalid = cleaned[col].notna() & (
                (cleaned[col] < 0) | (cleaned[col] > 100)
            )
            rule = "Discount must be between 0 and 100"

        if rule:
            validation.append({
                "Column": col,
                "Validation Rule": rule,
                "Invalid Values": int(invalid.sum())
            })

    validation_df = pd.DataFrame(
        validation,
        columns=["Column", "Validation Rule", "Invalid Values"]
    )

    final_summary = {
        "Original Rows": original_rows,
        "Final Rows": len(cleaned),
        "Rows Removed": original_rows - len(cleaned),
        "Exact Duplicates Remaining": int(cleaned.duplicated().sum()),
        "Missing Cells Remaining": int(cleaned.isna().sum().sum()),
        "Range Validation Errors": (
            int(validation_df["Invalid Values"].sum())
            if not validation_df.empty else 0
        )
    }

    log_df = pd.DataFrame(
        log,
        columns=["Problem", "Rule Applied", "Rows Changed"]
    )

    return cleaned, log_df, validation_df, final_summary


def make_excel_bytes(raw_df, clean_df, log_df, profile_df, validation_df):
    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        raw_df.to_excel(writer, sheet_name="Raw Data", index=False)
        clean_df.to_excel(writer, sheet_name="Clean Data", index=False)
        profile_df.to_excel(writer, sheet_name="Profile", index=False)
        log_df.to_excel(writer, sheet_name="Cleaning Log", index=False)
        validation_df.to_excel(writer, sheet_name="Validation", index=False)

    output.seek(0)
    return output.getvalue()
