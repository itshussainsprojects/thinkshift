// Curated fields from examples/native-review/record.json. These are recorded requests.
const $ = id => document.getElementById(id);
const record = {
  a: "Find your notes faster with improved search",
  b: "Everyone gets offline access.",
  c: "To export your notes, select File, then Export CSV.",
  fixed: "Only Pro users get offline access."
};
const waves = [
  {name:["Draft","起草"], effort:"low + medium", result:["Two writers","两位起草者"],
    note:["Two workers write A and C independently. B comes from the original draft.","两位子代理分别起草 A 和 C，B 来自原稿。"]},
  {name:["Review","审查"], effort:"high", result:["B rejected","B 未通过"],
    note:["“Everyone” contradicts the brief. Only Pro users get offline access.","“所有人”与规则冲突。只有 Pro 用户能离线使用。"]},
  {name:["Repair","修订"], effort:"high", result:["B corrected","已修正 B"],
    note:["The repair agent changes B alone. A and C stay exactly as written.","修订代理只改 B，A 和 C 逐字保留。"]},
  {name:["Verify","复核"], effort:"high", result:["Approved","复核通过"],
    note:["A fresh reviewer checks all three lines against the original rules and approves.","新复核代理对照原始规则检查三行内容，全部通过。"]}
];
let zh = new URLSearchParams(location.search).get("lang") === "zh";
const t = (en,cn) => zh ? cn : en;
let current = 2;
let timer;
let preview = true;
const stepButtons = waves.map((wave,index) => {
  const btn = document.createElement("button");
  btn.className = "step";
  btn.addEventListener("click", () => jump(index));
  $("steps").append(btn);
  return btn;
});
function showWave(animate = true) {
  const wave = waves[current];
  $("wave").textContent = t("Wave ","第 ") + (current+1) + t(" / 4"," 轮 / 共 4 轮");
  stepButtons.forEach((button,i) => {
    button.setAttribute("aria-pressed", i === current);
    button.innerHTML = `<span class="num">0${i+1}</span><span><b>${t(...waves[i].name)}</b><small>${waves[i].effort}</small></span>`;
  });
  $("resultHead").innerHTML = `<span>${t("Effort","请求档位")} · ${wave.effort}</span><strong>${t(...wave.result)}</strong>`;
  let middle = record.b;
  if (current === 1) middle = `<del>${record.b}</del>`;
  if (current === 2) middle = `<del>${record.b}</del><ins>${record.fixed}</ins>`;
  if (current === 3) middle = `<ins>${record.fixed}</ins>`;
  $("lines").innerHTML = [record.a,middle,record.c].map((line,i) =>
    `<div class="line"><b>${"ABC"[i]}</b><div>${line}</div></div>`).join("");
  $("annotation").textContent = t(...wave.note);
  const output = document.querySelector(".output");
  output.classList.remove("changed");
  if (animate) {
    void output.offsetHeight;
    output.classList.add("changed");
  }
  updateControls();
}
function updateControls() {
  $("playback").innerHTML = timer ? t("Ⅱ Pause","Ⅱ 暂停") :
    '<svg class="mini"><use href="#play"/></svg> ' + (current === 3 ? t("Replay","重播") : t("Play","播放"));
}
function pause(){
  clearInterval(timer);
  timer = undefined;
  updateControls();
}
function jump(index){
  preview = false;
  pause();
  current = (index + waves.length) % waves.length;
  showWave();
}
function playFrom(index) {
  jump(index);
  timer = setInterval(() => {
    current++;
    if (current === waves.length - 1) pause();
    showWave();
  }, 3400);
  updateControls();
}
$("watch").onclick = () => playFrom(0);
$("playback").onclick = () => timer ? pause() : playFrom(preview || current === 3 ? 0 : current);
$("prev").onclick = () => jump(current - 1);
$("next").onclick = () => jump(current + 1);
document.addEventListener("visibilitychange", () => { if (document.hidden) pause(); });

function setLanguage(){
  document.documentElement.lang = zh ? "zh-CN" : "en";
  document.querySelectorAll("[data-zh]").forEach(el => {
    el.dataset.en ??= el.textContent;
    el.textContent = zh ? el.dataset.zh : el.dataset.en;
  });
  $("lang").textContent = t("中文","EN");
  $("lang").lang = t("zh-CN","en");
  $("themeBtn").ariaLabel = t("Switch color theme","切换明暗主题");
  $("prev").ariaLabel = t("Previous wave","上一轮");
  $("next").ariaLabel = t("Next wave","下一轮");
  $("host").ariaLabel = t("Host agent","宿主");
  $("steps").ariaLabel = t("Waves","协同轮次");
  showWave(false);
}
$("lang").onclick = () => {
  zh = !zh;
  setLanguage();
  render();
  updateCommand();
  const url = new URL(location.href);
  if(zh) url.searchParams.set("lang","zh");
  else url.searchParams.delete("lang");
  if (location.protocol !== "file:") history.replaceState(null,"",url);
};
$("themeBtn").onclick = () => {
  const root = document.documentElement;
  root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
  $("themeBtn").querySelector("use").setAttribute("href", root.dataset.theme === "dark" ? "#sun" : "#moon");
};
setLanguage();
