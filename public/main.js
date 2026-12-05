// Reconnect Studio — site interactions. No dependencies.
(() => {
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- Nav: compact on scroll + mobile menu ---------- */
  const nav = document.querySelector("[data-nav]");
  const toggle = document.querySelector("[data-nav-toggle]");
  const menu = document.querySelector("[data-nav-menu]");

  const onScroll = () => nav.classList.toggle("is-compact", window.scrollY > 40);
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  const setMenu = (open) => {
    toggle.setAttribute("aria-expanded", String(open));
    toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    menu.hidden = !open;
  };
  toggle.addEventListener("click", () => setMenu(menu.hidden));
  menu.addEventListener("click", (e) => { if (e.target.closest("a")) setMenu(false); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !menu.hidden) { setMenu(false); toggle.focus(); } });
  window.matchMedia("(min-width: 900px)").addEventListener("change", (e) => { if (e.matches) setMenu(false); });

  /* ---------- Marquees: duplicate content so the loop is seamless ---------- */
  if (!reduceMotion) {
    document.querySelectorAll("[data-marquee]").forEach((track) => {
      [...track.children].forEach((el) => {
        const clone = el.cloneNode(true);
        clone.setAttribute("aria-hidden", "true");
        track.appendChild(clone);
      });
    });
  }

  /* ---------- Statement: words light up as you scroll ---------- */
  const statement = document.querySelector("[data-reveal-words]");
  if (statement) {
    const words = statement.textContent.trim().split(/\s+/);
    statement.setAttribute("aria-label", statement.textContent.trim());
    statement.innerHTML = words.map((w) => `<span class="w" aria-hidden="true">${w}</span>`).join(" ");
    const spans = [...statement.querySelectorAll(".w")];

    if (reduceMotion) {
      spans.forEach((s) => s.classList.add("is-on"));
    } else {
      let ticking = false;
      const update = () => {
        const r = statement.getBoundingClientRect();
        const vh = window.innerHeight;
        // 0 when the text enters the lower part of the screen, 1 when it reaches the upper third
        const progress = Math.min(1, Math.max(0, (vh * 0.85 - r.top) / (r.height + vh * 0.45)));
        const lit = Math.round(progress * spans.length);
        spans.forEach((s, i) => s.classList.toggle("is-on", i < lit));
        ticking = false;
      };
      update();
      window.addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(update); } }, { passive: true });
      window.addEventListener("resize", update);
    }
  }

  /* ---------- Stats: count up once when visible ---------- */
  const counters = document.querySelectorAll("[data-count]");
  if (counters.length && !reduceMotion && "IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        const el = entry.target;
        io.unobserve(el);
        const target = Number(el.dataset.count);
        const suffix = el.dataset.suffix || "";
        const start = performance.now();
        const dur = 1400;
        const step = (now) => {
          const t = Math.min(1, (now - start) / dur);
          const eased = 1 - Math.pow(1 - t, 3);
          el.textContent = Math.round(target * eased) + suffix;
          if (t < 1) requestAnimationFrame(step);
        };
        el.textContent = "0" + suffix;
        requestAnimationFrame(step);
      });
    }, { threshold: 0.6 });
    counters.forEach((c) => io.observe(c));
  }

  /* ---------- Services tabs (keyboard accessible) ---------- */
  const tabs = [...document.querySelectorAll('[role="tab"]')];
  const activate = (tab, focus = false) => {
    tabs.forEach((t) => {
      const on = t === tab;
      t.classList.toggle("is-active", on);
      t.setAttribute("aria-selected", String(on));
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute("aria-controls")).hidden = !on;
    });
    if (focus) tab.focus();
    tab.scrollIntoView({ block: "nearest", inline: "nearest", behavior: reduceMotion ? "auto" : "smooth" });
  };
  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => activate(tab));
    tab.addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight") activate(tabs[(i + 1) % tabs.length], true);
      if (e.key === "ArrowLeft") activate(tabs[(i - 1 + tabs.length) % tabs.length], true);
    });
  });

  /* ---------- Footer rotating word ---------- */
  const rotator = document.querySelector("[data-rotator]");
  if (rotator) {
    const items = [...rotator.children];
    let i = 0;
    items[0].classList.add("is-on");
    if (!reduceMotion) {
      setInterval(() => {
        const cur = items[i];
        i = (i + 1) % items.length;
        const next = items[i];
        cur.classList.remove("is-on");
        cur.classList.add("is-out");
        next.classList.remove("is-out");
        next.classList.add("is-on");
        setTimeout(() => cur.classList.remove("is-out"), 650);
      }, 2200);
    }
  }

  /* ---------- Contact form ----------
     Sends through FormSubmit (formsubmit.co) to the studio inbox.
     The first ever submission triggers a one-time activation email to that inbox. */
  const form = document.querySelector("[data-contact-form]");
  if (form) {
    const status = form.querySelector(".form__status");
    const button = form.querySelector('button[type="submit"]');
    const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

    const setStatus = (msg, type = "") => { status.textContent = msg; status.className = "form__status" + (type ? " is-" + type : ""); };

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const data = Object.fromEntries(new FormData(form));
      form.querySelectorAll(".field").forEach((f) => f.classList.remove("has-error"));

      const errors = [];
      const flag = (name, msg) => { form.elements[name].closest(".field").classList.add("has-error"); errors.push(msg); };
      if (!data.name.trim()) flag("name", "Please add your name.");
      if (!EMAIL.test(data.email)) flag("email", "Please use a valid email address.");
      if (!data.service) flag("service", "Please choose a service.");
      if (!data.budget) flag("budget", "Please choose a budget.");
      if (data.message.trim().length < 10) flag("message", "Tell us a little about the project.");
      if (errors.length) { setStatus(errors[0], "error"); form.querySelector(".has-error input, .has-error select, .has-error textarea").focus(); return; }
      if (data._honey) return; // spam bot

      button.disabled = true;
      button.textContent = "Sending…";
      setStatus("");
      try {
        const res = await fetch("https://formsubmit.co/ajax/studiosreconnect@gmail.com", {
          method: "POST",
          headers: { "Content-Type": "application/json", Accept: "application/json" },
          body: JSON.stringify({ ...data, _subject: `New enquiry from ${data.name} — ${data.service}`, _template: "table", _captcha: "false" }),
        });
        if (!res.ok) throw new Error(String(res.status));
        form.reset();
        setStatus("Thanks — your message is in. We'll reply within one working day.", "ok");
      } catch (err) {
        setStatus("Something went wrong. Please email studiosreconnect@gmail.com directly.", "error");
      } finally {
        button.disabled = false;
        button.textContent = "Submit";
      }
    });
  }
})();

