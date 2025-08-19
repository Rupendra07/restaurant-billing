import streamlit as st
import pandas as pd
from pathlib import Path
from utils.db_utils import init_db, upsert_menu_from_csv, list_menu, insert_order
from utils.calculator import compute_line_total, compute_bill

DB_PATH = Path(__file__).resolve().parents[1] / "db" / "restaurant.db"

st.set_page_config(page_title="Restaurant Billing", page_icon="🍽️", layout="wide")
st.title("Restaurant Billing Software")

# DB init
conn = init_db(DB_PATH)

# Admin: Upload/refresh menu
with st.expander("📥 Admin: Upload/Refresh Menu (CSV: item_name, category, price, gst)"):
    file = st.file_uploader("Upload menu.csv", type=['csv'])
    if file is not None:
        # Save and load
        tmp = Path("uploaded_menu.csv")
        with open(tmp, "wb") as f:
            f.write(file.getbuffer())
        upsert_menu_from_csv(conn, tmp)
        st.success("Menu updated!")
    st.dataframe(pd.DataFrame(list_menu(conn)))

st.divider()

col1, col2 = st.columns(2)
with col1:
    mode = st.radio("Order Mode", ["DINE_IN", "TAKEAWAY"])
    payment_method = st.selectbox("Payment Method", ["CASH","UPI","CARD","OTHER"])
    discount_pct = st.number_input("Discount (%)", min_value=0.0, max_value=100.0, value=0.0, step=1.0)

menu = list_menu(conn)
menu_df = pd.DataFrame(menu)

st.subheader("🧾 Build Order")
if menu_df.empty:
    st.warning("Menu is empty. Upload menu.csv in Admin section above.")
else:
    # Select items and quantities
    selected = st.multiselect("Select Items", options=menu_df['item_name'].tolist())
    order_items = []
    if selected:
        for name in selected:
            row = menu_df[menu_df['item_name']==name].iloc[0]
            qty = st.number_input(f"Qty — {name} (₹{row['price']})", min_value=1, max_value=50, value=1, step=1)
            s, g, t = compute_line_total(row['price'], qty, row['gst'])
            order_items.append({
                'item_name': name,
                'price': float(row['price']),
                'gst': float(row['gst']),
                'qty': int(qty),
                'line_subtotal': round(s,2),
                'line_gst': round(g,2),
                'line_total': round(t,2)
            })
    else:
        st.info("No item selected.")

    bill = compute_bill(order_items, discount_pct=discount_pct)
    st.markdown("### 💸 Bill Summary")
    st.json({
        'items': order_items,
        **bill
    })

    # Save / export
    if st.button("✅ Complete & Save Bill"):
        if not order_items:
            st.error("Cannot save: No item selected.")
        else:
            order_id = insert_order(conn, mode, payment_method, bill, order_items)
            st.success(f"Bill saved! Order ID: {order_id}")
            # Exports
            bill_df = pd.DataFrame(order_items)
            bill_df.to_csv(f"bill_{order_id}.csv", index=False)
            with open(f"bill_{order_id}.json","w") as f:
                import json
                json.dump({'order_id':order_id,'mode':mode,'payment_method':payment_method,'bill':bill,'items':order_items}, f, indent=2)
            st.download_button("⬇️ Download Bill (CSV)", data=bill_df.to_csv(index=False), file_name=f"bill_{order_id}.csv")
            st.download_button("⬇️ Download Bill (JSON)", data=open(f"bill_{order_id}.json","r").read(), file_name=f"bill_{order_id}.json")

st.divider()
st.caption("Tip: Use the Admin expander to upload a fresh menu anytime.")
