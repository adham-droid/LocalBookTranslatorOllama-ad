// Fork modification 2026-12-08; GPL-3.0.
const projectForm = document.getElementById("project-form");
projectForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = projectForm.querySelector("button");
  const message = document.getElementById("project-message");
  button.disabled = true;
  try {
    const response = await fetch("/api/projects", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(Object.fromEntries(new FormData(projectForm)))
    });
    const data = await response.json();
    if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "ساخت پروژه ناموفق بود.");
    message.textContent = data.message;
    window.location.reload();
  } catch (error) {
    message.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});
