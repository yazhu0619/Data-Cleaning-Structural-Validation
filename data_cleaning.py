
import pandas as pd
import numpy as np
import re

# Load original dataset
raw_df = pd.read_csv("data/retail_orders_raw.csv")

print("Original Dataset Shape:", raw_df.shape)
print("Original Duplicate Rows:", raw_df.duplicated().sum())

# Preserve original data
clean_df = raw_df.copy(deep=True)

# Remove exact duplicates
clean_df = clean_df.drop_duplicates()

# Standardize text and missing tokens
def normalize_text(value):
    if pd.isna(value):
        return np.nan

    value = re.sub(r"\s+", " ", str(value).strip())

    if value.lower() in ["", "na", "n/a", "null", "none", "nan", "-"]:
        return np.nan

    return value

for col in clean_df.columns:
    if clean_df[col].dtype == "object":
        clean_df[col] = clean_df[col].apply(normalize_text)

# Normalize city names
city_map = {
    "bangalore": "Bengaluru",
    "bengaluru": "Bengaluru",
    "madras": "Chennai",
    "chennai": "Chennai",
    "bombay": "Mumbai",
    "mumbai": "Mumbai",
    "calcutta": "Kolkata",
    "kolkata": "Kolkata"
}

for col in clean_df.columns:
    if "city" in col.lower():
        clean_df[col] = clean_df[col].apply(
            lambda x: city_map.get(str(x).lower(), str(x).title())
            if pd.notna(x) else x
        )

# Normalize dates
for col in clean_df.columns:
    if "date" in col.lower():
        clean_df[col] = pd.to_datetime(
            clean_df[col],
            errors="coerce",
            dayfirst=True
        ).dt.strftime("%Y-%m-%d")

# Normalize numeric columns
keywords = [
    "quantity", "qty", "price", "amount",
    "total", "tax", "discount", "stock", "sales"
]

for col in clean_df.columns:
    if any(word in col.lower() for word in keywords):
        values = (
            clean_df[col]
            .astype("string")
            .str.replace(",", "", regex=False)
            .str.replace("₹", "", regex=False)
            .str.replace("$", "", regex=False)
            .str.replace("%", "", regex=False)
        )
        clean_df[col] = pd.to_numeric(values, errors="coerce")

# Fill missing values for this standalone example
for col in clean_df.columns:
    if pd.api.types.is_numeric_dtype(clean_df[col]):
        median = clean_df[col].median()
        if pd.notna(median):
            clean_df[col] = clean_df[col].fillna(median)
    else:
        clean_df[col] = clean_df[col].fillna("Unknown")

# Final validation
print("\nFINAL VALIDATION")
print("Original Rows:", len(raw_df))
print("Cleaned Rows:", len(clean_df))
print("Remaining Duplicates:", clean_df.duplicated().sum())
print("Remaining Missing Values:", clean_df.isna().sum().sum())

# Export without changing the original file
clean_df.to_csv("data/retail_orders_cleaned.csv", index=False)

print("\nCleaned dataset saved successfully.")
