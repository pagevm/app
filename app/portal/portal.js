const preview = document.querySelector('#preview');
if (preview) {
  const inputs = [...preview.querySelectorAll('input')];
  const results = document.querySelector('#results');
  const error = document.querySelector('#error');
  function update() {
    const valid = inputs.every(input => input.validity.valid && !input.value.startsWith('sk-'));
    error.hidden = valid;
    results.hidden = !valid;
    const [org, project, workspace, handle, device, alias] = inputs.map(input => input.value);
    const path = 'onitok.com/' + [org, project, workspace, handle].join('/');
    const addresses = [
      'scope://' + path,
      'service://' + path + '/' + alias,
      'proc://device/' + device + '/llm/chat/v1',
      'tellmesh/' + device + '/' + alias + ':latest',
    ];
    results.querySelectorAll('code').forEach((el, i) => { el.textContent = valid ? addresses[i] : ''; });
  }
  preview.addEventListener('input', update);
  update();
}
document.querySelectorAll('.copy').forEach(button => {
  button.addEventListener('click', async () => {
    const code = button.previousElementSibling;
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = 'Gotowe';
    } catch {
      const selection = window.getSelection();
      selection.selectAllChildren(code);
      button.textContent = 'Zaznaczono';
    }
    setTimeout(() => { button.textContent = 'Kopiuj'; }, 1800);
  });
});
