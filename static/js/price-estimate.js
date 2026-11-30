document.addEventListener("htmx:beforeSwap", event => {
  const { target, xhr } = event.detail;
  if (target?.id !== "quote-result-target" || xhr.status !== 400) return;
  const message = document.createElement("p");
  message.setAttribute("role", "status");
  message.textContent = xhr.responseText;
  target.replaceChildren(message);
});
