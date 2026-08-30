# Workshop Inventory App

A fully deployable inventory management web application built with Streamlit and Google Sheets.
It allows you to view inventory, add items, update quantities (with dedicated mobile views via QR code scanning), and maintains a transaction log.

## Features
- **Dashboard:** View all inventory and add new items.
- **QR Code Generation:** Generate and download QR codes for items.
- **Scanner Mode (Mobile):** Scan a QR code to directly access an item and increase/decrease its quantity.
- **Logging:** All changes and additions are recorded automatically in a `Logs` worksheet.
- **Real-Time Data:** Backed by Google Sheets so you can view/edit the raw data in Excel or Google Sheets anytime.

---

## Setup Instructions

### 1. Google Sheets & Service Account Setup
To connect this app to a Google Sheet, you need a Service Account.

1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project (or select an existing one).
3. Enable the **Google Sheets API** and **Google Drive API** for your project.
4. Go to **IAM & Admin > Service Accounts** and create a new Service Account.
5. Create a JSON key for this Service Account and download it.
6. Open your downloaded JSON key and copy the `client_email` address.
7. Create a new Google Sheet named **`Workshop_Inventory`**.
8. **Share** this Google Sheet with the `client_email` you copied, giving it **Editor** access.
9. In the first row of Sheet1, add these exact headers: `Item ID`, `Name`, `Description`, `Quantity`. (The app will automatically create a `Logs` sheet for you).

### 2. Running Locally (For Testing)
If you want to run the app on your computer before deploying:

1. Rename the downloaded JSON key file to `google_credentials.json` and place it in the same folder as `app.py`.
2. Install the required Python packages:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the app:
   ```bash
   streamlit run app.py
   ```

### 3. Deploying to Streamlit Community Cloud
Streamlit Community Cloud is free and makes your app accessible on the internet so you can scan QR codes from your phone.

1. Push this folder (`app.py`, `requirements.txt`, and this `README.md`) to a **GitHub repository**. 
   *(Note: Do NOT upload your `google_credentials.json` file to GitHub for security reasons).*
2. Go to [share.streamlit.io](https://share.streamlit.io/) and log in with your GitHub account.
3. Click **New app**.
4. Select your repository, branch, and specify `app.py` as the Main file path.
5. **CRITICAL STEP - Add Secrets:**
   - Before clicking "Deploy", click on **Advanced settings**.
   - In the **Secrets** text box, you need to paste your Google Service account JSON, formatted as a TOML table. 
   - Open your `google_credentials.json` file in a text editor, copy its contents, and format it in the secrets box like this:
     ```toml
     [gcp_service_account]
     type = "service_account"
     project_id = "your-project-id"
     private_key_id = "your-private-key-id"
     private_key = "-----BEGIN PRIVATE KEY-----\nYour-Private-Key...\n-----END PRIVATE KEY-----\n"
     client_email = "your-service-account-email@..."
     client_id = "..."
     auth_uri = "https://accounts.google.com/o/oauth2/auth"
     token_uri = "https://oauth2.googleapis.com/token"
     auth_provider_x509_cert_url = "https://www.googleapis.com/oauth2/v1/certs"
     client_x509_cert_url = "..."
     ```
6. Click **Deploy!**

Your app will now be live on the internet. You can copy its public URL and paste it into the "App Public URL" box in the Dashboard when generating QR codes. Scanning those QR codes will instantly take you to the live app to update inventory.
