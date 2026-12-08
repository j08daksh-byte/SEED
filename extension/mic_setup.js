document.getElementById("btnGrantMic")?.addEventListener("click", async () => {
  const statusEl = document.getElementById("micStatus");
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    stream.getTracks().forEach((t) => t.stop());
    statusEl.className = "ok";
    statusEl.textContent = "Microphone enabled! Return to the MILO side panel and click the Mic icon.";
  } catch (err) {
    statusEl.className = "err";
    statusEl.textContent = `Blocked (${err?.name || "PermissionDenied"}). Check Edge Site Permissions (edge://settings/content/microphone) or Windows Privacy -> Microphone, or type directly in MILO.`;
  }
});
