# Mediamaz AI Document Translator — Website

Website privat untuk upload PDF Mandarin/Inggris, proses per halaman melalui OpenAI API, dan unduh hasil Word editable.

## Format hasil

- Arial 11 pt
- line spacing single
- spacing before 0 pt
- spacing after 0 pt
- orientasi portrait/landscape mengikuti tiap halaman sumber

## Deploy ke Railway

1. Buat repository baru di GitHub.
2. Upload seluruh isi folder ini ke repository tersebut.
3. Di Railway pilih **New Project → Deploy from GitHub Repo**.
4. Pilih repository.
5. Tambahkan Variables:
   - `OPENAI_API_KEY`
   - `OPENAI_MODEL` (model yang mendukung input gambar dan Structured Outputs)
   - `ADMIN_PASSWORD`
   - `SESSION_SECRET`
   - `MAX_UPLOAD_MB=250`
   - `RENDER_DPI=170`
   - `WORKER_CONCURRENCY=1`
6. Tambahkan Volume dengan mount path `/data`.
7. Tambahkan variable `DATA_DIR=/data` bila Railway tidak mengisinya sesuai mount path.
8. Buka **Settings → Networking → Generate Domain**.
9. Buka URL website, login, upload PDF, dan unduh Word.

## Catatan penggunaan

Uji awal dengan 1–5 halaman. Setelah hasil sesuai, naikkan bertahap. File scan buram, tabel ekstrem, teks vertikal, atau tulisan tertutup stempel tetap perlu review manusia.
