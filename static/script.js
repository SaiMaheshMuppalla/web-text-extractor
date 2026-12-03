const $ = (id) => document.getElementById(id);

const urlInput = $("url-input");
const goBtn = $("go-btn");
const errorEl = $("error");
const loader = $("loader");
const results = $("results");

goBtn.addEventListener("click", analyze);
urlInput.addEventListener("keydown", (e) => { if (e.key === "Enter") analyze(); });

document.querySelectorAll(".example").forEach((a) =>
  a.addEventListener("click", (e) => {
    e.preventDefault();
    urlInput.value = a.textContent;
    analyze();
  })
);

async function analyze() {
  errorEl.textContent = "";
  results.classList.add("hidden");
  loader.classList.remove("hidden");
  goBtn.disabled = true;

  try {
    const res = await fetch("/api/extract", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: urlInput.value }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Something went wrong.");
    render(data);
  } catch (err) {
    errorEl.textContent = err.message;
  } finally {
    loader.classList.add("hidden");
    goBtn.disabled = false;
  }
}

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function chip(text, count) {
  const c = el("span", "chip", text);
  c.append(el("small", "", `×${count}`));
  return c;
}

function render(d) {
  const { page, stats, summary, keywords, entities } = d;

  $("page-title").textContent = page.title;
  const link = $("page-url");
  link.textContent = page.url;
  link.href = page.url;
  $("page-desc").textContent = page.description;

  // Stats
  const statsEl = $("stats");
  statsEl.replaceChildren();
  [
    [stats.words.toLocaleString(), "Words"],
    [stats.sentences, "Sentences"],
    [`${stats.reading_time_min} min`, "Reading time"],
    [stats.unique_entities, "Unique entities"],
    [page.links, "Links"],
    [page.images, "Images"],
  ].forEach(([value, label]) => {
    const box = el("div", "stat");
    box.append(el("b", "", String(value)), el("span", "", label));
    statsEl.append(box);
  });

  // Summary
  const sumEl = $("summary");
  sumEl.replaceChildren();
  if (summary.length === 0) sumEl.append(el("li", "", "Not enough text to summarize."));
  summary.forEach((s) => sumEl.append(el("li", "", s)));

  // Keywords
  const kwEl = $("keywords");
  kwEl.replaceChildren();
  keywords.forEach((k) => kwEl.append(chip(k.text, k.count)));

  // Entities
  const entEl = $("entities");
  entEl.replaceChildren();
  if (entities.length === 0) entEl.append(el("p", "muted", "No entities found."));
  entities.forEach((group) => {
    const box = el("div", "entity-box");
    const h = el("h3", "", group.description);
    h.append(el("span", "", String(group.total)));
    const chips = el("div", "chips");
    group.items.forEach((i) => chips.append(chip(i.text, i.count)));
    box.append(h, chips);
    entEl.append(box);
  });

  $("preview").textContent = page.preview + (page.preview.length >= 1500 ? "…" : "");
  results.classList.remove("hidden");
}