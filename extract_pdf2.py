import PyPDF2

pdf_path = r"d:\Qoder\TKO-workshop\notion\wp-solution-guide-to-ot-cybersecurity.pdf"

with open(pdf_path, 'rb') as f:
    reader = PyPDF2.PdfReader(f)
    print(f"Total pages: {len(reader.pages)}")
    all_text = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if text.strip():
            all_text.append(f"\n--- Page {i+1} ---\n{text}")

with open("pdf_extract.txt", "w", encoding="utf-8") as out:
    out.write("\n".join(all_text))
print("Saved to pdf_extract.txt")
