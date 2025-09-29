# # app.py
# import streamlit as st
# import json
# from src import amount_extractor

# st.title("🧾 Bill/Receipt Amount Extractor")

# mode = st.radio("Choose input type:", ["Upload Image", "Enter Text"])

# if mode == "Upload Image":
#     file = st.file_uploader("Upload a bill/receipt image", type=["jpg", "png", "jpeg"])
#     if file is not None:
#         st.image(file, caption="Uploaded Image", use_container_width=True)
        
#         result = amount_extractor(file.read())
        
#         st.subheader("📊 Extracted Amounts")
#         st.json(result)

# elif mode == "Enter Text":
#     user_text = st.text_area("Paste receipt/bill text here")
#     if st.button("Process"):
#         result = amount_extractor.extract_from_text(user_text)
        
#         st.subheader("📊 Extracted Amounts")
#         st.json(result)
import streamlit as st
import json
from src import amount_extractor  # make sure src/__init__.py exists

st.title("🧾 Medical Bill Amount Extractor")

uploaded_file = st.file_uploader("Upload a bill/receipt image", type=["jpg", "jpeg", "png"])

if uploaded_file is not None:
    # Save uploaded file temporarily
    temp_path = "temp_image.jpg"
    with open(temp_path, "wb") as f:
        f.write(uploaded_file.read())

    # ✅ Call amount_extractor functions directly
    ocr_data = amount_extractor.ocr_image(temp_path)
    result = amount_extractor.extract_amounts_from_ocr(ocr_data)
    final_json = amount_extractor.assemble_final_json(result)

    # Show result nicely
    st.subheader("Extracted Amounts")
    st.json(final_json)
