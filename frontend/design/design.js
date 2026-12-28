// The clickable design. The answers in answers.js are real, but nothing is checked here.
const $ = (selector, from = document) => from.querySelector(selector);
const all = (selector, from = document) => [...from.querySelectorAll(selector)];
const wait = (ms) => new Promise((done) => setTimeout(done, ms));
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const WORDS = { ai: "AI-generated", real: "Real photo", not_sure: "Not sure" };
const SAMPLES = [["rickshaw", "Street"], ["temple", "Temple"], ["boats", "River"]];
const SHEET = ["rickshaw", "temple", "boats", "desk", "shore", "homework.pdf", "road", "evening", "night", "carving"];
let run = 0; // goes up when a new check starts or the user leaves, so that old steps stop
let shown = null;
let fromSheet = false;

/* ---------- the pencil ---------- */
const ROUND = [[30, 3], [62, -4, 98, 2, 99, 38], [101, 78, 84, 100, 48, 99], [14, 99, -2, 82, 1, 46], [4, 14, 26, 0, 74, 7]];
const SQUARE = [[40, 1], [70, -2, 100, -3, 101, 22], [103, 60, 103, 98, 80, 101], [50, 103, 10, 103, -1, 94], [-4, 60, -4, 10, 8, 2], [30, -3, 60, -2, 80, 6]];
const SIGNS = {
  real: "M3 18 C6 21 9 25 12 29 C16 19 22 9 30 3",
  ai: "M2 28 L10 4 L18 28 M5 19 L15 19 M27 4 L27 28",
  not_sure: "M8 10 C8 1 25 0 24 10 C23 17 15 15 16 22 M16 29 L16 29.5",
};

function draw(svg, d, colour, width, time) {
  for (const [shift, thick, faint] of [[0, width, 1], [width * 0.45, width * 0.5, 0.55]]) {
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("d", d);
    path.setAttribute("pathLength", 1);
    path.setAttribute("transform", `translate(${shift} ${-shift * 0.6})`);
    path.style.cssText = `stroke:${colour};stroke-width:${thick};stroke-dasharray:1 1`;
    svg.append(path);
    if (calm.matches) { path.style.opacity = faint; continue; }
    path.animate({ strokeDashoffset: [1, 0], opacity: [faint, faint] }, { duration: time, easing: "cubic-bezier(.5,.1,.2,1)", fill: "both" });
  }
}

function circle(host, colour, { room = 14, width = 7, time = 750, shape = ROUND } = {}) {
  const w = host.offsetWidth + room * 2, h = host.offsetHeight + room * 2;
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("class", "pencil");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  svg.style.cssText = `left:${-room}px;top:${-room}px;width:${w}px;height:${h}px`;
  const place = (points) => points.map((n, i) => (n / 100 * (i % 2 ? h : w)).toFixed(1)).join(" ");
  draw(svg, `M${place(shape[0])}` + shape.slice(1).map((part) => `C${place(part)}`).join(""), colour, width, time);
  host.append(svg);
}

function stamp(answer) {
  const disc = document.createElement("span");
  disc.className = `stamp t-${answer}`;
  disc.innerHTML = '<svg viewBox="0 0 32 32" class="pencil" aria-hidden="true"></svg>';
  draw(disc.firstChild, SIGNS[answer], "currentColor", 4, 420);
  return disc;
}

/* ---------- going from screen to screen ---------- */
function go(name, change = () => {}, moving = null) {
  const swap = () => {
    if (moving) moving.style.viewTransitionName = "";
    for (const screen of all(".screen")) screen.hidden = screen.id !== name;
    document.body.dataset.screen = name;
    change();
    scrollTo({ top: 0, behavior: "instant" });
    $("h1", $("#" + name)).focus({ preventScroll: true });
  };
  if (!document.startViewTransition || calm.matches || document.hidden) return swap();
  if (moving) { $("#photo").style.viewTransitionName = "none"; moving.style.viewTransitionName = "photo"; }
  const transition = document.startViewTransition(() => { $("#photo").style.viewTransitionName = ""; swap(); });
  transition.ready.catch(() => {}); // for example when the window changes its size
  return transition.finished.catch(() => {});
}

