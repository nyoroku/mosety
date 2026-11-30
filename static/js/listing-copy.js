document.addEventListener("click", async event => {
  const button = event.target.closest("[data-copy-field]");
  if (!button) return;
  const field = button.parentElement.querySelector("textarea");
  field.focus();
  field.select();
  try {
    await navigator.clipboard.writeText(field.value);
    button.textContent = "Copied";
  } catch {
    button.textContent = "Selected — press Ctrl+C or Command+C";
  }
});
