const copy = document.querySelector("#copy");
const status = document.querySelector("#copy-status");

if (navigator.clipboard) {
  copy.hidden = false;
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(document.querySelector("#command").textContent);
      status.textContent = "Installer command copied.";
      copy.textContent = "Copied";
    } catch {
      status.textContent = "Could not copy the command.";
      copy.textContent = "Copy failed";
    }
  });
}