let toastTime;
function say(text) {
  clearTimeout(toastTime);
  $("#toast").textContent = text;
  $("#toast").hidden = false;
  toastTime = setTimeout(() => { $("#toast").hidden = true; }, 3200);
}

/* ---------- welcome ---------- */
const started = performance.now();
for (const print of all("[data-face]")) print.addEventListener("click", () => {
  if ($(".pair").classList.contains("done")) return;
  $(".pair").classList.add("done");
  const right = print.dataset.face === "face-real";
  const seconds = Math.max(1, Math.round((performance.now() - started) / 1000));
  const speed = seconds < 60 ? ` in ${seconds} ${seconds === 1 ? "second" : "seconds"}` : "";
  $("#ask").textContent = right
    ? `Right${speed}. Both our models agree with you. Now try a photo of your own.`
    : "That one was made by AI. Both our models saw it. Now try a photo of your own.";
  circle($('[data-face="face-real"]'), "#08774a", { room: 13, width: 9, shape: SQUARE });
  for (const other of all("[data-face]")) {
    const photo = PHOTOS[other.dataset.face];
    $(".under", other).textContent = WORDS[photo.answer];
    $(".under", other).classList.add(`t-${photo.answer}`);
  }
});

$("#hundred").innerHTML = Array.from({ length: 100 }, (_, i) => `<i class="cell ${i < 64 ? "right" : i < 90 ? "unsure" : "wrong"}" style="--i:${i}"></i>`).join("");
new IntersectionObserver((seen, watcher) => {
  if (!seen[0].isIntersecting) return;
  seen[0].target.classList.add("seen");
  watcher.disconnect();
}, { threshold: 0.4 }).observe($("#hundred"));

for (const box of all(".samples")) for (const [name, title] of SAMPLES) {
  const print = document.createElement("button");
  print.className = "print";
  print.innerHTML = `<img src="pictures/${name}.webp" alt="" loading="lazy"><span class="under">${title}</span>`;
  print.addEventListener("click", () => open(name, { moving: print }));
  box.append(print);
}

/* ---------- one photo ---------- */
const towardsAi = (model) => (model.answer === "ai" ? model.sure : 100 - model.sure);

function placeMarks(photo, slide) {
  all(".mark").forEach((mark, i) => {
    const to = towardsAi(photo.models[i]);
    const now = getComputedStyle(mark).transform;
    mark.style.setProperty("--p", to);
    mark.style.transform = `translateX(${to}%)`;
    $("span", mark).textContent = `${photo.models[i].sure}%`;
    if (slide && !calm.matches) mark.animate({ transform: [now, `translateX(${to}%)`] }, { duration: 900 + i * 160, easing: "cubic-bezier(.3,1.35,.45,1)" });
  });
  $(".scale").setAttribute("aria-label", photo.models.map((m, i) => `Model ${i + 1}: ${WORDS[m.answer]}, ${m.sure}% sure`).join(". "));
}

function showParts(which) {
  const photo = PHOTOS[shown], plain = which === "off";
  for (const button of all("[data-part]")) button.setAttribute("aria-pressed", button.dataset.part === which);
  $(".view").classList.toggle("plain", plain);
  if (plain) { $("#part-text").textContent = "Choose a model to see which parts mattered most for its answer."; return; }
  const model = photo.models[which], size = model.grid.length;
  const small = new OffscreenCanvas(size, size), pixels = new ImageData(size, size);
  model.grid.flat().forEach((value, i) => pixels.data.set([214, 36, 110, value * 185], i * 4));
  small.getContext("2d").putImageData(pixels, 0, 0);
  const canvas = $("canvas"), pen = canvas.getContext("2d");
  pen.clearRect(0, 0, 320, 320);
  pen.imageSmoothingQuality = "high";
  pen.drawImage(small, 0, 0, 320, 320);
  const [left, top, wide, high] = photo.seen.map((share) => `${share * 100}%`);
  Object.assign(canvas.style, { left, top, width: wide, height: high });
  const name = `Model ${Number(which) + 1}`;
  $("#part-text").textContent = !model.clear ? `No single part decided the answer of ${name}. It looked at the whole photo.`
    : model.covered < 50 ? `If the strongest part is covered, ${name} changes its answer.`
    : `If the strongest part is covered, ${name} is ${model.covered}% sure, not ${model.sure}%.`;
  slideTo(100);
  if (!calm.matches) sweep();
}

