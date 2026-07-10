import base64, json
from pathlib import Path
import fitz
from openai import OpenAI
from .config import settings
from .schemas import PageTranslation

PROMPT = (Path(__file__).resolve().parent.parent / "prompts" / "translator_system.txt").read_text(encoding="utf-8")

def render_page(pdf_path: Path, page_no: int, output_path: Path):
    doc = fitz.open(pdf_path)
    page = doc[page_no - 1]
    zoom = settings.render_dpi / 72
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
    pix.save(output_path)
    rect = page.rect
    orientation = "landscape" if rect.width > rect.height else "portrait"
    doc.close()
    return orientation, float(rect.width), float(rect.height)

def translate_page(pdf_path: Path, page_no: int, image_path: Path) -> PageTranslation:
    orientation, width, height = render_page(pdf_path, page_no, image_path)
    b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")
    client = OpenAI(api_key=settings.openai_api_key)
    user_text = (
        f"Terjemahkan halaman {page_no}. Metadata wajib: orientation={orientation}, "
        f"page_width_pt={width:.2f}, page_height_pt={height:.2f}. "
        "Analisis seluruh halaman gambar, termasuk tabel, stempel, header, footer, dan teks kecil."
    )
    response = client.responses.parse(
        model=settings.openai_model,
        input=[
            {"role":"system", "content":[{"type":"input_text", "text":PROMPT}]},
            {"role":"user", "content":[
                {"type":"input_text", "text":user_text},
                {"type":"input_image", "image_url":f"data:image/png;base64,{b64}", "detail":"high"}
            ]}
        ],
        text_format=PageTranslation,
    )
    result = response.output_parsed
    if result is None:
        raise RuntimeError("Model tidak mengembalikan structured output yang valid")
    result.page_number = page_no
    result.orientation = orientation
    result.page_width_pt = width
    result.page_height_pt = height
    return result

def save_result(result: PageTranslation, path: Path):
    path.write_text(result.model_dump_json(indent=2), encoding="utf-8")

def load_result(path: Path) -> PageTranslation:
    return PageTranslation.model_validate_json(path.read_text(encoding="utf-8"))
