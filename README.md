# בוט חשבוניות לטלגרם

שולחים לבוט תמונה או PDF של חשבונית/קבלה, הבוט מזהה אוטומטית ספק, סכום, תאריך ומספר חשבונית באמצעות Claude, ושומר הכל בשורה חדשה בגיליון Google Sheets מרוכז - מוכן לרואה חשבון.

## מה צריך להכין (3 חשבונות)

### 1. טוקן בוט בטלגרם
1. פתחו שיחה עם **@BotFather** בטלגרם.
2. שלחו `/newbot`, בחרו שם ושם משתמש לבוט.
3. תקבלו טוקן בפורמט `123456789:AA...` - זה ה-`TELEGRAM_BOT_TOKEN`.

### 2. מפתח API של Anthropic
1. היכנסו ל-[console.anthropic.com](https://console.anthropic.com).
2. צרו API key - זה ה-`ANTHROPIC_API_KEY`.
3. שימו לב לעלות: כל חשבונית שנשלחת = קריאה אחת ל-API (עלות נמוכה, אגורות בודדות לחשבונית). אפשר לעבור למודל `claude-haiku-4-5-20251001` בקובץ `.env` לחיסכון נוסף.

### 3. Google Sheets + חשבון שירות (Service Account)
1. צרו גיליון Google Sheets חדש - זה יהיה המקום המרוכז. שם הגיליון יכול להיות למשל "חשבוניות 2026".
2. העתיקו את ה-ID מתוך כתובת ה-URL: `docs.google.com/spreadsheets/d/**ה-ID-כאן**/edit`.
3. ב-[Google Cloud Console](https://console.cloud.google.com):
   - צרו פרויקט חדש (או השתמשו בקיים).
   - הפעילו את ה-API בשם **Google Sheets API**.
   - צרו **Service Account** (תחת IAM & Admin).
   - בתוך ה-Service Account, צרו מפתח (Key) מסוג JSON - יורד קובץ, זה ה-`service-account.json`.
   - העתיקו את כתובת המייל של ה-Service Account (נראה כמו `xxx@yyy.iam.gserviceaccount.com`).
4. חזרו לגיליון ב-Google Sheets, לחצו "שיתוף" (Share), והוסיפו את מייל ה-Service Account כ**עורך (Editor)**.

## הרצה מקומית (לבדיקה)

```bash
cd invoice-bot
python -m venv venv
source venv/bin/activate  # ב-Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# ערכו את .env עם הערכים האמיתיים שלכם
# שימו את service-account.json בתיקייה הזו

export $(cat .env | xargs)  # או פשוט טענו את המשתנים לפי המערכת שלכם
python bot.py
```

שלחו הודעה לבוט בטלגרם ובדקו שהוא עונה ושמופיעה שורה חדשה בגיליון.

## פריסה לשרת ענן 24/7 (מומלץ: Railway)

Railway הוא האופציה הפשוטה ביותר להרצה רציפה, עם שכבה חינמית/זולה שמספיקה לבוט כזה.

1. צרו חשבון ב-[railway.app](https://railway.app) (אפשר עם GitHub).
2. העלו את תיקיית `invoice-bot` לריפו ב-GitHub (וודאו ש-`.env` ו-`service-account.json` **לא** מועלים - הם ב-`.gitignore`).
3. ב-Railway: **New Project → Deploy from GitHub repo** ובחרו את הריפו. Railway יזהה את ה-`Dockerfile` אוטומטית.
4. תחת **Variables**, הוסיפו את המשתנים מ-`.env.example` עם הערכים האמיתיים: `TELEGRAM_BOT_TOKEN`, `ANTHROPIC_API_KEY`, `GOOGLE_SHEET_ID`, `GOOGLE_SERVICE_ACCOUNT_FILE=/app/service-account.json`.
5. את תוכן קובץ `service-account.json` צריך להעלות כקובץ בפועל לקונטיינר. הדרך הכי פשוטה ב-Railway: הוסיפו משתנה סביבה `GOOGLE_SERVICE_ACCOUNT_JSON` עם **כל תוכן הקובץ** כטקסט, ותוסיפו את השורות הבאות בתחילת `bot.py` (לפני `ensure_headers()`):

```python
import json as _json
if os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON") and not os.path.exists("/app/service-account.json"):
    with open("/app/service-account.json", "w") as _f:
        _f.write(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"])
```

   (זו תוספת קטנה כדי לא להעלות את קובץ הסוד ל-GitHub. אשמח להוסיף לכם את זה ישירות אם תרצו.)

6. Railway יבנה ויריץ את הבוט אוטומטית מה-`Dockerfile`. בדקו בלוגים שמופיע `Bot starting (polling)...`.

### אלטרנטיבות ל-Railway
- **Render.com** - זהה ברעיון, יש שכבה חינמית עם "הירדמות" אחרי חוסר פעילות (פחות מתאים לבוט תמיד-פעיל בחינם).
- **VPS משלכם** (DigitalOcean, AWS Lightsail וכו') - עם `systemd` service שמריץ `python bot.py` ומתחיל מחדש אוטומטית.

## מבנה הגיליון

הבוט יוצר אוטומטית שורת כותרות בפעם הראשונה:

| תאריך קליטה | ספק | תאריך חשבונית | מספר חשבונית | סכום | מע"מ | מטבע | קטגוריה | נשלח ע"י |

## הערות חשובות

- **דיוק החילוץ**: Claude מזהה חשבוניות בצורה טובה מאוד, אבל תמיד כדאי לעבור על הגיליון לפני העברה לרואה החשבון - בעיקר עבור חשבוניות בכתב יד או סרוקות בצורה גרועה.
- **קבצי המקור**: הבוט כרגע שומר רק את הנתונים המחולצים, לא את קובץ החשבונית המקורי. אם תרצו שגם התמונות/ה-PDF-ים עצמם יישמרו (למשל ב-Google Drive), אפשר להוסיף את זה - זו תוספת קטנה.
- **וואטסאפ בעתיד**: אם בהמשך תרצו גם ערוץ וואטסאפ, האופציה המעשית היא Twilio WhatsApp API - דורש הרשמה עסקית ותשלום לפי הודעה, אבל אפשר לחבר אותה לאותה לוגיקת חילוץ ואותו גיליון.
