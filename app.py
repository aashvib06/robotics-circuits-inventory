import streamlit as st
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import pandas as pd
import qrcode
import io
import os
import json
import datetime

# --- Configuration & Setup ---
st.set_page_config(page_title="Workshop Inventory", page_icon="📦", layout="centered")

# Try to connect to Google Sheets
SCOPE = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
CREDENTIALS_FILE = "google_credentials.json"
SHEET_NAME = "Workshop_Inventory" # Name of the Google Sheet

@st.cache_resource
def get_gspread_client():
    creds = None
    # 1. Try to load from Streamlit Secrets (for production deployment)
    if "gcp_service_account" in st.secrets:
        try:
            creds_info = st.secrets["gcp_service_account"]
            # Convert st.secrets dict to normal dict for oauth2client
            creds_dict = {k: v for k, v in creds_info.items()}
            creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, SCOPE)
        except Exception as e:
            st.warning(f"Error loading from secrets: {e}")
            
    # 2. Fallback to local file
    if not creds and os.path.exists(CREDENTIALS_FILE):
        try:
            creds = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE, SCOPE)
        except Exception as e:
            st.error(f"Error authenticating with local credentials file: {e}")
            
    if creds:
        try:
            client = gspread.authorize(creds)
            return client
        except Exception as e:
            st.error(f"Error authorizing gspread: {e}")
            
    return None

client = get_gspread_client()

def get_inventory_sheet():
    if not client: return None, None
    try:
        spreadsheet = client.open(SHEET_NAME)
        # Try to get the main sheet (usually Sheet1 or Workshop_Inventory)
        sheet = spreadsheet.sheet1
        
        # Try to get or create the Logs sheet
        try:
            log_sheet = spreadsheet.worksheet("Logs")
        except gspread.exceptions.WorksheetNotFound:
            log_sheet = spreadsheet.add_worksheet(title="Logs", rows="1000", cols="6")
            log_sheet.append_row(["Timestamp", "Action", "Item ID", "Item Name", "Previous Quantity", "New Quantity"])
            
        return sheet, log_sheet
    except gspread.exceptions.SpreadsheetNotFound:
        st.error(f"Could not find a Google Sheet named '{SHEET_NAME}'. Please make sure you created it and shared it with the service account email.")
        return None, None
    except Exception as e:
        st.error(f"Error opening sheet: {e}")
        return None, None

sheet, log_sheet = get_inventory_sheet()

# --- Helper Functions ---
def load_inventory_data():
    if not sheet: return pd.DataFrame()
    data = sheet.get_all_records()
    return pd.DataFrame(data)

def log_action(action, item_id, item_name, prev_qty, new_qty):
    if not log_sheet: return
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        log_sheet.append_row([timestamp, action, str(item_id), str(item_name), str(prev_qty), str(new_qty)])
    except Exception as e:
        st.error(f"Failed to log action: {e}")

def update_quantity(item_id, new_quantity, item_name="Unknown", current_qty="Unknown"):
    if not sheet: return False
    
    # We need to find the row where "Item ID" matches item_id
    records = sheet.get_all_records()
    row_index = -1
    for i, row in enumerate(records):
        if str(row.get("Item ID", "")) == str(item_id):
            row_index = i + 2 # +2 because 0-indexed + header row + 1-indexed for gspread
            break
            
    if row_index != -1:
        headers = sheet.row_values(1)
        try:
            qty_col_index = headers.index("Quantity") + 1
            sheet.update_cell(row_index, qty_col_index, new_quantity)
            log_action("Update Quantity", item_id, item_name, current_qty, new_quantity)
            return True
        except ValueError:
            st.error("Could not find a column named 'Quantity' in the sheet.")
            return False
    return False

def add_new_item(item_id, name, description, quantity):
    if not sheet: return False
    try:
        # Check if ID already exists
        records = sheet.get_all_records()
        for row in records:
            if str(row.get("Item ID", "")) == str(item_id):
                st.error("An item with this ID already exists.")
                return False
                
        # If headers are missing, we should probably add them, but let's assume they are there
        sheet.append_row([item_id, name, description, quantity])
        log_action("Add Item", item_id, name, "-", quantity)
        return True
    except Exception as e:
        st.error(f"Error adding item: {e}")
        return False

def generate_qr_code(item_id, app_url):
    # If no URL is provided, we use a placeholder or local URL
    if not app_url:
        app_url = "http://localhost:8501" # Default local streamlit URL
        
    url = f"{app_url}/?item_id={item_id}"
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert PIL image to bytes
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    byte_im = buf.getvalue()
    return byte_im

