(() => {
  const $ = (id) => document.getElementById(id);
  const steps = [1, 2, 3].map((n) => $(`step-${n}`));
  const stepPills = document.querySelectorAll('.stepper .step');
  let context = { text: '', followUp: [] };

  function showStep(n) {
    steps.forEach((el, i) => { if (el) el.hidden = i !== n - 1; });
    stepPills.forEach((el) => {
      const s = Number(el.dataset.step);
      el.classList.toggle('active', s === n);
      el.classList.toggle('done', s < n);
    });
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  $('analyze-btn').addEventListener('click', async () => {
    const text = $('symptom-text').value.trim();
    const err = $('analyze-error');
    err.hidden = true;
    if (!text) { err.hidden = false; err.textContent = 'Please describe what you are feeling.'; return; }
    try {
      const data = await api('/api/symptoms/analyze', { method: 'POST', body: { text } });
      context.text = text;
      context.followUp = data.follow_up_symptoms || [];

      const list = $('follow-up-list');
      if (context.followUp.length === 0) {
        list.innerHTML = '<p class="muted small">No extra symptom suggestions — you can continue.</p>';
      } else {
        list.innerHTML = context.followUp.map((s) => `
          <label class="chip">
            <input type="checkbox" value="${escapeHtml(s)}" />
            <span>${escapeHtml(s)}</span>
          </label>
        `).join('');
        list.querySelectorAll('.chip input').forEach((input) => {
          input.addEventListener('change', (e) => {
            e.target.closest('.chip').classList.toggle('checked', e.target.checked);
          });
        });
      }
      showStep(2);
    } catch (e) {
      err.hidden = false; err.textContent = e.message;
    }
  });

  $('back-1-btn').addEventListener('click', () => showStep(1));

  $('guidance-btn').addEventListener('click', async () => {
    const selected = Array.from(document.querySelectorAll('#follow-up-list input:checked')).map((i) => i.value);
    const extras = {
      duration_days: Number($('duration-days').value) || 0,
      bother_level: $('bother-level').value,
    };
    try {
      const data = await api('/api/symptoms/guidance', {
        method: 'POST',
        body: { text: context.text, selected, extras },
      });
      renderGuidance(data);
      showStep(3);
    } catch (e) {
      alert(e.message);
    }
  });

  $('restart-btn').addEventListener('click', () => {
    $('symptom-text').value = '';
    $('duration-days').value = 1;
    $('bother-level').value = 'moderate';
    showStep(1);
  });

  function fillList(id, items) {
    const el = $(id);
    if (!el) return;
    if (!items || !items.length) { el.innerHTML = '<li class="muted">—</li>'; return; }
    el.innerHTML = items.map((t) => `<li>${escapeHtml(t)}</li>`).join('');
  }

  function renderGuidance({ severity, guidance, top_conditions, disclaimer }) {
    const sevText = {
      low: 'Symptoms look mild. Self-care steps below are usually enough.',
      moderate: 'Symptoms are moderate. Take the steps below and watch closely over the next 24–48 hours.',
      high: 'Some of your symptoms can be more serious. Please review the "When to seek care" section carefully and consider contacting a clinician.',
    }[severity] || '';
    const banner = $('severity-banner');
    banner.className = `severity-banner ${severity}`;
    banner.textContent = sevText;

    fillList('g-immediate', guidance.immediate);
    fillList('g-home', guidance.home_care);
    const meals = guidance.diet?.meals || {};
    $('g-meals').innerHTML = Object.entries(meals).map(([k, v]) =>
      `<li><strong>${escapeHtml(k)}:</strong> ${escapeHtml(v)}</li>`
    ).join('') || '<li class="muted">—</li>';
    fillList('g-include', guidance.diet?.include);
    fillList('g-reduce', guidance.diet?.reduce);
    $('g-why').textContent = guidance.diet?.why || '';
    fillList('g-safe', guidance.activity?.safe);
    fillList('g-avoid', guidance.activity?.avoid);
    fillList('g-relief', guidance.relief);
    fillList('g-seek', guidance.seek_care);

    const concernsEl = $('g-concerns');
    concernsEl.innerHTML = (top_conditions || []).map((c) => `
      <li><span>${escapeHtml(c.condition)}</span><span class="confidence">${c.confidence}% match</span></li>
    `).join('') || '<li class="muted">—</li>';
    $('g-disclaimer').textContent = disclaimer || '';
  }
})();
