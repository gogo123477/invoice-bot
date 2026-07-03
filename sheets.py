"""
מודול לכתיבת נתוני חשבוניות לגיליון Google Sheets מרוכז.
"""
import json
import os
from datetime import datetime

import gspread
from google.oauth2.service_account import Credentials

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

HEADERS = [
    "תאריך קליטה",
    "ספק",
    "תאריך חשבונית",
    "מספר חשבונית",
    "סכום",
    'מע"מ',
    "מטבע",
    "קטגוריה",
    "נשלח ע\"י",
]


def get_sheet():
    # אופציה 1 (מומלץ ל-Railway/ענן): כל תוכן קובץ ה-JSON מודבק כטקסט במשתנה סביבה
    raw_json = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")
    if raw_json:
        info = json.loads(raw_json)
        creds = Credentials.from_service_account_info(info, scopes=SCOPES)
    else:
        # אופציה 2 (הרצה מקומית): נתיב לקובץ JSON בדיסק
        creds = Credentials.from_service_account_file(
            os.environ["GOOGLE_SERVICE_ACCOUNT_FILE"], scopes=SCOPES
        )
    gc = gspread.authorize(creds)
    sheet = gc.open_by_key(os.environ["GOOGLE_SHEET_ID"]).sheet1
    return sheet


def ensure_headers():
    """מוודא שיש כותרות בשורה הראשונה; מוסיף אותן אם הגיליון ריק."""
    sheet = get_sheet()
    first_row = sheet.row_values(1)
    if not first_row:
        sheet.append_row(HEADERS, value_input_option="USER_ENTERED")


def append_invoice(data: dict, submitted_by: str):
    sheet = get_sheet()
    row = [
        datetime.now().strftime("%Y-%m-%d %H:%M"),
        data.get("vendor_name"),
        data.get("invoice_date"),
        data.get("invoice_number"),
        data.get("amount"),
        data.get("vat_amount"),
        data.get("currency"),
        data.get("category"),
        submitted_by,
    ]
    sheet.append_row(row, value_input_option="USER_ENTERED")
