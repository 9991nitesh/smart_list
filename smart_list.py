import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime

# --- DATABASE SETUP ---
def init_db():
    conn = sqlite3.connect('shop_inventory.db')
    c = conn.cursor()
    
    # Table 1: Master List (Item Name aur uska Source kya hai - Godown/Market)
    c.execute('''CREATE TABLE IF NOT EXISTS product_master
                 (item_name TEXT PRIMARY KEY, source TEXT)''')
    
    # Table 2: Market Purchase History (Inventory Tracking)
    c.execute('''CREATE TABLE IF NOT EXISTS purchase_history
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  date TEXT, item_name TEXT, quantity TEXT, notes TEXT)''')
    conn.commit()
    return conn

conn = init_db()

# --- HELPER FUNCTIONS ---
def get_product_source(item_name):
    """Database check karega ki item Godown ka hai ya Market ka"""
    c = conn.cursor()
    c.execute("SELECT source FROM product_master WHERE item_name = ?", (item_name.lower().strip(),))
    result = c.fetchone()
    return result[0] if result else None

def add_product_to_master(item_name, source):
    """Naya item seekhne ke liye (Learn mode)"""
    c = conn.cursor()
    try:
        c.execute("INSERT OR REPLACE INTO product_master (item_name, source) VALUES (?, ?)", 
                  (item_name.lower().strip(), source))
        conn.commit()
        return True
    except:
        return False

def add_to_history(item_list):
    """Market items ko history me save karega"""
    c = conn.cursor()
    date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for item in item_list:
        # Simple format assumption: Sirf naam abhi ke liye
        c.execute("INSERT INTO purchase_history (date, item_name, quantity, notes) VALUES (?, ?, ?, ?)",
                  (date_str, item, "1 Unit", "Auto-added"))
    conn.commit()

# --- UI LAYOUT ---
st.set_page_config(page_title="Shop Smart List", page_icon="🛒")

st.title("🛒 Smart Shop Manager")
st.markdown("---")

# TABS for Navigation
tab1, tab2, tab3 = st.tabs(["📝 New List", "📦 Product Database", "📊 Market History"])

# --- TAB 1: LIST PROCESSING ---
with tab1:
    st.header("Create Smart List")
    st.info("नीचे 2nd Shop से आई हुई लिस्ट पेस्ट करें (हर आइटम नई लाइन में या कॉमा लगाकर):")
    
    raw_text = st.text_area("Paste List Here:", height=150, placeholder="Example:\nShakkar\nSabun\nTamatar\nPen")
    
    if st.button("Process List 🚀", type="primary"):
        if raw_text:
            # List ko clean karna (split by newline or comma)
            items = [x.strip() for x in raw_text.replace(',', '\n').split('\n') if x.strip()]
            
            godown_list = []
            market_list = []
            unknown_list = []
            
            # Smart Sorting Logic
            for item in items:
                source = get_product_source(item)
                if source == "Godown":
                    godown_list.append(item)
                elif source == "Market":
                    market_list.append(item)
                else:
                    unknown_list.append(item)
            
            # --- RESULTS DISPLAY ---
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.success(f"🏠 Godown List ({len(godown_list)})")
                if godown_list:
                    for i in godown_list:
                        st.markdown(f"- {i.title()}")
                else:
                    st.write("No items.")
                    
            with col2:
                st.warning(f"🛵 Market List ({len(market_list)})")
                if market_list:
                    for i in market_list:
                        st.markdown(f"- {i.title()}")
                    
                    # Save Market items to history button
                    if st.button("Save Market Items to History"):
                        add_to_history(market_list)
                        st.toast("Market items saved to inventory history!")
                else:
                    st.write("No items.")

            # --- HANDLING UNKNOWN ITEMS ---
            if unknown_list:
                st.markdown("---")
                st.error(f"🤔 Unknown Items ({len(unknown_list)}) - Please Classify")
                st.write("ये आइटम पहली बार आए हैं। इन्हें एक बार बता दीजिये, अगली बार मैं याद रखूँगा।")
                
                with st.form("learning_form"):
                    cols = st.columns(len(unknown_list))
                    selections = {}
                    
                    for idx, item in enumerate(unknown_list):
                        st.write(f"**{item.title()}**")
                        choice = st.radio(f"Source for {item}:", ["Godown", "Market"], key=f"radio_{idx}", horizontal=True)
                        selections[item] = choice
                        st.markdown("---")
                    
                    if st.form_submit_button("Learn & Update Database"):
                        for item, source in selections.items():
                            add_product_to_master(item, source)
                        st.success("Database Updated! अब 'Process List' दोबारा दबाएं।")
                        st.rerun()

# --- TAB 2: MANAGE DATABASE ---
with tab2:
    st.header("Product Master List")
    st.write("यहाँ आप देख सकते हैं कि ऐप को कौनसे आइटम पता हैं।")
    
    # Show Data
    df_master = pd.read_sql("SELECT * FROM product_master", conn)
    st.dataframe(df_master, use_container_width=True)
    
    # Manual Add
    with st.expander("Manually Add New Item"):
        new_item = st.text_input("Item Name")
        new_source = st.selectbox("Source", ["Godown", "Market"])
        if st.button("Add Item"):
            add_product_to_master(new_item, new_source)
            st.success(f"Added {new_item} to {new_source}")
            st.rerun()

# --- TAB 3: HISTORY ---
with tab3:
    st.header("Market Purchase History")
    st.write("मार्केट से कब क्या सामान आया, उसका रिकॉर्ड।")
    
    df_history = pd.read_sql("SELECT * FROM purchase_history ORDER BY id DESC", conn)
    st.dataframe(df_history, use_container_width=True)
