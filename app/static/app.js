const jobsEl = document.getElementById('jobs');
const messageEl = document.getElementById('message');
const form = document.getElementById('uploadForm');
const uploadButton = document.getElementById('uploadButton');

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>'"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));
}

function statusLabel(status) {
  const labels = {
    queued: 'Menunggu', processing: 'Sedang diproses', completed: 'Selesai',
    completed_with_warnings: 'Selesai dengan peringatan', failed: 'Gagal'
  };
  return labels[status] || status;
}

async function loadJobs() {
  const response = await fetch('/api/jobs');
  if (!response.ok) return;
  const jobs = await response.json();
  if (!jobs.length) {
    jobsEl.innerHTML = '<p class="muted">Belum ada dokumen.</p>';
    return;
  }
  jobsEl.innerHTML = jobs.map(job => {
    const total = job.total_pages || 0;
    const done = job.completed_pages || 0;
    const pct = total ? Math.round((done / total) * 100) : 0;
    const downloadable = ['completed', 'completed_with_warnings'].includes(job.status);
    return `<article class="job">
      <div class="job-head"><strong>${escapeHtml(job.filename)}</strong><span class="status ${escapeHtml(job.status)}">${escapeHtml(statusLabel(job.status))}</span></div>
      <div class="progress"><span style="width:${pct}%"></span></div>
      <p>${done}/${total || '?'} halaman selesai${job.failed_pages ? ` · ${job.failed_pages} gagal` : ''}</p>
      ${job.error ? `<details><summary>Lihat error</summary><pre>${escapeHtml(job.error)}</pre></details>` : ''}
      <div class="actions">
        ${downloadable ? `<a class="button" href="/api/jobs/${job.id}/download">Unduh Word</a>` : ''}
        ${job.failed_pages || job.status === 'failed' ? `<button onclick="retryJob('${job.id}')" class="secondary">Ulangi yang gagal</button>` : ''}
      </div>
    </article>`;
  }).join('');
}

async function retryJob(id) {
  await fetch(`/api/jobs/${id}/retry`, {method:'POST'});
  loadJobs();
}

form.addEventListener('submit', async event => {
  event.preventDefault();
  const files = document.getElementById('files').files;
  if (!files.length) return;
  const data = new FormData();
  for (const file of files) data.append('files', file);
  uploadButton.disabled = true;
  messageEl.textContent = 'Sedang mengunggah…';
  try {
    const response = await fetch('/api/jobs', {method:'POST', body:data});
    const body = await response.json();
    if (!response.ok) throw new Error(body.detail || 'Upload gagal');
    messageEl.textContent = 'File berhasil masuk antrean.';
    form.reset();
    loadJobs();
  } catch (error) {
    messageEl.textContent = error.message;
  } finally {
    uploadButton.disabled = false;
  }
});

document.getElementById('refresh').addEventListener('click', loadJobs);
loadJobs();
setInterval(loadJobs, 5000);
