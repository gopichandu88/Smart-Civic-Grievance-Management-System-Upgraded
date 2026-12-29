/* CivicDesk UI Helpers */
(function () {
  // Mobile sidebar drawer
  const sidebar = document.getElementById("sidebar");
  const backdrop = document.getElementById("sidebar-backdrop");
  const toggle = document.getElementById("menu-toggle");

  function setMenu(open) {
    if (!sidebar || !backdrop) return;
    sidebar.classList.toggle("open", open);
    backdrop.classList.toggle("open", open);
    if (toggle) toggle.setAttribute("aria-expanded", String(open));
  }
  if (toggle) toggle.addEventListener("click", () => setMenu(!sidebar.classList.contains("open")));
  if (backdrop) backdrop.addEventListener("click", () => setMenu(false));

  // Highlight active navigation link
  const path = window.location.pathname;
  document.querySelectorAll(".sidebar .nav-link").forEach((link) => {
    const href = link.getAttribute("href");
    if (href === path || (href !== "/" && path.startsWith(href + "/"))) {
      link.classList.add("active");
    }
  });

  // Image upload previews + drag-and-drop
  document.querySelectorAll("[data-upload-zone]").forEach((zone) => {
    const input = zone.querySelector('input[type="file"]');
    const preview = zone.parentElement.querySelector("[data-upload-preview]");
    if (!input) return;

    const showFile = (file) => {
      if (!preview) return;
      if (!file || !file.type.startsWith("image/")) {
        preview.classList.remove("show");
        return;
      }
      const img = preview.querySelector("img");
      const name = preview.querySelector("[data-file-name]");
      const size = preview.querySelector("[data-file-size]");
      if (img) img.src = URL.createObjectURL(file);
      if (name) name.textContent = file.name;
      if (size) size.textContent = (file.size / 1024).toFixed(0) + " KB";
      preview.classList.add("show");
    };

    input.addEventListener("change", () => showFile(input.files[0]));
    ["dragenter", "dragover"].forEach((ev) =>
      zone.addEventListener(ev, (e) => {
        e.preventDefault();
        zone.classList.add("dragover");
      })
    );
    ["dragleave", "drop"].forEach((ev) =>
      zone.addEventListener(ev, () => zone.classList.remove("dragover"))
    );
  });

  // Lightbox for evidence & complaint photos
  const lightbox = document.getElementById("lightbox");
  const lightboxImg = lightbox ? lightbox.querySelector("img") : null;
  document.addEventListener("click", (e) => {
    const img = e.target.closest("[data-lightbox]");
    if (img && lightbox && lightboxImg) {
      lightboxImg.src = img.src;
      lightboxImg.alt = img.alt || "Preview";
      lightbox.classList.add("open");
    }
  });
  if (lightbox) {
    lightbox.addEventListener("click", () => lightbox.classList.remove("open"));
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") lightbox.classList.remove("open");
    });
  }

  // Copy tracking code buttons
  document.querySelectorAll("[data-copy]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const value = btn.getAttribute("data-copy");
      try {
        await navigator.clipboard.writeText(value);
        const orig = btn.innerHTML;
        btn.textContent = "Copied";
        setTimeout(() => (btn.innerHTML = orig), 1400);
      } catch (_e) {}
    });
  });

  // Animated counters on home/stats pages
  document.querySelectorAll("[data-count]").forEach((el) => {
    const target = Number(el.dataset.count);
    if (!target || Number.isNaN(target)) return;
    let current = 0;
    const step = Math.max(1, Math.ceil(target / 24));
    const timer = setInterval(() => {
      current = Math.min(current + step, target);
      el.textContent = String(current);
      if (current >= target) clearInterval(timer);
    }, 26);
  });

  // Character counter for complaint description
  document.querySelectorAll("textarea[data-counter]").forEach((ta) => {
    const target = document.getElementById(ta.dataset.counter);
    if (!target) return;
    const update = () => {
      target.textContent = `${ta.value.length} / 2000`;
    };
    ta.addEventListener("input", update);
    update();
  });
})();
