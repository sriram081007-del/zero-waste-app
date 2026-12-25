import hashlib
import sqlite3
from datetime import date, datetime
import pandas as pd
import streamlit as st

# --- Page Config ---
st.set_page_config(
    page_title="ShelfLife — Zero-Waste Tracker & Food Donation",
    page_icon="🌿",
    layout="wide"
)

# --- Custom CSS (ShelfLife Google Stitch Theme) ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@600;700&family=Commissioner:wght@400;600&display=swap');

html, body, [class*="css"] {
    font-family: 'Commissioner', sans-serif;
    background-color: #F0FCF4;
    color: #131E19;
}

h1, h2, h3, .brand-title {
    font-family: 'Bricolage Grotesque', sans-serif !important;
    color: #0E623A !important;
}

/* Auth Card Header */
.auth-header {
    text-align: center;
    margin-bottom: 1.5rem;
}
.eco-badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 52px;
    height: 52px;
    border-radius: 9999px;
    background-color: #C8E0D1;
    color: #0B3B2E;
    font-size: 26px;
    margin-bottom: 0.5rem;
}
.brand-title {
    font-size: 32px;
    font-weight: 700;
    margin: 0;
    letter-spacing: -0.4px;
}
.brand-sub {
    color: #3F4941;
    font-size: 14px;
    margin-top: 4px;
}

/* Input fields (Stitch soft sage style) */
div[data-baseweb="input"] > div {
    background-color: #C8E0D1 !important;
    border: none !important;
    border-radius: 12px !important;
}
div[data-baseweb="input"] input {
    color: #0B3B2E !important;
}

/* Primary Buttons */
div.stButton > button, div.stFormSubmitButton > button {
    background-color: #0E623A !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 9999px !important;
    padding: 0.5rem 1.1rem !important;
    font-weight: 600 !important;
    transition: all 0.15s ease-out;
}
div.stButton > button:hover, div.stFormSubmitButton > button:hover {
    background-color: #004828 !important;
}
</style>
""", unsafe_allow_html=True)

# --- Database Setup (SQLite) ---
conn = sqlite3.connect("shelflife.db", check_same_thread=False)
c = conn.cursor()

c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password_hash TEXT,
        role TEXT DEFAULT 'Donor'
    )
""")

c.execute("""
    CREATE TABLE IF NOT EXISTS items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_email TEXT,
        name TEXT,
        category TEXT,
        quantity TEXT,
        qty_num INTEGER DEFAULT 1,
        zone TEXT DEFAULT 'Fridge',
        expiry_date TEXT,
        status TEXT DEFAULT 'active'
    )
""")

c.execute("""
    CREATE TABLE IF NOT EXISTS donations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_name TEXT,
        quantity TEXT,
        food_type TEXT,
        location TEXT,
        cooked_time TEXT,
        channel TEXT DEFAULT 'Neighbors',
        pickup_window TEXT DEFAULT '5–8 PM',
        status TEXT DEFAULT 'Available'
    )
""")
conn.commit()

# --- Helpers ---
def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()

def get_expiry_badge(exp_date_str):
    exp_date = datetime.strptime(exp_date_str, "%Y-%m-%d").date()
    days_left = (exp_date - date.today()).days
    if days_left < 0:
        return f"⚫ Expired ({abs(days_left)}d ago)", days_left
    elif days_left <= 2:
        return f"🔴 Urgent ({days_left}d left)", days_left
    elif days_left <= 5:
        return f"🟡 Use Soon ({days_left}d left)", days_left
    else:
        return f"🟢 Safe ({days_left}d left)", days_left

# --- Session State ---
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user_name = ""
    st.session_state.user_email = ""
    st.session_state.user_role = "Donor"