function slideTo(value) {
  const [left, , wide] = PHOTOS[shown].seen;
  $(".view input").value = value;
  $(".handle").style.left = `${value}%`;
  $("canvas").style.clipPath = `inset(0 ${100 - Math.min(100, Math.max(0, (value / 100 - left) / wide * 100))}% 0 0)`;
}

// The handle moves once by itself, to show that it can be dragged
async function sweep() {
  const mine = (sweep.now = Symbol());
  const start = performance.now();
  while (sweep.now === mine) {
    const part = Math.min(1, (performance.now() - start) / 900);
    slideTo((1 - (1 - part) ** 3) * 62);
    if (part === 1) return;
    await new Promise(requestAnimationFrame);
  }
}
$(".view input").addEventListener("input", (event) => { sweep.now = null; slideTo(event.target.value); });
for (const button of all("[data-part]")) button.addEventListener("click", () => showParts(button.dataset.part));

$("#zoom").addEventListener("click", () => {
  const box = $(".zoom"), isIn = box.classList.toggle("in"), photo = PHOTOS[shown];
  const pressed = $('[data-part][aria-pressed="true"]').dataset.part;
  const grid = photo.models[pressed === "off" ? 0 : pressed].grid, flat = grid.flat(), best = flat.indexOf(Math.max(...flat));
  const [left, top, wide, high] = photo.seen, size = grid.length;
  box.style.transformOrigin = `${(left + (best % size + 0.5) / size * wide) * 100}% ${(top + (Math.floor(best / size) + 0.5) / size * high) * 100}%`;
  box.style.transform = isIn ? "scale(2.4)" : "";
  $("#zoom").textContent = isIn ? "Zoom out" : "Zoom in";
});

async function open(name, { moving = null, ready = false } = {}) {
  const mine = ++run, photo = PHOTOS[name], page = $("#result");
  shown = name;
  fromSheet = ready;
  const image = $("#photo img");
  image.src = `pictures/${name}.webp`;
  image.width = photo.w; image.height = photo.h;
  const file = SAMPLES.find(([sample]) => sample === name)?.[1] ?? name;
  await image.decode().catch(() => {});
  if (mine !== run) return;
  const moved = go("result", () => {
    page.classList.toggle("busy", !ready);
    page.classList.remove("half");
    $("#back").hidden = !ready;
    $("#photo .under").textContent = file[0].toUpperCase() + file.slice(1);
    $(".zoom").classList.remove("in"); $(".zoom").style.transform = ""; $("#zoom").textContent = "Zoom in";
    showParts("off");
    for (const mark of all(".mark span")) mark.textContent = "";
    for (const mark of all(".mark")) mark.style.setProperty("--p", 50);
    $("#verdict").textContent = "Checking";
    $("#verdict").style.color = "";
    $("#reason").textContent = "Sending your photo…";
    if (ready) finish(name, false);
  }, moving);
  if (ready) return;
  await moved;
  await wait(500);
  if (mine !== run) return;
  page.classList.add("half");
  $("#reason").textContent = "Two models are looking at it.";
  await wait(1300);
  if (mine === run) finish(name, true);
}

