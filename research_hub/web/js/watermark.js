/* HELPHD — faint "Ayla1230" / "8964" watermark over every page, and the three pranks that stand between anyone
   and switching it off (Settings → Watermark). The pranks are a joke, not protection: they only slow people down. */
(function () {
  const H = window.H;
  const { el } = H;
  const L = (zh, en) => (H.lang === "en" ? en : zh);

  /* ---------- watermark ---------- */
  const tile = (() => {
    const text = (x, y, s) => `<text x="${x}" y="${y}" transform="rotate(-24 ${x} ${y})">${s}</text>`;
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="420" height="260" viewBox="0 0 420 260">
<g font-family="IBM Plex Sans, Noto Sans TC, Arial, sans-serif" font-size="22" font-weight="600" fill="#1c2233" fill-opacity="0.055" text-anchor="middle">
${text(105, 80, "Ayla1230")}${text(315, 80, "8964")}${text(105, 210, "8964")}${text(315, 210, "Ayla1230")}</g></svg>`;
    return `url("data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}")`;
  })();
  H.applyWatermark = function () {
    const on = !H.state || !H.state.settings || H.state.settings.watermark !== false;
    let node = document.getElementById("wm");
    if (!on) { if (node) node.remove(); return; }
    if (!node) {
      node = el("div#wm.wm", { "aria-hidden": "true" });
      node.style.backgroundImage = tile;
      document.body.append(node);
    }
  };
  H.applyWatermark();

  /* ---------- three pranks ---------- */
  H.prankGate = function () {
    return new Promise((resolve) => {
      let step = 0, finished = false;
      const stage = el("div.pk-stage");
      const dots = el("div.pk-dots", { "aria-hidden": "true" });
      const status = el("p.pk-status", { role: "status" });
      const gone = () => finished || !document.body.contains(stage);  // closed with Esc or the close button
      const end = (ok) => { if (finished) return; finished = true; H.closeLayer(); resolve(ok); };
      const next = () => { step += 1; if (step > 3) { status.textContent = L("三關都過了。浮水印關掉了……這次。", "All three passed. The watermark is off… this time."); setTimeout(() => end(true), 900); return; } draw(); };
      const heading = (n, zh, en) => el("h3.pk-title", null, el("span.mono", null, `${n} / 3`), L(zh, en));

      // 1. the button that runs away
      const runaway = () => {
        let dodges = 0;
        const arena = el("div.pk-arena");
        const btn = el("button.btn.primary.pk-run", { type: "button" }, L("我要關掉浮水印", "Turn the watermark off"));
        const dodge = () => {
          if (dodges >= 6) return false;
          dodges += 1;
          const w = arena.clientWidth - btn.offsetWidth, h = arena.clientHeight - btn.offsetHeight;
          btn.style.left = Math.max(0, Math.random() * w) + "px";
          btn.style.top = Math.max(0, Math.random() * h) + "px";
          status.textContent = [L("差一點。", "Close."), L("太慢了。", "Too slow."), L("它怕你。", "It's scared of you."), L("再試試。", "Try again."), L("快了快了。", "Almost."), L("好啦，給你按。", "Fine, go ahead.")][dodges - 1];
          if (dodges >= 6) btn.classList.add("tired");
          return true;
        };
        btn.addEventListener("pointerenter", dodge);
        btn.addEventListener("click", () => { if (!dodge()) next(); });
        H.put(stage, heading(1, "抓住按鈕", "Catch the button"), el("p.hint", null, L("按下去就能進下一關。", "Press it to go on.")), arena);
        arena.append(btn);
      };

      // 2. type a promise backwards
      const backwards = () => {
        const promise = L("我保證不會說這是我做的", "I promise not to say I made this");
        const want = [...promise].reverse().join("");
        const box = H.input("", { placeholder: L("倒著打在這裡", "Type it backwards here"), autocomplete: "off", spellcheck: "false" });
        box.addEventListener("paste", (e) => { e.preventDefault(); status.textContent = L("不能貼上，要自己打。", "No pasting. Type it."); });
        const check = () => {
          if (box.value.trim().replace(/\s+/g, " ").toLowerCase() === want.toLowerCase()) next();
          else status.textContent = L("不對喔，從最後一個字開始打。", "Not quite. Start from the last letter.");
        };
        box.addEventListener("keydown", (e) => { if (e.key === "Enter") check(); });
        H.put(stage, heading(2, "倒著打一句保證", "Type a promise backwards"),
          el("p.pk-quote", null, "「" + promise + "」"), box, el("div.pk-row", null, H.btn(L("送出", "Submit"), { variant: "primary", onclick: check })));
        requestAnimationFrame(() => box.focus());
      };

      // 3. a progress bar that changes its mind, then one question
      const loading = () => {
        const bar = el("i");
        const label = el("span.mono", null, "0%");
        const ask = el("div.pk-ask");
        H.put(stage, heading(3, "正在移除浮水印", "Removing the watermark"), el("div.pk-bar", null, bar), label, ask);
        let pct = 0, round = 0;
        const tick = setInterval(() => {
          if (gone()) return clearInterval(tick);
          pct += round === 0 ? 3 : 7;
          if (round === 0 && pct >= 99) {
            pct = 99; bar.style.width = "99%"; label.textContent = "99%";
            clearInterval(tick);
            status.textContent = L("浮水印不想走……重來一次。", "The watermark doesn't want to leave… starting over.");
            setTimeout(() => { if (gone()) return; round = 1; pct = 0; bar.style.width = "0%"; restart(); }, 1400);
            return;
          }
          if (pct >= 100) { pct = 100; clearInterval(tick); quiz(); }
          bar.style.width = pct + "%"; label.textContent = pct + "%";
        }, 80);
        const restart = () => {
          const again = setInterval(() => {
            if (gone()) return clearInterval(again);
            pct = Math.min(100, pct + 7); bar.style.width = pct + "%"; label.textContent = pct + "%";
            if (pct >= 100) { clearInterval(again); quiz(); }
          }, 80);
        };
        const quiz = () => {
          status.textContent = "";
          const box = H.input("", { inputmode: "numeric", autocomplete: "off", placeholder: "?" });
          const check = () => { if (box.value.trim() === "27") next(); else status.textContent = L("再算一次。", "Count again."); };
          box.addEventListener("keydown", (e) => { if (e.key === "Enter") check(); });
          H.put(ask, el("p", null, L("最後一題：8、9、6、4 加起來是多少？", "Last one: what is 8 + 9 + 6 + 4?")), el("div.pk-row", null, box, H.btn(L("送出", "Submit"), { variant: "primary", onclick: check })));
          box.focus();
        };
      };

      const draw = () => {
        status.textContent = "";
        H.put(dots, [1, 2, 3].map((n) => el("i" + (n < step ? ".done" : n === step ? ".on" : ""))));
        [runaway, backwards, loading][step - 1]();
      };
      H.openLayer("modal", L("想關掉浮水印？先過三關", "Want the watermark off? Pass three tests first"),
        el("div.pk", null, dots, stage, status), [H.btn(L("算了", "Never mind"), { variant: "ghost", onclick: () => end(false) })], { id: "prank" });
      const scrim = document.querySelector("#layer .scrim");
      if (scrim) scrim.onclick = () => end(false);
      next();
    });
  };
})();
