from pathlib import Path
import os
import streamlit as st
from price_comparison.engine import KAGGLE_FILENAME, load_kaggle_offers, compare_offers

st.set_page_config(page_title="DealScope · Kaggle Price Comparison", page_icon="🛍️", layout="wide")
st.title("🛍️ DealScope")
st.caption("Compare historic marketplace MRP by SKU using a real Kaggle multi-store price sheet.")
data_path = Path(os.environ.get("KAGGLE_DATA_DIR", Path(__file__).parent / "data" / "kaggle")) / KAGGLE_FILENAME

if not data_path.exists():
    st.warning("Kaggle data has not been downloaded yet.")
    st.code("pip install -r requirements.txt\npython download_data.py\npython analyze.py\nstreamlit run app.py", language="bash")
    st.markdown("Source dataset: [E-Commerce Sales Dataset on Kaggle](https://www.kaggle.com/datasets/thedevastator/unlock-profits-with-e-commerce-sales-data). The selected file is `P  L March 2021.csv`.")
    st.stop()

try:
    offers = load_kaggle_offers(data_path)
    categories = ["All categories"] + sorted(offers["category"].dropna().astype(str).unique().tolist())
    with st.sidebar:
        st.header("Filters")
        category = st.selectbox("Category", categories)
        cap = st.number_input("Maximum marketplace MRP (₹)", min_value=0, value=0, step=500, help="0 means no cap")
        only_differences = st.checkbox("Only SKUs with a price difference across stores", value=True)
        st.caption(f"Imported Kaggle file: `{data_path.name}`")
    results = compare_offers(offers, max_price=cap or None, category=category, only_differences=only_differences)
    all_skus = offers["sku"].nunique()
    varied_skus = offers.groupby("sku")["landed_price"].nunique().gt(1).sum()
    c1, c2, c3 = st.columns(3)
    c1.metric("Kaggle SKUs", f"{all_skus:,}")
    c2.metric("Imported offers", f"{len(offers):,}")
    c3.metric("SKUs with cross-store price differences", f"{varied_skus:,}")
    st.caption("Historical Kaggle data, not live quotes. The source file does not include current availability, shipping, coupons, or ratings.")
    if results.empty:
        st.info("No offers match these filters.")
    else:
        best = results[results["best_deal"]].sort_values(["category", "sku"])
        left, right = st.columns([1.05, 1])
        with left:
            st.subheader("Lowest listed MRP by marketplace")
            counts = best["store"].value_counts().rename_axis("Marketplace").to_frame("SKUs with lowest price")
            st.bar_chart(counts)
        with right:
            st.subheader("Best price per SKU")
            best_display = best[["sku", "category", "catalog", "store", "landed_price"]].rename(columns={"sku":"SKU", "category":"Category", "catalog":"Catalog", "store":"Lowest marketplace", "landed_price":"Listed MRP (₹)"})
            st.dataframe(best_display, use_container_width=True, hide_index=True)
        st.subheader("All matching Kaggle offers")
        display = results[["sku", "category", "catalog", "store", "landed_price", "best_deal"]].rename(columns={"sku":"SKU", "category":"Category", "catalog":"Catalog", "store":"Marketplace", "landed_price":"Listed MRP (₹)", "best_deal":"Lowest for this SKU"})
        st.dataframe(display, use_container_width=True, hide_index=True)
        st.download_button("Download filtered comparison CSV", display.to_csv(index=False).encode("utf-8"), "kaggle-price-comparison.csv", "text/csv")
except Exception as exc:
    st.error(f"Could not process the Kaggle file: {exc}")

with st.expander("How the comparison works and source notes"):
    st.markdown("""The Kaggle CSV stores marketplace prices as separate columns. The project reshapes those columns into one offer per `SKU × marketplace`, cleans price values, groups by SKU, then selects the lowest available listed MRP. `Amazon FBA` is kept as a separate offer source. This is a static dataset snapshot; it is not a live scraper or a real-time recommendation. Kaggle lists the dataset license as `Other`; check the source and original-data terms before redistributing data or using it commercially.""")
