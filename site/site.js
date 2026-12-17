const status = document.querySelector('#copy-status');

for (const button of document.querySelectorAll('.copy-button')) {
  button.hidden = false;
  button.addEventListener('click', async () => {
    const commands = button.closest('details').querySelector('code').textContent;
    const harness = button.closest('details').querySelector('summary').textContent;
    button.disabled = true;
    status.textContent = '';
    try {
      await navigator.clipboard.writeText(commands);
      status.textContent = `${harness} commands copied.`;
    } catch {
      status.textContent = `Could not copy ${harness} commands. Select and copy the text below.`;
    } finally {
      button.disabled = false;
    }
  });
}
