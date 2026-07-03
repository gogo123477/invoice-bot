"""
מודול לחילוץ נתונים מחשבוניות/קבלות באמצעות Claude Vision.
מקבל בייטים של תמונה או PDF, מחזיר dict עם הפרטים שחולצו.
"""
import base64
import json
import os

import anthropic

client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

# ניתן להחליף ל-claude-haiku-4-5-20251001 כדי לחסוך בעלות אם הדיוק מספק
MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5")

EXTRACTION_PROMPT = """אתה מקבל תמונה או PDF של חשבונית / קבלה עסקית.
חלץ את הפרטים הבאים והחזר אך ורק JSON תקני, ללא טקסט נוסף לפני או אחרי, בפורמט הבא:

{
  "vendor_name": "שם הספק/העסק שהנפיק את החשבונית",
  "amount": 0.0,
  "currency": "ILS",
  "invoice_date": "YYYY-MM-DD",
  "invoice_number": "מספר החשבונית אם קיים, אחרת null",
  "vat_amount": 0.0,
  "category": "ניחוש קצר לקטגוריית ההוצאה (למשל: תוכנה, משרד, נסיעות, שיווק, ציוד)"
}

חוקים:
- amount הוא הסכום הכולל (כולל מע"מ), מספר בלבד ללא סימני מטבע.
- אם שדה לא ניתן לזיהוי בוודאות, השתמש ב-null עבורו (לא בהשערה).
- אל תמציא נתונים שלא מופיעים במסמך.
- אל תוסיף הסברים, markdown, או טקסט מסביב - רק את אובייקט ה-JSON."""


def extract_invoice_data(file_bytes: bytes, media_type: str) -> dict:
    """
    file_bytes: תוכן הקובץ הגולמי
    media_type: "image/jpeg", "image/png" או "application/pdf"
    מחזיר dict עם השדות שחולצו, או זורק חריגה אם הפירוק נכשל.
    """
    b64 = base64.standard_b64encode(file_bytes).decode("utf-8")

    if media_type == "application/pdf":
        content_block = {
            "type": "document",
            "source": {"type": "base64", "media_type": media_type, "data": b64},
        }
    else:
        content_block = {
            "type": "image",
            "source": {"type": "base64", "media_type": media_type, "data": b64},
        }

    message = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        messages=[
            {
                "role": "user",
                "content": [content_block, {"type": "text", "text": EXTRACTION_PROMPT}],
            }
        ],
    )

    text_response = "".join(
        block.text for block in message.content if block.type == "text"
    ).strip()

    # הסרת גדרות markdown אם Claude בכל זאת החזיר כאלה
    if text_response.startswith("```"):
        text_response = text_response.strip("`")
        if text_response.startswith("json"):
            text_response = text_response[4:]
        text_response = text_response.strip()

    return json.loads(text_response)
