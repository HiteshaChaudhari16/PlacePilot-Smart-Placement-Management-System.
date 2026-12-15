"use strict";
const one = (s) => document.querySelector(s);
const all = (s) => Array.from(document.querySelectorAll(s));
// Appearance is local to this browser. No account information is stored here.
const doc = document.documentElement;
const osMotion = matchMedia("(prefers-reduced-motion: reduce)");
function preference(key, value) {
  try {
    if (value === undefined) return localStorage.getItem("pilot-"+key);
    localStorage.setItem("pilot-"+key, value);
  } catch (_) { /* Private browsing can disable storage. */ }
}
function theme(value) {
  doc.dataset.theme = ["cobalt","orchid","lagoon"].includes(value) ? value : "cobalt";
  all(".swatch").forEach(b => b.setAttribute("aria-pressed", String(doc.dataset.theme === b.dataset.palette)));
}
theme(preference("theme"));
let motion = preference("motion");
function shouldStop() {
  return motion === "off" || (motion !== "on" && osMotion.matches);
}
doc.toggleAttribute("data-stop", shouldStop());
doc.toggleAttribute("data-allow", !shouldStop());

document.addEventListener("DOMContentLoaded", startPortal);
function startPortal() {
  theme(doc.dataset.theme);
  one("#reveal")?.addEventListener("click", () => {
    const box = one("#password");
    box.type = box.type === "password" ? "text" : "password";
    one("#reveal").setAttribute("aria-label", box.type === "text" ? "Hide password" : "Show password");
  });
  all('input[name="role"]').forEach(r => r.addEventListener("change", () => {
    one("#forgot").href = "/account/reset/" + r.value;
  }));
  one(".menu")?.addEventListener("click", () => document.body.classList.toggle("open"));
  document.addEventListener("click", e => {
    if (!e.target.closest("aside,.menu")) document.body.classList.remove("open");
  });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape") document.body.classList.remove("open");
  });
  one("#period")?.addEventListener("change", e => {
    all(".trend").forEach((svg, i) => svg.classList.toggle("hidden", i !== e.target.selectedIndex));
  });
  if (one("#records")) {
    const body = one("#records tbody");
    const rows = Array.from(body.rows);
    const query = one("#query");
    const filters = all("[data-filter]");
    const value = (row, key) => row.querySelector('[data-key="' + key + '"]').dataset.value;

    function refresh() {
      const search = query.value.toLowerCase().trim();
      const visible = [];
      for (const row of rows) {
        row.hidden = !Array.from(row.querySelectorAll("[data-key]")).some(
          c => (c.textContent + " " + c.dataset.value).toLowerCase().includes(search)
        ) || filters.some(f => f.value && f.value !== value(row, f.dataset.filter));
        if (!row.hidden) visible.push(row.dataset.id);
      }
      one("#empty").classList.toggle("hidden", visible.length !== 0);
      one("#counter").textContent = visible.length + " of " + rows.length + " records";
      if (one("#export")) {
        one('[name="ids"]').value = visible.join(",");
        one("#export button").disabled = visible.length === 0;
      }
    }
    query.addEventListener("input", refresh);
    filters.forEach(f => f.addEventListener("change", refresh));
    one("#clear").addEventListener("click", () => {
      query.value = "";
      filters.forEach(f => f.selectedIndex = 0);
      refresh();
      query.focus();
    });
    let previous = "";
    let direction = 1;
    all("[data-order]").forEach(btn => btn.addEventListener("click", () => {
      const key = btn.dataset.order;
      direction = previous === key ? -direction : 1;
      previous = key;
      all("[data-order] span").forEach(s => s.textContent = "↕");
      btn.querySelector("span").textContent = direction > 0 ? "↑" : "↓";
      rows.sort((a, b) => {
        const av = value(a, key),
          bv = value(b, key);
        return direction * (["cgpa", "lpa", "grad_year", "backlogs"].includes(key) ?
          Number(av) - Number(bv) : av.localeCompare(bv, undefined, {
            numeric: true,
            sensitivity: "base"
          }));
      });
      body.append(...rows);
      refresh();
    }));
    refresh();
  }
  document.addEventListener("submit", e => {
    if (!e.defaultPrevented && e.target.id !== "export") document.body.classList.add("loading");
  });
  window.addEventListener("pageshow", () => document.body.classList.remove("loading"));

  all(".swatch").forEach(b => b.addEventListener("click", () => {
    theme(b.dataset.palette);
    preference("theme", b.dataset.palette);
  }));
  function syncMotion() {
    const stop = shouldStop();
    doc.toggleAttribute("data-stop",stop);
    doc.toggleAttribute("data-allow",!stop);
    all(".motion").forEach(b => {
      b.title = stop ? "Play animations" : "Pause animations";
      b.setAttribute("aria-label", b.title);
    });
  }
  syncMotion();
  osMotion.addEventListener("change",syncMotion);
  all(".motion").forEach(b => b.addEventListener("click", () => {
    motion = doc.hasAttribute("data-stop") ? "on" : "off";
    preference("motion", motion);
    syncMotion();
    if (motion==="on") countUp();
  }));

  // Keep the database values as accessible labels while counting up.
  let animation = 0;
  function countUp() {
    cancelAnimationFrame(animation);
    const numbers = all("[data-count]");
    if (!numbers.length) return;
    const start = performance.now();
    numbers.forEach(el => el.setAttribute("aria-label", Number(el.dataset.count).toLocaleString("en-IN")));
    function tick(now) {
      let pending = false;
      numbers.forEach((el,i) => {
        const x = doc.hasAttribute("data-stop") ? 1 :
            Math.min(1, Math.max(0, (now-start-62*i)/780));
        const amount = Math.round(Number(el.dataset.count)*(1-(1-x)**3));
        if (!el.hasAttribute("data-inspect")) el.textContent = amount.toLocaleString("en-IN");
        if (x < 1) pending = true;
      });
      if (pending) animation = requestAnimationFrame(tick);
    }
    tick(start);
  }
  countUp();
  const centerNumber=one(".ring b");
  function inspectStatus(link) {
    if (!centerNumber) return;
    centerNumber.toggleAttribute("data-inspect",!!link);
    centerNumber.textContent = Number(link ? link.dataset.value : centerNumber.dataset.count).toLocaleString("en-IN");
    one(".ring small").textContent = link ? link.dataset.status : "Total";
    all(".ring circle:not(.track)").forEach(c => {
      const active=!!link && c.classList.contains(link.dataset.status);
      c.classList.toggle("dimmed",!!link && !active);
      c.classList.toggle("chosen",active);
    });
  }
  all(".status-link").forEach(a => {
    ["mouseenter","focus"].forEach(evt => a.addEventListener(evt,()=>inspectStatus(a)));
    ["mouseleave","blur"].forEach(evt => a.addEventListener(evt,()=>inspectStatus(null)));
  });
  const filterStatus=one('select[data-filter="status"]');
  if (filterStatus) {
    const requested=new URLSearchParams(location.search).get("status");
    if (["Applied","Shortlisted","Selected","Rejected"].includes(requested)) {
      if (!Array.from(filterStatus.options).some(o => o.value === requested)) {
        filterStatus.add(new Option(requested,requested));
      }
      filterStatus.value=requested;
      filterStatus.dispatchEvent(new Event("change"));
    }
  }
  all(".trend circle").forEach(dot => {
    const plot=dot.closest("section");
    const hide=()=>plot.querySelector(".data-tip")?.remove();
    const show=()=>{
      hide();
      const x=dot.getBoundingClientRect(),box=plot.getBoundingClientRect();
      const tip=document.createElement("div");
      tip.className="data-tip";
      tip.textContent=dot.dataset.caption;
      tip.style.top=(x.top-box.top-9)+"px";
      tip.style.left=Math.max(57,Math.min(box.width-57,x.left-box.left+x.width/2))+"px";
      plot.appendChild(tip);
    };
    ["focus","mouseenter"].forEach(event=>dot.addEventListener(event,show));
    ["blur","mouseleave"].forEach(event=>dot.addEventListener(event,hide));
    dot.querySelector("title")?.remove();
  });
  one("#period")?.addEventListener("change",()=>one(".data-tip")?.remove());
}
