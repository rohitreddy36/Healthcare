(() => {
  const $ = (id) => document.getElementById(id);
  const fileInput = $('doc-file');
  const submit = $('doc-submit');
  const filenameEl = $('doc-filename');
  const errEl = $('doc-error');
  const results = $('doc-results');

  fileInput.addEventListener('change', () => {
    const f = fileInput.files?.[0];
    submit.disabled = !f;
    filenameEl.textContent = f ? `Selected: ${f.name} (${Math.round(f.size / 1024)} KB)` : '';
  });

  $('doc-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    errEl.hidden = true;
    const f = fileInput.files?.[0];
    if (!f) return;

    const fd = new FormData();
    fd.append('file', f);
    submit.disabled = true;
    submit.textContent = 'Analyzing…';

    try {
      const res = await fetch('/api/document/analyze', { method: 'POST', body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Upload failed');

      $('doc-summary').textContent = data.summary;
      $('doc-meds').innerHTML = (data.medicines || []).map((m) => `<li>${escapeHtml(m)}</li>`).join('')
        || '<li class="muted">No clear medicine lines detected.</li>';
      $('doc-measures').innerHTML = (data.measurements || []).map((m) =>
        `<tr><td>${escapeHtml(m.name)}</td><td>${escapeHtml(m.value)}</td><td>${escapeHtml(m.unit)}</td></tr>`
      ).join('') || '<tr><td colspan="3" class="muted">No measurements detected.</td></tr>';
      $('doc-questions').innerHTML = (data.questions || []).map((q) => `<li>${escapeHtml(q)}</li>`).join('');
      $('doc-raw').textContent = data.raw_preview || '(no text extracted)';
      results.hidden = false;
      results.scrollIntoView({ behavior: 'smooth', block: 'start' });
    } catch (e) {
      errEl.hidden = false;
      errEl.textContent = e.message;
    } finally {
      submit.disabled = false;
      submit.textContent = 'Analyze document';
    }
  });
})();
