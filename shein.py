import streamlit as st
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
import pandas as pd
import urllib.parse
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
import os

# --- إعداد Google Sheets و Drive ---
scope = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/drive.file"
]

creds = Credentials.from_service_account_file(
    r"C:\Users\BASMALA\Documents\SheinProject\service_account.json",
    scopes=scope
)

client = gspread.authorize(creds)
sheet = client.open("Sheindrop Orders").sheet1

# خدمة Google Drive
drive_service = build('drive', 'v3', credentials=creds)

# --- إعداد الصفحة ---
st.set_page_config(page_title="Sheindrop Orders App", layout="centered")

# --- Sidebar: لغة و Admin Login ---
lang = st.sidebar.selectbox("Language / اللغة", ["Arabic", "English"], key="language_selector")

texts = {
    "Arabic": {
        "title": "نظام طلبات Sheindrop - الكويت",
        "header": "سجّل بياناتك لإتمام الطلب",
        "name": "الاسم الكامل",
        "phone": "رقم الهاتف",
        "address": "عنوان التوصيل",
        "cart_link": "رابط حقيبة Shein",
        "price": "المبلغ الكلي (دينار كويتي)",
        "payment": "طريقة الدفع",
        "upload": "رفع صورة الدفع (إن وجدت)",
        "submit": "إرسال الطلب الآن",
        "admin_btn": "دخول الإدارة",
        "success": "تم حفظ طلبك بنجاح!",
        "whatsapp_btn": "أرسل الطلب عبر WhatsApp",
        "fill_warning": "يرجى ملء جميع البيانات المطلوبة بشكل صحيح."
    },
    "English": {
        "title": "Sheindrop Orders - Kuwait",
        "header": "Register your details to place order",
        "name": "Full Name",
        "phone": "Phone Number",
        "address": "Delivery Address",
        "cart_link": "Shein Cart Link",
        "price": "Total Amount (KWD)",
        "payment": "Payment Method",
        "upload": "Upload Payment Screenshot (if any)",
        "submit": "Submit Order",
        "admin_btn": "Admin Login",
        "success": "Your order has been saved successfully!",
        "whatsapp_btn": "Send Order via WhatsApp",
        "fill_warning": "Please fill all required fields correctly."
    }
}

T = texts[lang]
st.title(T["title"])

# --- نموذج الطلب ---
with st.form("order_form"):
    st.subheader(T["header"])
    name = st.text_input(T["name"])
    phone = st.text_input(T["phone"])
    address = st.text_area(T["address"])
    cart_link = st.text_input(T["cart_link"])
    total_price = st.number_input(T["price"], min_value=0.0, step=0.1)
    payment = st.selectbox(T["payment"], ["Wompi / ومض 98923220", "Knet", "PayPal"])
    payment_image = None
    if payment in ["Wompi / ومض 98923220", "Knet"]:
        payment_image = st.file_uploader(T["upload"], type=["png", "jpg", "jpeg"])
    
    submitted = st.form_submit_button(T["submit"])
    
    if submitted:
        if name and phone and cart_link and total_price > 0:
            image_link = "N/A"
            
            # رفع الصورة على Drive إذا اختار الدفع بمض أو كينت
            if payment_image:
                if not os.path.exists("temp"):
                    os.mkdir("temp")
                temp_path = os.path.join("temp", payment_image.name)
                with open(temp_path, "wb") as f:
                    f.write(payment_image.getbuffer())
                
                # اسم المجلد في Drive يجب أن يكون موجود مسبقاً
                # ضع هنا معرف المجلد على Drive حيث سيتم رفع الصور
                drive_folder_id = "1pvHwI1z7sDDyTa3B6afmpMDRo5_1Oh7T"  # تحتاج لاستبداله بمعرف مجلدك
                file_metadata = {"name": payment_image.name, "parents": [drive_folder_id]}
                media = MediaFileUpload(temp_path, mimetype=payment_image.type)
                file = drive_service.files().create(body=file_metadata, media_body=media, fields="id, webViewLink").execute()
                image_link = file.get("webViewLink")
                
                # حذف الملف المؤقت
                os.remove(temp_path)
            
            # رفع البيانات إلى Google Sheet
            row = [
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                name,
                phone,
                address,
                cart_link,
                total_price,
                payment,
                image_link
            ]
            sheet.append_row(row)
            st.success(T["success"])

            # إعداد رسالة WhatsApp
            whatsapp_number = "96598923220"
            if lang == "Arabic":
                message = f"طلب جديد:\nالاسم: {name}\nرقم الهاتف: {phone}\nالعنوان: {address}\nالمبلغ: {total_price} KWD\nطريقة الدفع: {payment}"
            else:
                message = f"New Order:\nName: {name}\nPhone: {phone}\nAddress: {address}\nAmount: {total_price} KWD\nPayment Method: {payment}"

            encoded_message = urllib.parse.quote(message)
            whatsapp_url = f"https://wa.me/{whatsapp_number}?text={encoded_message}"
            
            st.markdown(
                f"<a href='{whatsapp_url}' target='_blank' "
                f"style='display:block;text-align:center; background-color:#25D366;color:white;"
                f"font-size:22px;padding:15px;border-radius:10px;text-decoration:none'>"
                f"{T['whatsapp_btn']}</a>",
                unsafe_allow_html=True
            )
        else:
            st.warning(T["fill_warning"])

# --- Admin Dashboard ---
st.sidebar.markdown("---")
if st.sidebar.button(T["admin_btn"]):
    pw = st.sidebar.text_input("Password", type="password")
    if pw == "123456":  
        data = sheet.get_all_records()
        df = pd.DataFrame(data)
        st.subheader("لوحة تحكم المدير - الطلبات المستلمة")
        st.write(df)