# --- Main UI ---
st.title("📦 Workshop Inventory")

if "gcp_service_account" not in st.secrets and not os.path.exists(CREDENTIALS_FILE):
    st.warning("⚠️ Google Sheets Credentials Missing!")
    st.info("Please follow the setup instructions to either create a `google_credentials.json` file locally or set up `st.secrets` for deployment.")
    st.stop()

if not sheet:
    st.stop()

# Check for item_id in URL params (Scanning Mode)
query_params = st.query_params
scanned_item_id = query_params.get("item_id", None)

if scanned_item_id:
    # --- SCANNER MODE (Mobile View) ---
    st.subheader(f"Updating Item: {scanned_item_id}")
    
    df = load_inventory_data()
    # Find the item
    item = df[df["Item ID"].astype(str) == str(scanned_item_id)]
    
    if item.empty:
        st.error("Item not found in inventory!")
        if st.button("Go back to Dashboard"):
            st.query_params.clear()
            st.rerun()
    else:
        item_data = item.iloc[0]
        current_qty = item_data["Quantity"]
        
        st.markdown(f"### {item_data.get('Name', 'Unknown Item')}")
        st.write(item_data.get('Description', 'No description'))
        
        st.metric("Current Quantity", current_qty)
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col1:
            if st.button("➖ Decrease", use_container_width=True):
                if current_qty > 0:
                    success = update_quantity(scanned_item_id, current_qty - 1, item_data.get('Name', 'Unknown'), current_qty)
                    if success:
                        st.success("Quantity Decreased!")
                        st.rerun()
        
        with col3:
            if st.button("➕ Increase", use_container_width=True):
                success = update_quantity(scanned_item_id, current_qty + 1, item_data.get('Name', 'Unknown'), current_qty)
                if success:
                    st.success("Quantity Increased!")
                    st.rerun()
                    
        # Option to set custom quantity
        new_val = st.number_input("Set Custom Quantity", min_value=0, value=int(current_qty))
        if st.button("Update Custom"):
            if update_quantity(scanned_item_id, new_val, item_data.get('Name', 'Unknown'), current_qty):
                st.success("Quantity Updated!")
                st.rerun()

        st.divider()
        if st.button("← Back to Dashboard"):
            st.query_params.clear()
            st.rerun()

else:
    # --- DASHBOARD MODE (Desktop/Manager View) ---
    st.subheader("Current Inventory")
    
    df = load_inventory_data()
    if df.empty:
        st.info("Inventory is empty or columns are not set up correctly. Ensure your sheet has 'Item ID', 'Name', 'Description', and 'Quantity' headers.")
    else:
        # Display the data nicely
        st.dataframe(df, use_container_width=True)
        
        st.divider()
        st.subheader("➕ Add New Inventory Item")
        with st.expander("Click to add a new item to the inventory"):
            with st.form("add_item_form"):
                new_id = st.text_input("Item ID (Unique)")
                new_name = st.text_input("Name")
                new_desc = st.text_area("Description")
                new_qty = st.number_input("Initial Quantity", min_value=0, value=0)
                
                submit_button = st.form_submit_button("Add Item")
                if submit_button:
                    if not new_id or not new_name:
                        st.error("Item ID and Name are required.")
                    else:
                        if add_new_item(new_id, new_name, new_desc, new_qty):
                            st.success(f"Item '{new_name}' added successfully!")
                            st.rerun()

        st.divider()
        st.subheader("Generate QR Code")
        st.write("Print these and stick them to your components.")
        
        # We need the base URL of the deployed app to generate working QR codes
        # Streamlit doesn't natively expose the public URL easily, so we let the user input it
        # If running locally, we just use localhost
        app_base_url = st.text_input("App Public URL (Leave blank for local testing)", placeholder="https://your-app.streamlit.app")
        
        selected_item = st.selectbox("Select an item to generate QR Code", df["Item ID"].astype(str) + " - " + df["Name"].astype(str))
        
        if st.button("Generate QR"):
            item_id_to_generate = selected_item.split(" - ")[0]
            qr_bytes = generate_qr_code(item_id_to_generate, app_base_url)
            
            st.image(qr_bytes, caption=f"QR Code for {selected_item}", width=200)
            st.download_button(
                label="Download QR Code",
                data=qr_bytes,
                file_name=f"qr_{item_id_to_generate}.png",
                mime="image/png"
            )
