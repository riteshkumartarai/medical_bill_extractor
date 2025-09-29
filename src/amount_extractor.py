# import pytesseract
# import argparse, re, json, os
# from PIL import Image
# import numpy as np

# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# # try to import cv2 and pytesseract
# try:
#     import cv2
#     import pytesseract
#     from pytesseract import Output
# except Exception as e:
#     raise SystemExit("Missing dependencies. Run: pip install pytesseract opencv-python Pillow numpy")

# OCR_NUMERIC_CHARS = "0123456789OIlSBoilsb.,%"

# def preprocess_image(path):
#     # read, grayscale, denoise, threshold a bit
#     img = cv2.imread(path)
#     if img is None:
#         raise FileNotFoundError(f"Image not found: {path}")
#     gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
#     gray = cv2.resize(gray, None, fx=1.0, fy=1.0, interpolation=cv2.INTER_LINEAR)
#     gray = cv2.fastNlMeansDenoising(gray, None, h=10)
#     _, th = cv2.threshold(gray, 0, 255, cv2.THRESH_OTSU + cv2.THRESH_BINARY)
#     return th

# def ocr_image(path):
#     img = preprocess_image(path)
#     data = pytesseract.image_to_data(img, output_type=Output.DICT)
#     # full text
#     words = data['text']
#     confs = data['conf']
#     full_text = " ".join([w for w in words if w.strip() != ""])
#     return {
#         "full_text": full_text,
#         "words": words,
#         "confs": confs
#     }

# def ocr_from_text_input(text):
#     # If user passes a text directly, we'll treat it as perfect OCR (conf=100)
#     tokens = text.split()
#     return {
#         "full_text": text,
#         "words": tokens,
#         "confs": [100]*len(tokens)
#     }

# # Replace likely OCR-misread letters inside candidate numeric token only
# REPLACEMENTS = str.maketrans({
#     "O":"0","o":"0","l":"1","I":"1","i":"1",
#     "S":"5","s":"5","B":"8"
# })

# def clean_numeric_token(raw):
#     """Return (value, is_percent, cleaned_str) or (None, False, cleaned) if can't parse."""
#     s = str(raw)
#     # remove currency words & symbols but keep % if present
#     s = re.sub(r'(?i)\b(rs|inr|usd|\$|₹)\b', '', s)
#     s = s.replace(',', '')
#     s = s.strip()
#     is_percent = '%' in s
#     # translate OCR letters
#     s2 = s.translate(REPLACEMENTS)
#     # remove spaces
#     s2 = s2.replace(' ', '')
#     # keep digits and . and -
#     s2 = re.sub(r'[^0-9\.\-]', '', s2)
#     if s2 == "":
#         return None, False, s2
#     # parse
#     try:
#         if is_percent:
#             val = float(s2)
#             return val, True, s2
#         if '.' in s2:
#             val = float(s2)
#             return val, False, s2
#         else:
#             val = int(s2)
#             return val, False, s2
#     except Exception:
#         return None, False, s2

# def detect_currency(full_text):
#     if re.search(r'₹|\bINR\b|\bRs\b', full_text, re.I):
#         return "INR"
#     if re.search(r'\$\b|\bUSD\b', full_text, re.I):
#         return "USD"
#     return None

# # classification keywords
# KEYWORDS = {
#     "total_bill": ["total", "amount", "grand total", "invoice total", "net total"],
#     "paid": ["paid", "amount paid", "received", "paid via", "paid:"],
#     "due": ["due", "balance", "amount due", "balance due"],
#     "discount": ["discount", "disc", "rebate", "% off", "off"]
# }

# def classify_by_context(full_text, token_str):
#     # find first occurrence of token_str or cleaned digits and get +/- 40 char window
#     match = re.search(re.escape(token_str), full_text, re.I)
#     if not match:
#         cleaned = token_str.translate(REPLACEMENTS)
#         cleaned = re.sub(r'[^0-9\.\-]', '', cleaned)
#         match = re.search(re.escape(cleaned), full_text)
#     if not match:
#         snippet = full_text[:80] if len(full_text) < 160 else full_text[:80] + "..."
#     else:
#         start = max(0, match.start() - 40)
#         end = min(len(full_text), match.end() + 40)
#         snippet = full_text[start:end]
#     snippet_l = snippet.lower()
#     for label, kws in KEYWORDS.items():
#         for kw in kws:
#             if kw in snippet_l:
#                 return label, snippet
#     return "unknown", snippet

