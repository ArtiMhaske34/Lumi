from pypdf import PdfReader
from pptx import Presentation
from docx import Document


def extract_text(file_path):

    suffix = file_path.lower().rsplit(".", 1)[-1] if "." in file_path else ""

    if suffix in {"txt", "md"}:

        with open(
            file_path,
            "r",
            encoding="utf-8",
            errors="ignore"
        ) as f:

            return f.read()

    elif suffix == "pdf":

        text = ""

        reader = PdfReader(file_path)

        for page in reader.pages:

            text += page.extract_text() or ""

        return text

    elif suffix == "pptx":

        text = ""

        presentation = Presentation(file_path)

        for slide in presentation.slides:

            for shape in slide.shapes:

                if hasattr(shape, "text"):

                    text += shape.text + "\n"

        return text

    elif suffix == "docx":
        document = Document(file_path)
        return "\n".join(paragraph.text for paragraph in document.paragraphs)

    raise ValueError(f"Unsupported document type: {suffix or 'unknown'}")
