# DealScope — Kaggle Marketplace Price Comparison

A Python/Streamlit comparison app built from a **real Kaggle multi-marketplace price file**. It converts the wide marketplace columns into offer rows, groups them by SKU, identifies the lowest listed MRP, and exports the comparison results.

## Kaggle data source

- Dataset: [E-Commerce Sales Dataset](https://www.kaggle.com/datasets/thedevastator/unlock-profits-with-e-commerce-sales-data)
- Kaggle ref: `thedevastator/unlock-profits-with-e-commerce-sales-data`
- File used: `P  L March 2021.csv` (SKU, catalog/category, and marketplace MRP columns for Amazon, Amazon FBA, Flipkart, Ajio, Limeroad, Myntra, Paytm, and Snapdeal).
- Kaggle lists the dataset license as **Other**. Check the Kaggle card and original source terms before redistributing the CSV or using it commercially. Raw data is downloaded locally and is not included in this repository.

## Run it from a clean checkout

Requires Python 3.10+ and internet access for the initial dataset download.

```bash
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
python download_data.py
python analyze.py
streamlit run app.py
```

Open the Streamlit URL shown in the terminal. Filter by product category or restrict the view to SKUs whose prices differ across marketplaces. The page charts the selected lowest-price marketplace per SKU and provides a downloadable CSV.

`download_data.py` uses the Kaggle CLI to fetch only the selected CSV. Public dataset downloads currently work without an API token. The downloaded file is stored in `data/kaggle/` (ignored by Git). For a custom data directory, set `KAGGLE_DATA_DIR` before running `download_data.py`, `analyze.py`, or the app.

## Actual output from the imported Kaggle file

Completed run against the downloaded file:

- 1,330 source rows and 1,299 unique SKUs.
- Unpivoted to 10,350 non-empty SKU × marketplace price offers across 8 price columns.
- 266 SKUs have differing listed MRPs across marketplaces.
- Mean max-minus-min price spread among those 266 SKUs: **₹188.12**.

Lowest listed marketplace for SKUs with at least one usable price (ties are resolved deterministically):

| Marketplace | SKUs where selected as lowest |
|---|---:|
| Ajio | 1,179 |
| Amazon | 54 |
| Myntra | 48 |
| Flipkart | 6 |
| Limeroad | 6 |
| Snapdeal | 6 |

The other marketplace columns may tie the selected lowest value; the app picks one stable winner for a compact output. See `outputs/analysis_summary.json`, `outputs/lowest_price_marketplaces.csv`, and `outputs/best_offer_per_sku.csv` for the exported run results.

## Matching / recommendation logic

The Kaggle file provides a SKU, which is used as the exact product key; this avoids fuzzy title-matching guesses. The importer reshapes each marketplace's MRP column into an offer, removes blank/non-positive prices, and compares the lowest available listed MRP per SKU. Shipping, coupons, stock, current offers, and product ratings are not provided in this chosen file, so the result is a **historical listed-MRP comparison**, not a live deal recommendation.

## Files

- `download_data.py` — fetches the selected Kaggle file.
- `price_comparison/engine.py` — imports, normalizes, reshapes, and ranks offers.
- `analyze.py` — recreates the exported metrics and CSV outputs.
- `app.py` — Streamlit interface.
- `outputs/` — outputs generated from the completed Kaggle run.

## Accuracy note

This project uses a static Kaggle snapshot. It does not scrape Amazon/Flipkart or provide real-time pricing. Confirm prices directly with retailers before making a purchase.
