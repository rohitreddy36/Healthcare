(() => {
  const form = document.getElementById('chat-form');
  const input = document.getElementById('chat-input');
  const win = document.getElementById('chat-window');
  const relatedWrap = document.getElementById('related');
  const relatedList = document.getElementById('related-list');

  function addMsg(text, who = 'bot') {
    const div = document.createElement('div');
    div.className = `msg ${who}`;
    div.innerHTML = escapeHtml(text).replace(/\n/g, '<br>');
    win.appendChild(div);
    win.scrollTop = win.scrollHeight;
  }

  async function send(question) {
    addMsg(question, 'user');
    const thinking = document.createElement('div');
    thinking.className = 'msg bot';
    thinking.textContent = '…';
    win.appendChild(thinking);
    win.scrollTop = win.scrollHeight;

    try {
      const data = await api('/api/chat', { method: 'POST', body: { message: question } });
      thinking.remove();
      addMsg(data.answer, 'bot');

      if (data.related && data.related.length) {
        relatedWrap.hidden = false;
        relatedList.innerHTML = data.related.map((q) =>
          `<span class="chip" data-q="${escapeHtml(q)}">${escapeHtml(q)}</span>`
        ).join('');
        relatedList.querySelectorAll('.chip').forEach((c) => {
          c.addEventListener('click', () => {
            input.value = c.dataset.q;
            form.requestSubmit();
          });
        });
      } else {
        relatedWrap.hidden = true;
      }
    } catch (e) {
      thinking.remove();
      addMsg('Sorry, something went wrong: ' + e.message, 'bot');
    }
  }

  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const v = input.value.trim();
    if (!v) return;
    input.value = '';
    send(v);
  });
})();