# ==================== AUTH PAGE (SHELFLIFE DESIGN) ====================
if not st.session_state.logged_in:
    _, center_col, _ = st.columns([1, 1.3, 1])
    with center_col:
        st.markdown("""
        <div class="auth-header">
            <div class="eco-badge">🌿</div>
            <h1 class="brand-title">Welcome back</h1>
            <p class="brand-sub">Sign in to your ShelfLife account</p>
        </div>
        """, unsafe_allow_html=True)

        with st.container(border=True):
            auth_tab1, auth_tab2 = st.tabs(["Sign In", "Create an account"])

            # --- SIGN IN ---
            with auth_tab1:
                with st.form("login_form"):
                    email = st.text_input("Email address", placeholder="maya@oakstreetkitchen.org")
                    password = st.text_input("Password", type="password", placeholder="Enter your password")
                    login_btn = st.form_submit_button("Sign in", use_container_width=True)

                    if login_btn:
                        if not email or "@" not in email:
                            st.error("Please enter a valid email address.")
                        elif not password or len(password) < 6:
                            st.error("Password must be at least 6 characters.")
                        else:
                            row = c.execute(
                                "SELECT name, email, role FROM users WHERE email=? AND password_hash=?",
                                (email.strip().lower(), hash_password(password))
                            ).fetchone()
                            if row:
                                st.session_state.logged_in = True
                                st.session_state.user_name = row[0]
                                st.session_state.user_email = row[1]
                                st.session_state.user_role = row[2]
                                st.rerun()
                            else:
                                st.error("Invalid email or password. New to ShelfLife? Switch to 'Create an account'.")

            # --- SIGN UP ---
            with auth_tab2:
                with st.form("signup_form"):
                    new_name = st.text_input("Full Name", placeholder="Sriram M")
                    new_email = st.text_input("Email address", placeholder="you@example.com")
                    new_role = st.selectbox("Account Type", ["Donor (Hostel/Home)", "NGO / Volunteer"])
                    new_pw = st.text_input("Password (min 6 chars)", type="password")
                    signup_btn = st.form_submit_button("Create account", use_container_width=True)

                    if signup_btn:
                        if not new_name or not new_email or "@" not in new_email or len(new_pw) < 6:
                            st.error("Fill all fields properly (password min 6 chars).")
                        else:
                            try:
                                c.execute(
                                    "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
                                    (new_name.strip(), new_email.strip().lower(), hash_password(new_pw), new_role)
                                )
                                conn.commit()
                                st.success("Account created! Switch to 'Sign In' tab to continue.")
                            except sqlite3.IntegrityError:
                                st.error("This email is already registered.")
    st.stop()

# ==================== MAIN APP (AFTER LOGIN) ====================
top_l, top_r = st.columns([4, 1])
with top_l:
    st.title("🌿 ShelfLife — Zero-Waste Expiry Tracker & Donation")
    st.caption(f"Logged in as **{st.session_state.user_name}** ({st.session_state.user_role})")
with top_r:
    st.write("")
    if st.button("Log out"):
        st.session_state.logged_in = False
        st.rerun()

tab1, tab2, tab3, tab4 = st.tabs([
    "📦 My Food Inventory",
    "🤝 Share & Dispatch",
    "🍳 Rescue Recipes",
    "📊 Impact Dashboard"
])

