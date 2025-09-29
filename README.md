# AI-Powered Amount Detection in Medical Documents

## Project Overview

The **AI-Powered Amount Detection** system automatically extracts financial amounts from medical bills or receipts. It supports **typed or scanned documents**, even if crumpled or partially visible, by combining OCR, numeric normalization, and contextual classification. The output is a structured JSON containing labeled amounts with provenance and confidence scores.

---

## Features

1. **OCR / Text Extraction**

   * Extracts raw numeric tokens from text or images.
   * Corrects OCR misreads (e.g., `l200` → `1200`, `T0tal` → `Total`).
   * Provides confidence scores for extracted tokens.

2. **Numeric Normalization**

   * Converts OCR tokens into standard numeric values.
   * Handles digit corrections and common OCR errors.
   * Outputs a normalization confidence score.

3. **Contextual Classification**

   * Classifies amounts based on surrounding text (e.g., `total_bill`, `paid`, `due`).
   * Provides per-amount classification confidence.

4. **Structured JSON Output**

   * Returns labeled amounts with currency and provenance.
   * Provides status indicating success or failure (e.g., noisy documents).

---

## Installation

```bash
git clone https://github.com/your-username/medical-amount-detection.git
cd medical-amount-detection
python -m venv venv
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

---

## Usage

### Text Input

```python
from amount_detection import detect_amounts

text_input = "Total: INR 1200 | Paid: 1000 | Due: 200 | Discount: 10%"
result = detect_amounts(text_input)
print(result)
```

### Image Input

```python
from amount_detection import detect_amounts_from_image

image_path = "sample_bill.jpg"
result = detect_amounts_from_image(image_path)
print(result)
```

---

## Output Schema

### Raw Tokens

```json
{
  "raw_tokens": ["1200","1000","200","10%"],
  "currency_hint": "INR",
  "confidence": 0.74
}
```

### Normalized Amounts

```json
{
  "normalized_amounts": [1200,1000,200],
  "normalization_confidence": 0.82
}
```

### Classified Amounts

```json
{
  "amounts": [
    {"type":"total_bill","value":1200},
    {"type":"paid","value":1000},
    {"type":"due","value":200}
  ],
  "confidence": 0.80
}
```

### Final Output

```json
{
  "currency": "INR",
  "amounts": [
    {"type":"total_bill","value":1200,"source":"text: 'Total: INR 1200'"},
    {"type":"paid","value":1000,"source":"text: 'Paid: 1000'"},
    {"type":"due","value":200,"source":"text: 'Due: 200'"}
  ],
  "status":"ok"
}
```

### Guardrail / Exit Condition

```json
{"status":"no_amounts_found","reason":"document too noisy"}
```

---

## How It Works

1. **OCR Extraction**: Extracts text from images using OCR (e.g., Tesseract).
2. **Token Detection**: Identifies numeric tokens and potential currencies.
3. **Normalization**: Corrects OCR errors and converts tokens to numeric values.
4. **Context Classification**: Labels amounts based on keywords in surrounding text.
5. **Final JSON Output**: Combines currency, amounts, provenance, and status.

---

## Dependencies

* Python >= 3.8
* `pytesseract`
* `opencv-python`
* `numpy`
* `regex`
* `json`

---

## Future Enhancements

* Multi-language support for bills and receipts.
* Deep learning-based OCR for noisy or handwritten documents.
* Automatic currency detection from symbols.
* Integration with hospital management systems for automated billing.

---

## License

MIT License – see [LICENSE](LICENSE) for details.
