import io
import json
import cv2
import numpy as np
import streamlit as st
from google import genai
from google.genai import types
from openpyxl import Workbook
from openpyxl.styles import PatternFill

NAMES = ["q1", "q2", "q3", "q4", "q5", "partA_total",
         "q6_total", "q7_total", "q8_total", "partB_total", "grand_total"]

PROMPT = (
    "This is a photo of a college answer booklet mark sheet. "
    "Read the handwritten marks. q1 to q5 are the Part A marks, "
    "partA_total is their written total. q6_total, q7_total, q8_total "
    "are the Total Marks column for questions 6, 7, 8. partB_total is "
    "the written Part B total. grand_total is the written grand total "
    "in digits. Return only one JSON object with these keys: "
    + ", ".join(NAMES) +
    ". Use integers, or null if unreadable. "
    "Do not calculate or correct any value."
)

st.title("Marksheet Scanner")
try:
    key = st.secrets["GEMINI_KEY"]
except Exception:
    key = st.text_input("Gemini API key", type="password")
file = st.file_uploader("Marksheet photo", type=["jpg", "jpeg", "png"])

if file:
    st.image(file, width=300)

if file and key and st.button("Scan"):
    img = cv2.imdecode(np.frombuffer(file.getvalue(), np.uint8), cv2.IMREAD_COLOR)
    data = cv2.imencode(".jpg", img)[1].tobytes()

    try:
        with st.spinner("Padikkudhu..."):
            client = genai.Client(api_key=key)
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=[PROMPT, types.Part.from_bytes(data=data, mime_type="image/jpeg")],
                config={"response_mime_type": "application/json"})
        marks = json.loads(response.text)
        values = [marks.get(n) for n in NAMES]
    except Exception as e:
        st.error(f"Error vandhuduchu, marubadi Scan pannunga: {e}")
        st.stop()

    ok = False
    if all(isinstance(v, int) for v in values):
        a = sum(values[:5])
        b = sum(values[6:9])
        ok = a == values[5] and b == values[9] and a + b == values[10]
    status = "MATCH" if ok else "CHECK PANNUNGA"

    st.table({"Question": NAMES, "Marks": [str(v) for v in values]})
    if ok:
        st.success(status)
    else:
        st.error(status)

    wb = Workbook()
    ws = wb.active
    ws.append(NAMES + ["status"])
    ws.append(values + [status])
    ws.cell(2, 12).fill = PatternFill("solid", fgColor="C6EFCE" if ok else "FFC7CE")
    out = io.BytesIO()
    wb.save(out)
    st.download_button("Excel download", out.getvalue(), "marks.xlsx")