# def compute_confidence(token_conf, parsed_ok, class_label):
#     # token_conf: 0..100
#     tc = (token_conf/100.0) if token_conf is not None else 0.6
#     pscore = 1.0 if parsed_ok else 0.1
#     cscore = 0.95 if class_label != "unknown" else 0.6
#     final = 0.5*tc + 0.3*pscore + 0.2*cscore
#     return round(final, 3)

# def extract_amounts_from_ocr(ocr_data):
#     words = ocr_data['words']
#     confs = ocr_data['confs']
#     full_text = ocr_data['full_text']
#     candidates = []
#     i = 0
#     while i < len(words):
#         w = str(words[i]).strip()
#         c = confs[i] if i < len(confs) else 50
#         if re.match(r'^(Rs|INR|₹|\$)$', w, re.I) and i+1 < len(words):
#             cand = f"{w} {words[i+1]}"
#             cand_conf = (float(c) + float(confs[i+1]))/2.0
#             candidates.append( {"raw":cand, "conf":cand_conf} )
#             i += 2
#             continue
#         if re.search(r'[\d%]', w) or any(ch in OCR_NUMERIC_CHARS for ch in w):
#             candidates.append({"raw": w, "conf": float(c)})
#         i += 1

#     raw_tokens_out = []
#     normalized_items = []
#     for cand in candidates:
#         raw = cand['raw']
#         conf = cand['conf'] if cand['conf'] is not None and cand['conf'] != -1 else 50
#         val, is_pct, cleaned = clean_numeric_token(raw)
#         if val is None:
#             continue
#         label, snippet = classify_by_context(full_text, raw)
#         conf_final = compute_confidence(conf, parsed_ok=True, class_label=label)
#         raw_tokens_out.append(raw)
#         normalized_items.append({
#             "raw": raw,
#             "cleaned": cleaned,
#             "value": val,
#             "is_percent": bool(is_pct),
#             "type": label,
#             "provenance": snippet,
#             "confidence": conf_final
#         })

#     currency = detect_currency(full_text)
#     overall_conf = None
#     if normalized_items:
#         overall_conf = round(sum(it["confidence"] for it in normalized_items)/len(normalized_items), 3)

#     return {
#         "raw_tokens": raw_tokens_out,
#         "normalized_items": normalized_items,
#         "currency": currency,
#         "confidence": overall_conf
#     }

# def assemble_final_json(result):
#     if not result['normalized_items']:
#         return {"status":"no_amounts_found","reason":"document too noisy or no numeric tokens found"}
#     amounts = []
#     for it in result['normalized_items']:
#         entry = {
#             "type": it["type"],
#             "value": it["value"],
#             "source": f"text: '{it['provenance']}'",
#             "confidence": it["confidence"]
#         }
#         if it["is_percent"]:
#             entry["unit"] = "%"
#         amounts.append(entry)
#     final = {
#         "currency": result['currency'] or "unknown",
#         "amounts": amounts,
#         "status": "ok",
#         "confidence": result['confidence']
#     }
#     return final

# def main():
#     parser = argparse.ArgumentParser(description="Amount extractor from bill/receipt images or text")
#     parser.add_argument("--image", help="Path to bill/receipt image (jpg/png/pdf page)")
#     parser.add_argument("--text", help="Raw text input (skip OCR)")
#     args = parser.parse_args()

#     if not args.image and not args.text:
#         parser.error("Provide --image or --text")

#     if args.image:
#         ocr_data = ocr_image(args.image)
#     else:
#         ocr_data = ocr_from_text_input(args.text)

#     result = extract_amounts_from_ocr(ocr_data)
#     final = assemble_final_json(result)
#     print(json.dumps(final, indent=2))

# if __name__ == "__main__":
#     main()









# import argparse, re, json
# import os
# from PIL import Image
# import numpy as np

# # OCR libraries
# try:
#     import cv2
#     import pytesseract
#     from pytesseract import Output
# except Exception as e:
#     raise SystemExit("Missing dependencies. Run: pip install pytesseract opencv-python Pillow numpy")

# # set path for tesseract executable
# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# OCR_NUMERIC_CHARS = "0123456789OIlSBoilsb.,%"

# def preprocess_image(path):
#     img = cv2.imread(path)
#     if img is None:
#         raise FileNotFoundError(f"Image not found: {path}")
#     gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
#     gray = cv2.resize(gray, None, fx=1.0, fy=1.0, interpolation=cv2.INTER_LINEAR)
#     gray = cv2.fastNlMeansDenoising(gray, None, h=10)
#     _, th = cv2.threshold(gray, 0, 255, cv2.THRESH_OTSU + cv2.THRESH_BINARY)
#     return th

# def ocr_image(path):
#     img = preprocess_image(path)
#     data = pytesseract.image_to_data(img, output_type=Output.DICT)
#     words = data['text']
#     confs = data['conf']
#     full_text = " ".join([w for w in words if w.strip() != ""])
#     return {
#         "full_text": full_text,
#         "words": words,
#         "confs": confs
#     }

# def ocr_from_text_input(text):
#     tokens = text.split()
#     return {
#         "full_text": text,
#         "words": tokens,
#         "confs": [100]*len(tokens)
#     }

# # replacements for OCR mistakes
# REPLACEMENTS = str.maketrans({
#     "O":"0","o":"0","l":"1","I":"1","i":"1",
#     "S":"5","s":"5","B":"8"
# })

# def clean_numeric_token(raw):
#     s = str(raw)
#     s = re.sub(r'(?i)\b(rs|inr|usd|\$|₹)\b', '', s)
#     s = s.replace(',', '').strip()
#     is_percent = '%' in s
#     s2 = s.translate(REPLACEMENTS).replace(' ', '')
#     s2 = re.sub(r'[^0-9\.\-]', '', s2)
#     if s2 == "": return None, False, s2
#     try:
#         if is_percent: return float(s2), True, s2
#         if '.' in s2: return float(s2), False, s2
#         return int(s2), False, s2
#     except: return None, False, s2

# def detect_currency(full_text):
#     if re.search(r'₹|\bINR\b|\bRs\b', full_text, re.I): return "INR"
#     if re.search(r'\$|\bUSD\b', full_text, re.I): return "USD"
#     return None

# KEYWORDS = {
#     "total_bill": ["total", "amount", "grand total", "invoice total", "net total"],
#     "paid": ["paid", "amount paid", "received", "paid via", "paid:"],
#     "due": ["due", "balance", "amount due", "balance due"],
#     "discount": ["discount", "disc", "rebate", "% off", "off"]
# }

# def classify_by_context(full_text, token_str):
#     match = re.search(re.escape(token_str), full_text, re.I)
#     if not match:
#         cleaned = re.sub(r'[^0-9\.\-]', '', token_str.translate(REPLACEMENTS))
#         match = re.search(re.escape(cleaned), full_text)
#     snippet = full_text[max(0,(match.start()-40 if match else 0)): (match.end()+40 if match else 80)]
#     snippet_l = snippet.lower()
#     for label, kws in KEYWORDS.items():
#         if any(kw in snippet_l for kw in kws): return label, snippet
#     return "unknown", snippet

# def compute_confidence(token_conf, parsed_ok, class_label):
#     tc = (token_conf/100.0) if token_conf else 0.6
#     pscore = 1.0 if parsed_ok else 0.1
#     cscore = 0.95 if class_label != "unknown" else 0.6
#     return round(0.5*tc + 0.3*pscore + 0.2*cscore, 3)

# def extract_amounts_from_ocr(ocr_data):
#     words, confs, full_text = ocr_data['words'], ocr_data['confs'], ocr_data['full_text']
#     candidates = []
#     i = 0
#     while i < len(words):
#         w = str(words[i]).strip()
#         c = confs[i] if i < len(confs) else 50
#         if re.match(r'^(Rs|INR|₹|\$)$', w, re.I) and i+1 < len(words):
#             cand = f"{w} {words[i+1]}"
#             cand_conf = (float(c) + float(confs[i+1]))/2.0
#             candidates.append({"raw":cand, "conf":cand_conf})
#             i += 2
#             continue
#         if re.search(r'[\d%]', w) or any(ch in OCR_NUMERIC_CHARS for ch in w):
#             candidates.append({"raw": w, "conf": float(c)})
#         i += 1

#     normalized_items = []
#     for cand in candidates:
#         raw, conf = cand['raw'], cand['conf'] or 50
#         val, is_pct, cleaned = clean_numeric_token(raw)
#         if val is None: continue
#         label, snippet = classify_by_context(full_text, raw)
#         conf_final = compute_confidence(conf, True, label)
#         normalized_items.append({
#             "raw": raw, "cleaned": cleaned, "value": val,
#             "is_percent": bool(is_pct), "type": label,
#             "provenance": snippet, "confidence": conf_final
#         })

#     currency = detect_currency(full_text)
#     overall_conf = round(sum(it["confidence"] for it in normalized_items)/len(normalized_items), 3) if normalized_items else None
#     return {"normalized_items": normalized_items, "currency": currency, "confidence": overall_conf}

# def assemble_final_json(result):
#     if not result['normalized_items']:
#         return {"status":"no_amounts_found","reason":"document too noisy or no numeric tokens found"}
#     amounts = []
#     for it in result['normalized_items']:
#         entry = {
#             "type": it["type"], "value": it["value"],
#             "source": f"text: '{it['provenance']}'",
#             "confidence": it["confidence"]
#         }
#         if it["is_percent"]: entry["unit"] = "%"
#         amounts.append(entry)
#     return {"currency": result['currency'] or "unknown", "amounts": amounts, "status":"ok", "confidence": result['confidence']}

# def main():
#     parser = argparse.ArgumentParser(description="Amount extractor from bill/receipt images or text")
#     parser.add_argument("--image", help="Path to bill/receipt image (jpg/png)")
#     parser.add_argument("--text", help="Raw text input (skip OCR)")
#     args = parser.parse_args()

#     ocr_data = ocr_image(args.image) if args.image else ocr_from_text_input(args.text)
#     result = extract_amounts_from_ocr(ocr_data)
#     print(json.dumps(assemble_final_json(result), indent=2))

# if __name__ == "__main__":
#     main()





import argparse, re, json
from PIL import Image
import numpy as np

# OCR libraries
try:
    import cv2
    import pytesseract
    from pytesseract import Output
except Exception as e:
    raise SystemExit("Missing dependencies. Run: pip install pytesseract opencv-python Pillow numpy")

# set path for tesseract executable
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

OCR_NUMERIC_CHARS = "0123456789OIlSBoilsb.,%"

def preprocess_image(path):
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(f"Image not found: {path}")
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.fastNlMeansDenoising(gray, None, h=10)
    _, th = cv2.threshold(gray, 0, 255, cv2.THRESH_OTSU + cv2.THRESH_BINARY)
    return th

def ocr_image(path):
    img = preprocess_image(path)
    data = pytesseract.image_to_data(img, output_type=Output.DICT)
    words = data['text']
    confs = data['conf']
    full_text = " ".join([w for w in words if w.strip() != ""])
    return {
        "full_text": full_text,
        "words": words,
        "confs": confs
    }

def ocr_from_text_input(text):
    tokens = text.split()
    return {
        "full_text": text,
        "words": tokens,
        "confs": [100]*len(tokens)
    }

# replacements for OCR mistakes
REPLACEMENTS = str.maketrans({
    "O":"0","o":"0","l":"1","I":"1","i":"1",
    "S":"5","s":"5","B":"8"
})

def clean_numeric_token(raw):
    s = str(raw)
    s = re.sub(r'(?i)\b(rs|inr|usd|\$|₹)\b', '', s)
    s = s.replace(',', '').strip()
    is_percent = '%' in s
    s2 = s.translate(REPLACEMENTS).replace(' ', '')
    s2 = re.sub(r'[^0-9\.\-]', '', s2)
    if s2 == "": return None, False, s2
    try:
        if is_percent: return float(s2), True, s2
        if '.' in s2: return float(s2), False, s2
        return int(s2), False, s2
    except: return None, False, s2

def detect_currency(full_text):
    if re.search(r'₹|\bINR\b|\bRs\b', full_text, re.I): return "INR"
    if re.search(r'\$|\bUSD\b', full_text, re.I): return "USD"
    return None

