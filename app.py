import ollama
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Shop Assistant", page_icon="🛒")

# colours
st.markdown("""
<style>
.banner {background: linear-gradient(90deg, #7C3AED, #EC4899); color: white;
         padding: 24px; border-radius: 16px; text-align: center;
         font-size: 32px; font-weight: bold; margin-bottom: 20px;}
.card {color: white; padding: 16px; border-radius: 12px; margin-bottom: 16px;}
[data-testid="stFormSubmitButton"] button {background: #EC4899; color: white; border: none;}
</style>
<div class="banner">🛒 Shop Assistant</div>
""", unsafe_allow_html=True)

@st.cache_data
def load_orders():
    return pd.read_excel("orders.xlsx", dtype=str)

orders = load_orders()
DEMO_PASSWORD = "shop123"

# ---------- Step 1: sign in ----------
if "user" not in st.session_state:
    with st.form("signin"):
        st.subheader("🔐 Sign in")
        name = st.text_input("Full name")
        password = st.text_input("Password", type="password")
        submit = st.form_submit_button("Sign in")

    if submit:
        match = orders[orders["Customer"].str.lower() == name.strip().lower()]
        if not match.empty and password == DEMO_PASSWORD:
            st.session_state.user = match.iloc[0]["Customer"]
            st.rerun()
        else:
            st.error("Wrong name or password")
    st.stop()

user = st.session_state.user
my_orders = orders[orders["Customer"] == user]

st.sidebar.success(f"Signed in as {user}")
if st.sidebar.button("Sign out"):
    st.session_state.clear()
    st.rerun()

# ---------- Step 2: enter order ID ----------
st.sidebar.write("Your orders:", ", ".join(my_orders["Order ID"]))
order_id = st.sidebar.text_input("Enter Order ID").strip().upper()

row = my_orders[my_orders["Order ID"] == order_id]
if row.empty:
    st.info("👈 Enter one of your order IDs to start chatting.")
    st.stop()

order = row.iloc[0]

colors = {"Delivered": "#16A34A", "Shipped": "#2563EB", "Processing": "#D97706",
          "Returned": "#7C3AED", "Cancelled": "#DC2626"}
st.markdown(f"""<div class="card" style="background:{colors.get(order['Status'], '#475569')}">
<b>{order_id}</b> · {order['Product']} × {order['Qty']}<br>
Status: <b>{order['Status']}</b> · Total: ₹{order['Total']}</div>""",
            unsafe_allow_html=True)

# ---------- Step 3: chat ----------
if st.session_state.get("order_id") != order_id:
    st.session_state.order_id = order_id
    st.session_state.messages = []

for msg in st.session_state.messages:
    st.chat_message(msg["role"]).write(msg["content"])

question = st.chat_input("e.g. Where is my order?")

if question:
    st.chat_message("user").write(question)
    st.session_state.messages.append({"role": "user", "content": question})

    system_prompt = f"""You are a friendly shop support assistant. Reply in 1 or 2 short sentences.

Facts about the customer's order:
- Order ID: {order_id}
- Current status: {order['Status']}
- Ordered on: {order['Order Date'].split()[0]}
- Product: {order['Product']}, quantity {order['Qty']}
- Total: Rs. {order['Total']}
- Payment method: {order['Payment']}
- Delivery date, tracking number and return policy: not available

If asked where the order is, reply: "Your order is currently <status>." using the current status. Do not apologise.
You cannot cancel orders or give refunds. Do not invent anything."""

    with st.spinner("Typing..."):
        response = ollama.chat(
            model="llama3.2",
            options={"temperature": 0},
            messages=[{"role": "system", "content": system_prompt}]
            + st.session_state.messages[-6:],
        )

    answer = response["message"]["content"]
    st.chat_message("assistant").write(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer})