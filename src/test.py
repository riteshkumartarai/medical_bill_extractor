from PIL import Image
import pytesseract

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

img_path = r"C:\python program\Hackathon\PS_Bill_price\data\sample_bill.jpg"
text = pytesseract.image_to_string(Image.open(img_path))
print(text)
