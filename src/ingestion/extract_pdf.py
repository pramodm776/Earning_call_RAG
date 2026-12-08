
from pathlib import Path
from pypdf import PdfReader


# 1. Define project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


# 2. Extract text from PDF
def extract_text_from_pdf(pdf_path):

    reader = PdfReader(str(pdf_path))

    extracted_pages = []

    print(f"\nReading PDF: {pdf_path.name}")
    print(f"Total pages: {len(reader.pages)}")

    for page_number, page in enumerate(reader.pages, start=1):

        text = page.extract_text() or ""

        if text.strip():
            extracted_pages.append(
                f"\n--- PAGE {page_number} ---\n{text}"
            )

    return "\n".join(extracted_pages)



# Process one uploaded PDF
def process_pdf(pdf_path):

    pdf_path = Path(pdf_path)

    # Extract text
    extracted_text = extract_text_from_pdf(pdf_path)

    if not extracted_text.strip():
        raise ValueError("No readable text found in the PDF.")

    # Create processed directory
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    # Save extracted text
    output_file = PROCESSED_DIR / f"{pdf_path.stem}.txt"

    output_file.write_text(
        extracted_text,
        encoding="utf-8"
    )

    print("PDF extraction successful!")
    print("Extracted text saved:", output_file)

    return output_file



# 3. Main function
def main():

    print("PROJECT ROOT:", PROJECT_ROOT)
    print("RAW DIRECTORY:", RAW_DIR)
    print("PROCESSED DIRECTORY:", PROCESSED_DIR)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    pdf_files = [
        file for file in RAW_DIR.iterdir()
        if file.is_file() and file.suffix.lower() == ".pdf"
    ]

    print("\nPDF FILES FOUND:", len(pdf_files))

    if not pdf_files:
        print("No PDF files found!")
        return

    for pdf_path in pdf_files:

        try:
            extracted_text = extract_text_from_pdf(pdf_path)

            if not extracted_text.strip():
                print("No text found in:", pdf_path.name)
                continue

            output_file = PROCESSED_DIR / f"{pdf_path.stem}.txt"

            output_file.write_text(
                extracted_text,
                encoding="utf-8"
            )

            print("\nSUCCESS!")
            print("Saved:", output_file)
            print("Characters:", len(extracted_text))

        except Exception as error:
            print("ERROR:", repr(error))


# 4. Execute program
if __name__ == "__main__":
    main()
