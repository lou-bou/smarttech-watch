// Petites améliorations : tout fonctionne aussi sans JavaScript, sauf le mode sombre.
const root = document.documentElement;
const send = (form) => fetch(form.action, {
  method: "POST", body: new FormData(form), headers: { "X-Requested-With": "fetch" },
}).then((r) => { if (!r.ok) throw r; return r.json(); });

document.addEventListener("click", (e) => {
  const button = e.target.closest("[data-do]");
  if (button?.dataset.do === "theme") {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    localStorage.setItem("theme", root.dataset.theme);
  } else if (button?.dataset.do === "menu") {
    button.setAttribute("aria-expanded", document.getElementById("menu").classList.toggle("open"));
  } else if (button?.dataset.do === "close") {
    button.parentElement.remove();
  }

  // Écran large : l'article choisi s'ouvre à droite de la liste, sans recharger la page
  const link = e.target.closest("[data-article]"), detail = document.getElementById("detail");
  if (link && detail?.offsetParent && !(e.ctrlKey || e.metaKey || e.shiftKey)) {
    e.preventDefault();
    detail.classList.add("loading");
    fetch(link.pathname + "?panel=1").then((r) => { if (!r.ok || r.redirected) throw r; return r.text(); }).then((html) => {
      detail.innerHTML = html;
      detail.scrollTop = 0;
      document.querySelector("tr.current")?.classList.remove("current");
      link.closest("tr").classList.add("current");
    }).catch(() => { location = link.href; }).finally(() => detail.classList.remove("loading"));
  }
});

document.addEventListener("submit", (e) => {
  const form = e.target;
  if (form.dataset.confirm && !confirm(form.dataset.confirm)) return e.preventDefault();

  // Résultat de la recherche en direct ajouté à la veille
  if (form.matches("[data-add]")) {
    e.preventDefault();
    const button = form.querySelector("button");
    button.disabled = true;
    send(form).then(({ url, text }) => {
      const link = Object.assign(document.createElement("a"), { href: url, textContent: "Ajouté", className: "status status-validated", title: text });
      form.replaceWith(link);
      link.focus();
      document.getElementById("live-message").textContent = text;
    }).catch(() => {
      button.disabled = false;
      document.getElementById("live-message").textContent = "L'ajout n'a pas abouti. Réessayez.";
    });
    return;
  }
  if (form.matches("[data-wait]")) {
    const button = form.querySelector("button");
    button.disabled = true;
    button.lastChild.textContent = form.dataset.wait;
  }

  // Après une validation, on revient au même endroit, sur l'article suivant
  if (form.querySelector("[name=back]")) {
    sessionStorage.setItem("scroll", scrollY);
    const row = document.querySelector("tr.current"), next = row?.nextElementSibling || row?.previousElementSibling;
    if (form.closest("#detail") && next) {
      const url = new URL(location);
      url.searchParams.set("sel", next.querySelector("[data-article]").dataset.article);
      form.back.value = url.pathname + url.search;
    }
  }
});

addEventListener("pageshow", () => document.querySelectorAll("[data-wait] button").forEach((b) => { b.disabled = false; }));
if (sessionStorage.getItem("scroll")) {
  scrollTo(0, sessionStorage.getItem("scroll"));
  sessionStorage.removeItem("scroll");
}
