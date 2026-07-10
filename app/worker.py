import asyncio, json, traceback
from pathlib import Path
import fitz
from .config import settings
from .db import get_job, update_job, upsert_page, get_pages
from .translator import translate_page, save_result, load_result
from .docx_builder import build_docx

queue: asyncio.Queue[str] = asyncio.Queue()

def recalc(job_id):
    pages = get_pages(job_id)
    completed = sum(p["status"] == "completed" for p in pages)
    failed = sum(p["status"] == "failed" for p in pages)
    update_job(job_id, completed_pages=completed, failed_pages=failed)

async def process_job(job_id: str):
    job = get_job(job_id)
    if not job: return
    source = Path(job["source_path"])
    try:
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY belum diisi pada file .env")
        doc = fitz.open(source); total = len(doc); doc.close()
        update_job(job_id, status="processing", total_pages=total, error=None)
        job_page_dir = settings.data_dir / "pages" / job_id; job_page_dir.mkdir(parents=True, exist_ok=True)
        for page_no in range(1, total + 1):
            existing = next((p for p in get_pages(job_id) if p["page_no"] == page_no), None)
            if existing and existing["status"] == "completed": continue
            upsert_page(job_id, page_no, "processing", increment_attempt=True)
            try:
                img = job_page_dir / f"page-{page_no:05d}.png"
                js = job_page_dir / f"page-{page_no:05d}.json"
                result = await asyncio.to_thread(translate_page, source, page_no, img)
                save_result(result, js)
                upsert_page(job_id, page_no, "completed", json_path=js)
            except Exception as exc:
                upsert_page(job_id, page_no, "failed", error=str(exc))
            recalc(job_id)
        page_rows = get_pages(job_id)
        completed_paths = [Path(p["json_path"]) for p in page_rows if p["status"] == "completed" and p["json_path"]]
        if not completed_paths:
            raise RuntimeError("Tidak ada halaman yang berhasil diterjemahkan")
        results = [load_result(p) for p in completed_paths]
        out = settings.data_dir / "outputs" / f"{job_id}.docx"
        await asyncio.to_thread(build_docx, results, out, job["filename"])
        failed = sum(p["status"] == "failed" for p in get_pages(job_id))
        update_job(job_id, status="completed_with_warnings" if failed else "completed", output_path=str(out))
    except Exception as exc:
        update_job(job_id, status="failed", error=f"{exc}\n{traceback.format_exc()[-2000:]}")

async def worker_loop():
    while True:
        job_id = await queue.get()
        try: await process_job(job_id)
        finally: queue.task_done()

def enqueue(job_id: str): queue.put_nowait(job_id)