# ---------------- TAB 1: PANTRY & EXPIRY TRACKER ----------------
with tab1:
    st.subheader("📦 Today's pantry")

    venue = st.radio(
        "Venue type",
        ["🏠 House", "🍽️ Dining", "🏨 Hotel", "🏪 Market"],
        horizontal=True,
        label_visibility="collapsed"
    )

    with st.expander("➕ Add new pantry item", expanded=False):
        with st.form("add_item_form", clear_on_submit=True):
            fc1, fc2 = st.columns(2)
            with fc1:
                name = st.text_input("Item Name", placeholder="e.g., Barista Oat Milk")
                category = st.selectbox("Category", ["Dairy", "Bakery", "Vegetables", "Cooked Food", "Packaged"])
                zone = st.selectbox("Storage Zone", ["Fridge", "Pantry", "Freezer"])
            with fc2:
                quantity = st.text_input("Unit / Size", placeholder="e.g., 946 ml carton")
                qty_num = st.number_input("Quantity Count", min_value=1, value=1, step=1)
                expiry = st.date_input("Expiry Date", min_value=date.today())

            submitted = st.form_submit_button("Add to Pantry", use_container_width=True)
            if submitted and name and quantity:
                c.execute(
                    "INSERT INTO items (user_email, name, category, quantity, qty_num, zone, expiry_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (st.session_state.user_email, name.strip(), category, quantity.strip(), int(qty_num), zone, expiry.strftime("%Y-%m-%d"))
                )
                conn.commit()
                st.toast(f"Added '{name}' to {zone}!", icon="✅")
                st.rerun()

    rows = c.execute(
        "SELECT id, name, category, quantity, qty_num, zone, expiry_date FROM items WHERE status='active' AND user_email=? ORDER BY expiry_date ASC",
        (st.session_state.user_email,)
    ).fetchall()

    pantry_items = []
    for r in rows:
        _, days_left = get_expiry_badge(r[6])
        if days_left <= 0:
            bg, fg, lbl = "#FFDAD5", "#930009", "Today"
        elif days_left <= 2:
            bg, fg, lbl = "#FFE8C2", "#4D2C00", f"{days_left}d left"
        else:
            bg, fg, lbl = "#D3F4E8", "#0B3B2E", f"{days_left}d left"

        pantry_items.append({
            "key": f"db_{r[0]}", "db_id": r[0],
            "name": r[1], "category": r[2], "meta": f"{r[5]} · {r[3]}",
            "qty": r[4], "zone": r[5], "urgent": days_left <= 0,
            "badge_lbl": lbl, "badge_bg": bg, "badge_fg": fg
        })

    if "demo_pantry" not in st.session_state:
        st.session_state.demo_pantry = [
            {"key": "p1", "db_id": None, "name": "Barista Oat Milk", "category": "Dairy", "meta": "Fridge · 946 ml carton", "qty": 1, "zone": "Fridge", "urgent": True, "badge_lbl": "Today", "badge_bg": "#FFDAD5", "badge_fg": "#930009"},
            {"key": "p2", "db_id": None, "name": "Heirloom Tomatoes", "category": "Vegetables", "meta": "Pantry counter · 450 g", "qty": 3, "zone": "Pantry", "urgent": True, "badge_lbl": "Today", "badge_bg": "#FFDAD5", "badge_fg": "#930009"},
            {"key": "p3", "db_id": None, "name": "Sourdough Boule", "category": "Bakery", "meta": "Pantry breadbox · ½ loaf", "qty": 1, "zone": "Pantry", "urgent": False, "badge_lbl": "1d left", "badge_bg": "#FFE8C2", "badge_fg": "#4D2C00"},
            {"key": "p4", "db_id": None, "name": "Firm Organic Tofu", "category": "Packaged", "meta": "Fridge · 396 g pack", "qty": 2, "zone": "Fridge", "urgent": False, "badge_lbl": "2d left", "badge_bg": "#FFE8C2", "badge_fg": "#4D2C00"},
            {"key": "p5", "db_id": None, "name": "Baby Spinach", "category": "Vegetables", "meta": "Fridge crisper · 140 g", "qty": 1, "zone": "Fridge", "urgent": False, "badge_lbl": "5d left", "badge_bg": "#D3F4E8", "badge_fg": "#0B3B2E"},
            {"key": "p6", "db_id": None, "name": "Edamame Pods", "category": "Packaged", "meta": "Freezer · 500 g bag", "qty": 1, "zone": "Freezer", "urgent": False, "badge_lbl": "14d left", "badge_bg": "#D3F4E8", "badge_fg": "#0B3B2E"},
        ]

    display_items = pantry_items if pantry_items else st.session_state.demo_pantry
    urgent_count = sum(1 for i in display_items if i["urgent"])

    with st.container(border=True):
        sc1, sc2 = st.columns([5, 1])
        with sc1:
            st.markdown(f"### {urgent_count} item{'s' if urgent_count != 1 else ''} expiring today")
            st.caption("Cook tonight or list surplus for a neighbor pickup.")
        with sc2:
            st.markdown(
                f"<div style='width:42px;height:42px;border-radius:9999px;background:#FFDAD5;color:#930009;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:16px;'>{urgent_count}</div>",
                unsafe_allow_html=True
            )

    all_cnt = len(display_items)
    fr_cnt = sum(1 for i in display_items if i["zone"] == "Fridge")
    pa_cnt = sum(1 for i in display_items if i["zone"] == "Pantry")
    fz_cnt = sum(1 for i in display_items if i["zone"] == "Freezer")

    zone_choice = st.radio(
        "Storage zones",
        [f"All ({all_cnt})", f"Fridge ({fr_cnt})", f"Pantry ({pa_cnt})", f"Freezer ({fz_cnt})"],
        horizontal=True,
        label_visibility="collapsed"
    )
    selected_zone = zone_choice.split(" ")[0]

    filtered_pantry = [i for i in display_items if selected_zone == "All" or i["zone"] == selected_zone]
    st.markdown(f"**Use or share soon**   `{len(filtered_pantry)} item{'s' if len(filtered_pantry) != 1 else ''}`")

    for item in filtered_pantry:
        with st.container(border=True):
            t1, t2 = st.columns([4, 1.2])
            with t1:
                st.markdown(f"**{item['name']}**")
                st.caption(item["meta"])
            with t2:
                st.markdown(
                    f"<div style='text-align:right;'><span style='background:{item['badge_bg']};color:{item['badge_fg']};padding:4px 10px;border-radius:9999px;font-size:12px;font-weight:600;'>🕒 {item['badge_lbl']}</span></div>",
                    unsafe_allow_html=True
                )

            b1, b2, b3, b4, b5 = st.columns([0.5, 0.5, 0.5, 1.2, 1.2])
            with b1:
                if st.button("−", key=f"dec_{item['key']}"):
                    if item["qty"] > 1:
                        if item["db_id"] is not None:
                            c.execute("UPDATE items SET qty_num=qty_num-1 WHERE id=?", (item["db_id"],))
                            conn.commit()
                        else:
                            for dp in st.session_state.demo_pantry:
                                if dp["key"] == item["key"]:
                                    dp["qty"] -= 1
                        st.rerun()
            with b2:
                st.markdown(f"<div style='text-align:center;font-weight:600;padding-top:8px;'>{item['qty']}</div>", unsafe_allow_html=True)
            with b3:
                if st.button("＋", key=f"inc_{item['key']}"):
                    if item["db_id"] is not None:
                        c.execute("UPDATE items SET qty_num=qty_num+1 WHERE id=?", (item["db_id"],))
                        conn.commit()
                    else:
                        for dp in st.session_state.demo_pantry:
                            if dp["key"] == item["key"]:
                                dp["qty"] += 1
                    st.rerun()
            with b4:
                if st.button("Use", key=f"use_{item['key']}", use_container_width=True):
                    if item["db_id"] is not None:
                        c.execute("UPDATE items SET status='used' WHERE id=?", (item["db_id"],))
                        conn.commit()
                    else:
                        st.session_state.demo_pantry = [dp for dp in st.session_state.demo_pantry if dp["key"] != item["key"]]
                    st.toast(f"Marked {item['name']} as used!", icon="🥗")
                    st.rerun()
            with b5:
                if st.button("Donate", key=f"don_{item['key']}", use_container_width=True):
                    if item["db_id"] is not None:
                        c.execute("UPDATE items SET status='donated' WHERE id=?", (item["db_id"],))
                    else:
                        st.session_state.demo_pantry = [dp for dp in st.session_state.demo_pantry if dp["key"] != item["key"]]
                    c.execute(
                        "INSERT INTO donations (item_name, quantity, food_type, location, cooked_time, channel, pickup_window) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (item["name"], f"{item['qty']}x", "Veg", venue.split(" ")[1], datetime.now().strftime("%I:%M %p"), "Neighbors", "5–8 PM")
                    )
                    conn.commit()
                    st.toast(f"{item['name']} listed in Share & Dispatch!", icon="🚚")
                    st.rerun()

