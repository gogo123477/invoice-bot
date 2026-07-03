FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot.py claude_extract.py sheets.py ./

# קובץ ה-service account מועלה בזמן הפריסה (ראה README) ולא נכלל בתמונה
CMD ["python", "bot.py"]