/* ---------- Case study pages: copy link + active section in the contents list ---------- */
(() => {
  const copyBtn = document.querySelector("[data-copy-link]");
  if (copyBtn) {
    copyBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(window.location.href.split("#")[0]);
        copyBtn.textContent = "Link copied";
      } catch {
        copyBtn.textContent = "Copy failed";
      }
      setTimeout(() => (copyBtn.textContent = "Copy link"), 1800);
    });
  }

  const tocLinks = [...document.querySelectorAll(".case-toc a")];
  if (tocLinks.length && "IntersectionObserver" in window) {
    const byId = new Map(tocLinks.map((a) => [a.getAttribute("href").slice(1), a]));
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (!e.isIntersecting) return;
        tocLinks.forEach((a) => a.classList.remove("is-active"));
        byId.get(e.target.id)?.classList.add("is-active");
      });
    }, { rootMargin: "-30% 0px -60% 0px" });
    byId.forEach((_, id) => { const el = document.getElementById(id); if (el) io.observe(el); });
  }
})();

/* ---------- Works page filters ---------- */
(() => {
  const grid = document.querySelector("[data-work-grid]");
  if (!grid) return;
  const buttons = [...document.querySelectorAll("[data-filter]")];
  const items = [...grid.children];
  const apply = (filter) => {
    buttons.forEach((b) => {
      const on = b.dataset.filter === filter;
      b.classList.toggle("is-active", on);
      b.setAttribute("aria-pressed", String(on));
    });
    items.forEach((li) => { li.hidden = filter !== "all" && li.dataset.group !== filter; });
  };
  buttons.forEach((b) => b.addEventListener("click", () => {
    apply(b.dataset.filter);
    history.replaceState(null, "", b.dataset.filter === "all" ? location.pathname : `#${b.dataset.filter}`);
  }));
  const fromHash = location.hash.slice(1);
  if (fromHash && buttons.some((b) => b.dataset.filter === fromHash)) apply(fromHash);
})();
