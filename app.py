import pandas as pd
import requests
import streamlit as st
import google.generativeai as genai

# ตั้งค่าหน้าเว็บ Streamlit
st.set_page_config(page_title="AI ผู้ช่วยมูลนิธิพัฒนาไท", layout="wide")
st.title("🤖 ระบบ AI ถาม-ตอบ กฎระเบียบและข้อมูลมูลนิธิพัฒนาไท")

# กำหนด API Key ของคุณ
# แทนที่จะใส่รหัสตรงๆ ให้เปลี่ยนเป็นดึงจากระบบของ Streamlit
GOOGLE_API_KEY = st.secrets["GOOGLE_API_KEY"]
genai.configure(api_key=GOOGLE_API_KEY)


# 1. ฟังก์ชันดึงข้อมูล Google Sheet
@st.cache_data(ttl=600)
def load_sheet_data(url):
    try:
        df = pd.read_csv(url)
        return df
    except Exception as e:
        return pd.DataFrame()

# 2. ฟังก์ชันดึงข้อความจาก Google Doc แบบเว็บเพจ (/pub)
@st.cache_data(ttl=600)
def load_doc_text(url):
    try:
        response = requests.get(url)
        if response.status_code == 200:
            return response.text
        return ""
    except Exception:
        return ""

# --- กำหนด URL ของข้อมูลทั้งหมด ---
sheet_url = "https://docs.google.com/spreadsheets/d/e/2PACX-1vS-EXFjN4XsDOeCBJNiEjKaL22AIIrZDR6m6YUaJRByZtA943oMpdoZWAlLIen82AIGqdc8yBQtpAwR/pub?output=csv"
reg_url_1 = "https://docs.google.com/document/d/e/2PACX-1vSlYTrJ8G4BEdq00r6lFEvWztOvYUaRxPbN3gAIpem6JmMACIl73cCDVR6xTCNV3A/pub"
reg_url_2 = "https://docs.google.com/document/d/e/2PACX-1vTZBYMkQbM5XqfCJT9oqJJQrMVksEZ2K1PwqeSZpkdRxUSAkfSxsJ68BrLWNLXGxw/pub"

# โหลดข้อมูลทั้งหมดเข้ามาเก็บไว้
df_data = load_sheet_data(sheet_url)
doc_1_text = load_doc_text(reg_url_1)
doc_2_text = load_doc_text(reg_url_2)

table_string = df_data.to_string(index=False) if not df_data.empty else "ไม่มีข้อมูลตาราง"

# สร้าง System Prompt ให้ AI รู้จักข้อมูลทั้งหมด
system_instruction = f"""
คุณคือผู้ช่วยอัจฉริยะของมูลนิธิพัฒนาไท มีหน้าที่ตอบคำถามโดยอ้างอิงจากข้อมูลเหล่านี้:
1. ข้อบังคับมูลนิธิพัฒนาไท: {doc_1_text}
2. กฎระเบียบมูลนิธิพัฒนาไท: {doc_2_text}
3. ข้อมูลตารางการเงิน/เบิกจ่าย: {table_string}

จงตอบคำถามอย่างสุภาพ ชัดเจน และอิงตามข้อเท็จจริงในเอกสารข้างต้นเท่านั้น
"""

# ตั้งค่าโมเดล Gemini
model = genai.GenerativeModel(
    model_name="gemini-3.5-flash-lite",
    system_instruction=system_instruction
)

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("พิมพ์คำถามเกี่ยวกับกฎระเบียบหรือข้อมูลการเงินที่นี่..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("กำลังค้นหาคำตอบ..."):
            try:
                chat_history = [
                    {"role": m["role"], "parts": [m["content"]]} 
                    for m in st.session_state.messages[:-1]
                ]
                chat = model.start_chat(history=chat_history)
                response = chat.send_message(prompt)
                
                ai_response = response.text
                st.markdown(ai_response)
                
                st.session_state.messages.append({"role": "assistant", "content": ai_response})
            except Exception as e:
                st.error(f"เกิดข้อผิดพลาด: {e}")