# ---------------- TAB 2: SHARE & DISPATCH ----------------
with tab2:
    st.subheader("🤝 Share & dispatch")
    st.caption("Confirm handoffs or claim nearby bundles before pickup windows close.")

    db_donations = c.execute(
        "SELECT id, item_name, quantity, food_type, location, cooked_time, channel, pickup_window, status FROM donations ORDER BY id DESC"
    ).fetchall()

    listings = []
    for d in db_donations:
        listings.append({
            "key": f"db_{d[0]}", "db_id": d[0],
            "title": d[1],
            "meta": f"{d[2]} · {d[3]} · {d[4]}",
            "note": f"Listed at {d[5]}",
            "channel": d[6] if d[6] else "Neighbors",
            "window": d[7] if d[7] else "5–8 PM",
            "badge_bg": "#FFDAD5", "badge_fg": "#930009",
            "status": d[8], "action_label": "Claim pickup",
        })

    if not listings:
        listings = [
            {
                "key": "demo_1", "db_id": None,
                "title": "Oat Milk & Sourdough",
                "meta": "House · 0.3 mi · Dairy-free",
                "note": "Porch pickup · Sealed",
                "channel": "Neighbors", "window": "5–8 PM",
                "badge_bg": "#FFDAD5", "badge_fg": "#930009",
                "status": "Available", "action_label": "Claim pickup",
            },
            {
                "key": "demo_2", "db_id": None,
                "title": "Herb Roasted Chicken",
                "meta": "Dining · 4.2 kg · Mercy Pantry",
                "note": "Courier en route",
                "channel": "Food banks", "window": "9:00 PM",
                "badge_bg": "#FFDAD5", "badge_fg": "#930009",
                "status": "Available", "action_label": "Confirm handoff",
            },
            {
                "key": "demo_3", "db_id": None,
                "title": "Breakfast Pastry Tray",
                "meta": "Hotel · 36 pcs · Harborview",
                "note": "Loading dock B",
                "channel": "Shelters", "window": "2–4 PM",
                "badge_bg": "#FFE8C2", "badge_fg": "#4D2C00",
                "status": "Available", "action_label": "Confirm handoff",
            },
            {
                "key": "demo_4", "db_id": None,
                "title": "Organic Hass Avocados",
                "meta": "Market · 18 pcs · Oak St. Aid",
                "note": "Produce crate · Ready",
                "channel": "Food banks", "window": "6:00 PM",
                "badge_bg": "#FFE8C2", "badge_fg": "#4D2C00",
                "status": "Available", "action_label": "Claim pickup",
            },
        ]

    if "confirmed_demo_pickups" not in st.session_state:
        st.session_state.confirmed_demo_pickups = set()

    active_count = sum(
        1 for item in listings
        if item["status"] == "Available" and item["key"] not in st.session_state.confirmed_demo_pickups
    )

    with st.container(border=True):
        sc1, sc2 = st.columns([5, 1])
        with sc1:
            st.markdown(f"### {active_count} active surplus pickup{'s' if active_count != 1 else ''}")
            st.caption("Neighbors and verified couriers within 2 mi")
        with sc2:
            st.markdown(
                "<div style='width:44px;height:44px;border-radius:9999px;background:#C8E0D1;color:#0B3B2E;display:flex;align-items:center;justify-content:center;font-size:22px;'>🚚</div>",
                unsafe_allow_html=True
            )

    channel_filter = st.radio(
        "Filter recipient channel",
        ["All", "Neighbors", "Food banks", "Shelters"],
        horizontal=True,
        label_visibility="collapsed"
    )

    filtered_listings = [
        item for item in listings
        if channel_filter == "All" or item["channel"] == channel_filter
    ]

    st.markdown(f"**Ready for pickup**   `{len(filtered_listings)} listing{'s' if len(filtered_listings) != 1 else ''}`")

    for item in filtered_listings:
        is_confirmed = (item["status"] == "Claimed") or (item["key"] in st.session_state.confirmed_demo_pickups)
        with st.container(border=True):
            t1, t2 = st.columns([4, 1.3])
            with t1:
                st.markdown(f"**{item['title']}**")
                st.caption(item["meta"])
            with t2:
                st.markdown(
                    f"<div style='text-align:right;'><span style='background:{item['badge_bg']};color:{item['badge_fg']};padding:4px 10px;border-radius:9999px;font-size:12px;font-weight:600;'>🕒 {item['window']}</span></div>",
                    unsafe_allow_html=True
                )

            b1, b2 = st.columns([3, 1.5])
            with b1:
                st.caption(item["note"])
            with b2:
                if is_confirmed:
                    st.button("Confirmed ✅", key=f"done_{item['key']}", disabled=True, use_container_width=True)
                else:
                    if st.button(item["action_label"], key=f"claim_{item['key']}", use_container_width=True):
                        if item["db_id"] is not None:
                            c.execute("UPDATE donations SET status='Claimed' WHERE id=?", (item["db_id"],))
                            conn.commit()
                        else:
                            st.session_state.confirmed_demo_pickups.add(item["key"])
                        st.toast(f"{item['title']} pickup confirmed!", icon="🚚")
                        st.rerun()