function finish(name, slide) {
  const photo = PHOTOS[name], verdict = $("#verdict");
  placeMarks(photo, slide);
  $("#result").classList.remove("busy", "half");
  verdict.textContent = WORDS[photo.answer];
  verdict.style.color = `var(--${photo.answer})`;
  $("#reason").textContent = photo.answer === "not_sure" ? `${photo.reason} If you have it, try the original photo.` : photo.reason;
  $("#models").innerHTML = photo.models.map((model, i) => `<li><span><strong>Model ${i + 1}</strong> ${i ? "" : "<em>best in our tests</em>"}</span><span>${WORDS[model.answer]}, <strong>${model.sure}% sure</strong></span></li>`).join("");
  setTimeout(() => { if (shown === name && !$("#result").hidden && !$(".pencil", verdict)) circle(verdict, `var(--${photo.answer})`, { room: 17, width: 6, time: 800 }); }, slide ? 520 : 120);
}

/* ---------- several photos ---------- */
async function checkMany() {
  const mine = ++run, names = SHEET;
  go("many", () => {
    $("#many-title").textContent = `Checking ${names.length} files`;
    $("#many-text").textContent = "You can open a photo as soon as it is ready.";
    $(".bar i").style.transform = "";
    $("#sheet").innerHTML = names.map((name) => `<li><button class="print wait" disabled>${name.includes(".") ? '<span class="none">Waiting</span>' : `<img src="pictures/${name}.webp" alt="">`}<span class="under t-none">Waiting</span></button></li>`).join("");
  });
  const total = { ai: 0, real: 0, not_sure: 0 };
  await wait(700);
  for (const [i, name] of names.entries()) {
    if (mine !== run) return;
    const print = all("#sheet .print")[i], label = $(".under", print);
    label.textContent = "Checking…";
    await wait(430);
    if (mine !== run) return;
    print.classList.remove("wait");
    const answer = PHOTOS[name]?.answer;
    label.className = `under t-${answer ?? "none"}`;
    label.textContent = answer ? WORDS[answer] : "Not checked";
    if (answer) {
      total[answer] += 1;
      print.disabled = false;
      print.append(stamp(answer));
      print.addEventListener("click", () => open(name, { moving: print, ready: true }));
    } else $(".none", print).textContent = "This is not a photo. Choose a JPG, PNG, WebP or HEIC file.";
    $(".bar i").style.transform = `scaleX(${(i + 1) / names.length})`;
  }
  $("#many-title").textContent = "All done";
  $("#many-text").textContent = `${total.real} real, ${total.ai} AI-generated, ${total.not_sure} not sure, 1 not checked`;
}
$("#back").addEventListener("click", () => { run += 1; go("many", () => {}, null); });
$("#choose").addEventListener("click", checkMany);
$("#ten").addEventListener("click", checkMany);

const drop = $("#drop");
for (const kind of ["dragenter", "dragover"]) drop.addEventListener(kind, (event) => { event.preventDefault(); drop.classList.add("over"); });
drop.addEventListener("dragleave", (event) => { if (!drop.contains(event.relatedTarget)) drop.classList.remove("over"); });
drop.addEventListener("drop", (event) => { event.preventDefault(); drop.classList.remove("over"); checkMany(); });

/* ---------- buttons, name and colours ---------- */
document.addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (!button) return;
  if (button.dataset.go) { run += 1; go(button.dataset.go); }
  if (button.dataset.open) open(button.dataset.open);
  if (button.dataset.later) say(button.dataset.later);
});
function setName(name) {
  for (const place of all("[data-name]")) place.textContent = name;
  $("#names").value = name;
  localStorage.setItem("design-name", name);
}
$("#names").addEventListener("change", (event) => setName(event.target.value));
const savedName = localStorage.getItem("design-name");
setName(all("#names option").some((option) => option.value === savedName) ? savedName : "Real or AI");
function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  $("#theme").textContent = theme === "dark" ? "Light" : "Dark";
  localStorage.setItem("theme", theme);
}
$("#theme").addEventListener("click", () => setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark"));
setTheme(localStorage.getItem("theme") ?? "light");
document.body.dataset.screen = "welcome";
