/* Shared page behaviour: mobile menu, footer year, copy buttons on code */
{
  const btn = document.querySelector(".menu"), nav = document.querySelector(".nav");
  if (btn && nav) btn.addEventListener("click", () => {
    const open = nav.classList.toggle("open");
    btn.setAttribute("aria-expanded", open);
  });
  const y = document.getElementById("year");
  if (y) y.textContent = new Date().getFullYear();
  document.querySelectorAll(".code .copy").forEach((b) => b.addEventListener("click", async () => {
    const text = b.parentElement.querySelector("code").textContent;
    try { await navigator.clipboard.writeText(text); b.textContent = "Copied"; }
    catch (e) { b.textContent = "Select and copy"; }
    setTimeout(() => (b.textContent = "Copy"), 1800);
  }));
}
{
  // model list: open beside the article on desktop, a collapsed toggle on phones
  const dn = document.querySelector(".docnav details");
  if (dn && matchMedia("(min-width: 961px)").matches) dn.open = true;
}