# keywords for classification
KEYWORDS = {
    "subtotal": ["sub total", "subtotal"],
    "discount": ["discount"],
    "final_amount": ["final amount", "total amount", "grand total", "net total"],
    "paid": ["amount paid", "paid"],
    "balance": ["balance", "due", "amount due"]
}

def classify_by_context(full_text, token_str):
    match = re.search(re.escape(token_str), full_text, re.I)
    snippet = ""
    if match:
        snippet = full_text[max(0, match.start()-40): match.end()+40]
    snippet_l = snippet.lower()
    for label, kws in KEYWORDS.items():
        if any(kw in snippet_l for kw in kws):
            return label, snippet
    return "unknown", snippet

def compute_confidence(token_conf, parsed_ok, class_label):
    tc = (token_conf/100.0) if token_conf else 0.6
    pscore = 1.0 if parsed_ok else 0.1
    cscore = 0.95 if class_label != "unknown" else 0.6
    return round(0.5*tc + 0.3*pscore + 0.2*cscore, 3)

def extract_amounts_from_ocr(ocr_data):
    words, confs, full_text = ocr_data['words'], ocr_data['confs'], ocr_data['full_text']
    candidates = []
    i = 0
    while i < len(words):
        w = str(words[i]).strip()
        c = confs[i] if i < len(confs) else 50
        if re.match(r'^(Rs|INR|₹|\$)$', w, re.I) and i+1 < len(words):
            cand = f"{w} {words[i+1]}"
            cand_conf = (float(c) + float(confs[i+1]))/2.0
            candidates.append({"raw":cand, "conf":cand_conf})
            i += 2
            continue
        if re.search(r'[\d%]', w) or any(ch in OCR_NUMERIC_CHARS for ch in w):
            candidates.append({"raw": w, "conf": float(c)})
        i += 1

    normalized_items = []
    for cand in candidates:
        raw, conf = cand['raw'], cand['conf'] or 50
        val, is_pct, cleaned = clean_numeric_token(raw)
        if val is None: continue
        label, snippet = classify_by_context(full_text, raw)
        conf_final = compute_confidence(conf, True, label)
        normalized_items.append({
            "raw": raw, "cleaned": cleaned, "value": val,
            "is_percent": bool(is_pct), "type": label,
            "provenance": snippet, "confidence": conf_final
        })

    currency = detect_currency(full_text)
    overall_conf = round(sum(it["confidence"] for it in normalized_items)/len(normalized_items), 3) if normalized_items else None
    return {"normalized_items": normalized_items, "currency": currency, "confidence": overall_conf, "full_text": full_text}

# direct keyword-based extraction
def extract_key_amounts(full_text):
    results = []
    for label, kws in KEYWORDS.items():
        for kw in kws:
            match = re.search(rf"{kw}[:\s]*([\₹\d\.,]+)", full_text, re.I)
            if match:
                raw_val = match.group(1)
                val, is_pct, cleaned = clean_numeric_token(raw_val)
                if val is not None:
                    results.append({
                        "type": label,
                        "value": val,
                        "source": f"text: '{kw} {raw_val}'",
                        "confidence": 0.95
                    })
                break
    return results

def assemble_final_json(result):
    key_amounts = extract_key_amounts(result['full_text'])
    if not result['normalized_items'] and not key_amounts:
        return {"status":"no_amounts_found","reason":"document too noisy or no numeric tokens found"}

    amounts = []
    for it in result['normalized_items']:
        entry = {
            "type": it["type"], "value": it["value"],
            "source": f"text: '{it['provenance']}'",
            "confidence": it["confidence"]
        }
        if it["is_percent"]: entry["unit"] = "%"
        amounts.append(entry)

    amounts.extend(key_amounts)

    return {
        "currency": result['currency'] or "unknown",
        "amounts": amounts,
        "status":"ok",
        "confidence": result['confidence']
    }

def main():
    parser = argparse.ArgumentParser(description="Amount extractor from bill/receipt images or text")
    parser.add_argument("--image", help="Path to bill/receipt image (jpg/png)")
    parser.add_argument("--text", help="Raw text input (skip OCR)")
    args = parser.parse_args()

    ocr_data = ocr_image(args.image) if args.image else ocr_from_text_input(args.text)
    result = extract_amounts_from_ocr(ocr_data)
    print(json.dumps(assemble_final_json(result), indent=2))

if __name__ == "__main__":
    main()