# ---------------- TAB 3: RESCUE RECIPES ----------------
with tab3:
    st.subheader("🍳 Rescue recipes")
    st.caption("Cook one of these tonight to clear expiring items in under 20 minutes.")

    if "cooked_recipes" not in st.session_state:
        st.session_state.cooked_recipes = set()

    active_items = c.execute(
        "SELECT name FROM items WHERE status='active' AND user_email=? ORDER BY expiry_date ASC LIMIT 3",
        (st.session_state.user_email,)
    ).fetchall()
    matched_names = ", ".join([r[0] for r in active_items]) if active_items else "Oat Milk, Tomatoes & Sourdough"

    with st.container(border=True):
        mc1, mc2 = st.columns([5, 1])
        with mc1:
            st.markdown("### Matched to your kitchen")
            st.caption(f"Prioritizes **{matched_names}**")
        with mc2:
            st.markdown(
                "<div style='width:44px;height:44px;border-radius:9999px;background:#FFE8C2;color:#4D2C00;display:flex;align-items:center;justify-content:center;font-size:22px;'>🍳</div>",
                unsafe_allow_html=True
            )

    effort_filter = st.radio(
        "Filter recipes",
        ["All", "Under 15m", "One-pan", "Batch prep"],
        horizontal=True,
        label_visibility="collapsed"
    )

    recipes = [
        {"id": "r1", "title": "Tomato Panzanella", "meta": "15 min · Uses Tomatoes + Sourdough", "servings": "2 servings · Zero waste", "effort": "Under 15m", "badge": "Today", "badge_bg": "#FFDAD5", "badge_fg": "#930009"},
        {"id": "r2", "title": "Oat Milk Cardamom Toast", "meta": "12 min · Uses Oat Milk + Sourdough", "servings": "2 servings · Skillet", "effort": "Under 15m", "badge": "Today", "badge_bg": "#FFDAD5", "badge_fg": "#930009"},
        {"id": "r3", "title": "Crispy Tofu Bowl", "meta": "20 min · Uses Tofu + Baby Spinach", "servings": "3 servings · One-pan", "effort": "One-pan", "badge": "2d left", "badge_bg": "#FFE8C2", "badge_fg": "#4D2C00"},
        {"id": "r4", "title": "Garlic Edamame Herb Rice", "meta": "25 min · Uses Edamame Pods", "servings": "6 servings · Staff or home", "effort": "Batch prep", "badge": "Batch", "badge_bg": "#D3F4E8", "badge_fg": "#0B3B2E"},
    ]

    filtered = [r for r in recipes if effort_filter == "All" or r["effort"] == effort_filter]
    st.markdown(f"**Ready to cook**   `{len(filtered)} recipe{'s' if len(filtered) != 1 else ''}`")

    for r in filtered:
        with st.container(border=True):
            top1, top2 = st.columns([4, 1.2])
            with top1:
                st.markdown(f"**{r['title']}**")
                st.caption(r["meta"])
            with top2:
                st.markdown(
                    f"<div style='text-align:right;'><span style='background:{r['badge_bg']};color:{r['badge_fg']};padding:4px 10px;border-radius:9999px;font-size:12px;font-weight:600;'>{r['badge']}</span></div>",
                    unsafe_allow_html=True
                )

            bot1, bot2 = st.columns([3, 1.5])
            with bot1:
                st.caption(r["servings"])
            with bot2:
                if r["id"] in st.session_state.cooked_recipes:
                    st.button("Cooked ✅", key=f"cook_{r['id']}", disabled=True, use_container_width=True)
                else:
                    if st.button("Cook now", key=f"cook_{r['id']}", use_container_width=True):
                        st.session_state.cooked_recipes.add(r["id"])
                        st.toast(f"Marked {r['title']} ingredients as used!", icon="✅")
                        st.rerun()

