"""Import the Kaggle multi-store SKU price sheet, normalize it, and rank offers."""
from __future__ import annotations
import re
from pathlib import Path
from typing import Any
import pandas as pd

KAGGLE_DATASET_REF = "thedevastator/unlock-profits-with-e-commerce-sales-data"
KAGGLE_FILENAME = "P  L March 2021.csv"
PRICE_COLUMNS = {
    "Amazon MRP": "Amazon",
    "Amazon FBA MRP": "Amazon FBA",
    "Flipkart MRP": "Flipkart",
    "Ajio MRP": "Ajio",
    "Limeroad MRP": "Limeroad",
    "Myntra MRP": "Myntra",
    "Paytm MRP": "Paytm",
    "Snapdeal MRP": "Snapdeal",
}
REQUIRED = {"title", "store", "price"}

def clean_key(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value).lower()).strip()

def load_kaggle_offers(path: str | Path) -> pd.DataFrame:
    """Convert Kaggle's wide per-SKU platform-price table to long offer records."""
    source = pd.read_csv(path)
    needed = {"Sku", "Category", *PRICE_COLUMNS.keys()}
    missing = needed - set(source.columns)
    if missing:
        raise ValueError("Kaggle CSV is missing expected columns: " + ", ".join(sorted(missing)))
    id_cols = [c for c in ["Sku", "Category", "Catalog", "Weight"] if c in source.columns]
    long = source.melt(id_vars=id_cols, value_vars=list(PRICE_COLUMNS), var_name="price_column", value_name="price")
    long["price"] = pd.to_numeric(long["price"].astype(str).str.replace(",", "", regex=False).str.replace("₹", "", regex=False).str.strip(), errors="coerce")
    long = long[long["price"].notna() & (long["price"] > 0)].copy()
    long["store"] = long["price_column"].map(PRICE_COLUMNS)
    long["title"] = long.apply(lambda r: f"{r['Category']} · {r.get('Catalog', '')} · SKU {r['Sku']}", axis=1)
    long["catalog_key"] = long["Sku"].astype(str).str.strip()
    long["shipping"] = 0.0
    long["rating"] = 0.0
    long["review_count"] = 0
    long["currency"] = "INR"
    long["url"] = ""
    long["dataset_source"] = KAGGLE_DATASET_REF
    long = long.rename(columns={"Sku": "sku", "Category": "category", "Catalog": "catalog"})
    return prepare_offers(long)

def prepare_offers(rows: list[dict] | pd.DataFrame) -> pd.DataFrame:
    df = pd.DataFrame(rows).copy()
    missing = REQUIRED - set(df.columns)
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(sorted(missing)))
    for col, default in (("shipping", 0), ("rating", 0), ("url", ""), ("catalog_key", ""), ("currency", "INR"), ("review_count", 0)):
        if col not in df:
            df[col] = default
    for col in ("price", "shipping", "rating", "review_count"):
        df[col] = pd.to_numeric(df[col].astype(str).str.replace(",", "", regex=False).str.replace("₹", "", regex=False), errors="coerce").fillna(0)
    df["landed_price"] = (df["price"] + df["shipping"]).round(2)
    df["catalog_key"] = df.apply(lambda r: str(r["catalog_key"]).strip() if pd.notna(r["catalog_key"]) and str(r["catalog_key"]).strip() else clean_key(r["title"]), axis=1)
    df["title"] = df["title"].astype(str)
    df["store"] = df["store"].astype(str)
    return df.reset_index(drop=True)

def compare_offers(rows: list[dict] | pd.DataFrame, max_price: float | None = None, store: str | None = None, category: str | None = None, only_differences: bool = False) -> pd.DataFrame:
    df = prepare_offers(rows)
    if max_price is not None:
        df = df[df["landed_price"] <= max_price]
    if store and store != "All marketplaces":
        df = df[df["store"].str.casefold() == store.casefold()]
    if category and category != "All categories" and "category" in df:
        df = df[df["category"].astype(str) == category]
    if only_differences and not df.empty:
        spread = df.groupby("catalog_key")["landed_price"].agg(lambda x: x.max() - x.min())
        df = df[df["catalog_key"].isin(spread[spread > 0].index)]
    if df.empty:
        return df
    median_price = max(float(df["landed_price"].median()), 1.0)
    # Value score is price-led. Kaggle's selected sheet has no rating or shipping columns.
    df["value_score"] = 1.0 / (1.0 + df["landed_price"] / median_price)
    df["best_deal"] = False
    tied = df.sort_values(["catalog_key", "landed_price", "store"])
    winner_indices = tied.groupby("catalog_key")["landed_price"].idxmin()
    df.loc[winner_indices, "best_deal"] = True
    return df.sort_values(["catalog_key", "value_score", "store"], ascending=[True, False, True]).reset_index(drop=True)
