"""Run the Kaggle data cleaning/comparison pipeline and export real outputs."""
from pathlib import Path
import os
import json
import pandas as pd
from price_comparison.engine import KAGGLE_FILENAME, load_kaggle_offers, compare_offers

ROOT = Path(__file__).parent
DATA = Path(os.environ.get("KAGGLE_DATA_DIR", ROOT / "data" / "kaggle")) / KAGGLE_FILENAME
OUT = ROOT / "outputs"

def main():
    if not DATA.exists():
        raise SystemExit("Kaggle CSV missing. Run `python download_data.py` first.")
    offers = load_kaggle_offers(DATA)
    ranked = compare_offers(offers)
    best = ranked[ranked["best_deal"]].copy()
    marketplace_summary = best.groupby("store").agg(skus_with_lowest_mrp=("sku", "nunique"), mean_lowest_mrp=("landed_price", "mean")).sort_values("skus_with_lowest_mrp", ascending=False).reset_index()
    per_sku = offers.groupby("sku")["landed_price"].agg(["min", "max", "nunique"])
    varied = per_sku[per_sku["nunique"] > 1]
    output = {
        "source": "Kaggle E-Commerce Sales Dataset / P  L March 2021.csv",
        "dataset_ref": "thedevastator/unlock-profits-with-e-commerce-sales-data",
        "input_rows": int(pd.read_csv(DATA).shape[0]),
        "unique_skus": int(offers["sku"].nunique()),
        "skus_with_at_least_one_usable_price": int(offers["sku"].nunique()),
        "offer_rows_after_unpivot": int(len(offers)),             
        "marketplaces": sorted(offers["store"].unique().tolist()),
        "skus_with_marketplace_price_differences": int(len(varied)),
        "average_spread_for_different_skus_inr": round(float((varied["max"] - varied["min"]).mean()), 2),
        "currency": "INR",
        "note": "Historical Kaggle values, not current retail quotes."
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "analysis_summary.json").write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    marketplace_summary.to_csv(OUT / "lowest_price_marketplaces.csv", index=False)
    best[["sku", "category", "catalog", "store", "landed_price"]].rename(columns={"landed_price":"lowest_listed_mrp_inr"}).to_csv(OUT / "best_offer_per_sku.csv", index=False)
    print(json.dumps(output, ensure_ascii=False, indent=2))
    print("\nLowest listed price counts:")
    print(marketplace_summary.to_string(index=False))
    print(f"\nSaved analysis_summary.json, lowest_price_marketplaces.csv, best_offer_per_sku.csv in {OUT}")

if __name__ == "__main__":
    main()