# ---------------- TAB 4: COMMUNITY IMPACT ----------------
with tab4:
    ih1, ih2 = st.columns([5, 1])
    with ih1:
        st.subheader("📊 Community impact")
        st.caption("Track food rescued, meals shared, and CO₂e avoided across your community.")
    with ih2:
        if st.button("📤 Share", use_container_width=True):
            st.toast("Impact summary copied to clipboard!", icon="📋")

    live_tracked = c.execute("SELECT COUNT(*) FROM items").fetchone()[0]
    live_donated = c.execute("SELECT COUNT(*) FROM donations").fetchone()[0]
    live_claimed = c.execute("SELECT COUNT(*) FROM donations WHERE status='Claimed'").fetchone()[0]

    timeframe = st.radio(
        "Timeframe",
        ["This week", "This month", "All time"],
        index=1,
        horizontal=True,
        label_visibility="collapsed"
    )

    tf_data = {
        "This week": {
            "kg": "68.4 kg", "delta": "+12% vs last wk",
            "meals": str(162 + live_claimed), "pickups": f"{11 + live_claimed} pickups",
            "co2": "171 kg", "co2_sub": "~680 km saved",
            "value": "$84.50", "sub_val": "4 venue types",
            "venues": [
                ("Markets & grocers", "31.0 kg · 45%", 0.45),
                ("Hotels & banquets", "22.4 kg · 33%", 0.33),
                ("Restaurants & dining", "11.2 kg · 16%", 0.16),
                ("Households", "3.8 kg · 6%", 0.06),
            ],
            "chart": pd.DataFrame({
                "Day": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
                "Donated": [8, 12, 6, 11, 15, 10, 6.4],
                "Used": [4, 5, 3, 6, 5, 7, 4],
            }).set_index("Day"),
        },
        "This month": {
            "kg": "259.7 kg", "delta": "+18% vs prior",
            "meals": str(618 + live_claimed), "pickups": f"{42 + live_claimed} pickups",
            "co2": "649 kg", "co2_sub": "~2,600 km saved",
            "value": "$318.80", "sub_val": "4 venue types",
            "venues": [
                ("Markets & grocers", "115.0 kg · 44%", 0.44),
                ("Hotels & banquets", "88.0 kg · 34%", 0.34),
                ("Restaurants & dining", "42.5 kg · 16%", 0.16),
                ("Households", "14.2 kg · 6%", 0.06),
            ],
            "chart": pd.DataFrame({
                "Day": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
                "Donated": [28, 42, 22, 48, 60, 36, 23.7],
                "Used": [14, 18, 12, 22, 20, 26, 14],
            }).set_index("Day"),
        },
        "All time": {
            "kg": "1,482 kg", "delta": "Since Jan 2026",
            "meals": str(3528 + live_claimed), "pickups": f"{214 + live_claimed} pickups",
            "co2": "3,705 kg", "co2_sub": "~14,800 km saved",
            "value": "$1,840", "sub_val": "4 venue types",
            "venues": [
                ("Markets & grocers", "652 kg · 44%", 0.44),
                ("Hotels & banquets", "504 kg · 34%", 0.34),
                ("Restaurants & dining", "237 kg · 16%", 0.16),
                ("Households", "89 kg · 6%", 0.06),
            ],
            "chart": pd.DataFrame({
                "Day": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
                "Donated": [180, 240, 150, 270, 320, 190, 132],
                "Used": [90, 110, 75, 130, 125, 140, 85],
            }).set_index("Day"),
        },
    }

    d = tf_data[timeframe]

    k1, k2 = st.columns(2)
    with k1:
        with st.container(border=True):
            st.metric("⚖️ Food rescued", d["kg"], d["delta"])
    with k2:
        with st.container(border=True):
            st.metric("🤝 Meals shared", d["meals"], d["pickups"])

    k3, k4 = st.columns(2)
    with k3:
        with st.container(border=True):
            st.metric("🌿 CO₂e avoided", d["co2"], d["co2_sub"])
    with k4:
        with st.container(border=True):
            st.metric("💰 Value saved", d["value"], d["sub_val"])

    st.caption(f"Live DB activity: **{live_tracked}** items tracked · **{live_donated}** listed for donation · **{live_claimed}** pickups claimed")

    with st.container(border=True):
        st.markdown("### Rescue cadence")
        st.caption("Daily kg donated vs. repurposed")
        st.bar_chart(d["chart"], color=["#0E623A", "#2D5A43"])

    with st.container(border=True):
        st.markdown("### By contributor type")
        for label, val_text, pct in d["venues"]:
            vc1, vc2 = st.columns([3, 1.5])
            with vc1:
                st.markdown(f"**{label}**")
            with vc2:
                st.markdown(f"<div style='text-align:right;font-size:13px;color:#3F4941;'>{val_text}</div>", unsafe_allow_html=True)
            st.progress(pct)

    st.markdown("### Local recipients")
    partners = [
        ("🏪", "Mercy Pantry", "28 pickups · 0.6 mi away", "142 kg", "#D3F4E8"),
        ("🍲", "Harborview Kitchen", "14 pickups · 1.4 mi away", "84 kg", "#C8E0D1"),
        ("🧊", "Oak St. Mutual Aid", "19 drops · 0.3 mi away", "33.7 kg", "#FFE8C2"),
    ]
    for icon, name, meta, weight, bg in partners:
        with st.container(border=True):
            p1, p2, p3 = st.columns([0.8, 3.5, 1.2])
            with p1:
                st.markdown(
                    f"<div style='width:40px;height:40px;border-radius:9999px;background:{bg};display:flex;align-items:center;justify-content:center;font-size:20px;'>{icon}</div>",
                    unsafe_allow_html=True
                )
            with p2:
                st.markdown(f"**{name}**")
                st.caption(meta)
            with p3:
                st.markdown(f"<div style='text-align:right;font-weight:600;padding-top:8px;'>{weight}</div>", unsafe_allow_html=True)
