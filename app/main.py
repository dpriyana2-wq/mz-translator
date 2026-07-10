import asyncio
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException, Request, Form
from fastapi.responses import FileResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from .config import settings
from .db import init_db, create_job, get_job, list_jobs, get_pages, upsert_page, update_job
from .worker import worker_loop, enqueue


def is_authenticated(request: Request) -> bool:
    if not settings.admin_password:
        return True
    return bool(request.session.get("authenticated"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    # Pulihkan pekerjaan yang terhenti saat server restart.
    for job in list_jobs():
        if job["status"] in {"queued", "processing"}:
            update_job(job["id"], status="queued")
            enqueue(job["id"])
    workers = [asyncio.create_task(worker_loop()) for _ in range(max(1, settings.worker_concurrency))]
    yield
    for worker in workers:
        worker.cancel()


app = FastAPI(title="Mediamaz AI Document Translator", lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key=settings.session_secret, same_site="lax", https_only=False)
BASE = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/login")
def login_page(request: Request):
    if is_authenticated(request):
        return RedirectResponse("/", status_code=303)
    return templates.TemplateResponse("login.html", {"request": request, "error": None})


@app.post("/login")
def login(request: Request, password: str = Form(...)):
    if not settings.admin_password or password == settings.admin_password:
        request.session["authenticated"] = True
        return RedirectResponse("/", status_code=303)
    return templates.TemplateResponse("login.html", {"request": request, "error": "Password salah."}, status_code=401)


@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)


@app.middleware("http")
async def protect_routes(request: Request, call_next):
    public = {"/login", "/health"}
    if request.url.path.startswith("/static/") or request.url.path in public:
        return await call_next(request)
    if not is_authenticated(request):
        if request.url.path.startswith("/api/"):
            return JSONResponse({"detail": "Belum login"}, status_code=401)
        return RedirectResponse("/login", status_code=303)
    return await call_next(request)


@app.get("/")
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/jobs")
async def upload(files: list[UploadFile] = File(...)):
    jobs = []
    for uploaded in files:
        if not uploaded.filename or not uploaded.filename.lower().endswith(".pdf"):
            raise HTTPException(400, "Semua file harus berformat PDF")
        job_id = uuid.uuid4().hex
        safe_name = Path(uploaded.filename).name
        destination = settings.data_dir / "uploads" / f"{job_id}-{safe_name}"
        size = 0
        with destination.open("wb") as output:
            while chunk := await uploaded.read(1024 * 1024):
                size += len(chunk)
                if size > settings.max_upload_mb * 1024 * 1024:
                    output.close()
                    destination.unlink(missing_ok=True)
                    raise HTTPException(413, f"File melebihi {settings.max_upload_mb} MB")
                output.write(chunk)
        create_job(job_id, safe_name, destination)
        enqueue(job_id)
        jobs.append(get_job(job_id))
    return jobs


@app.get("/api/jobs")
def jobs():
    return list_jobs()


@app.get("/api/jobs/{job_id}")
def job_detail(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Pekerjaan tidak ditemukan")
    job["pages"] = get_pages(job_id)
    return job


@app.post("/api/jobs/{job_id}/retry")
def retry(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Pekerjaan tidak ditemukan")
    for page in get_pages(job_id):
        if page["status"] == "failed":
            upsert_page(job_id, page["page_no"], "queued", error=None)
    update_job(job_id, status="queued", error=None)
    enqueue(job_id)
    return {"ok": True}


@app.get("/api/jobs/{job_id}/download")
def download(job_id: str):
    job = get_job(job_id)
    if not job or not job.get("output_path"):
        raise HTTPException(404, "Hasil belum tersedia")
    path = Path(job["output_path"])
    if not path.exists():
        raise HTTPException(404, "File hasil tidak ditemukan")
    stem = Path(job["filename"]).stem
    return FileResponse(
        path,
        filename=f"{stem}-TERJEMAHAN.docx",
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
