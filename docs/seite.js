// Device choice on the installation page and the copy buttons
{
  const deck = document.getElementById("g-deck"), pc = document.getElementById("g-pc");
  if (deck) {
    let gemerkt = null;
    try { gemerkt = localStorage.getItem("geraet"); } catch {}
    // No remembered choice: a Linux machine with a larger screen than the Steam Deck's is a PC.
    const grosserPc = /Linux/.test(navigator.userAgent) && !/Android/.test(navigator.userAgent) && Math.max(screen.width, screen.height) > 1280;
    if (gemerkt === "g-pc" || (!gemerkt && grosserPc)) pc.checked = true;
    for (const r of [deck, pc]) r.addEventListener("change", () => { try { localStorage.setItem("geraet", r.id); } catch {} });
  }

  const meldung = document.getElementById("meldung");
  for (const knopf of document.querySelectorAll(".kopieren")) knopf.addEventListener("click", async () => {
    // The button copies the command shown right before it.
    const befehl = knopf.parentElement.querySelector(".befehl") ?? knopf.parentElement.previousElementSibling;
    try {
      await navigator.clipboard.writeText(befehl.textContent);
      knopf.textContent = meldung.textContent = "Copied";
    } catch {
      getSelection().selectAllChildren(befehl);
      knopf.textContent = meldung.textContent = "Selected, now press Ctrl+C";
    }
    setTimeout(() => { knopf.textContent = "Copy line"; meldung.textContent = ""; }, 4000);
  });
}
