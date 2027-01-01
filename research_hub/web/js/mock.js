/* Research Hub — essay exam types, rubrics and mock exam papers.
   Question types: explain, compare, critique, apply (a theory to your own research) and "creative" (a theory applied to an
   odd everyday situation, the kind a playful professor sets). Each question carries a rubric: criterion | points | what earns them. */
(function () {
  const H = window.H;
  const { el } = H;
  const L = (zh, en) => (H.lang === "en" ? en : zh);
  const busy = async (btn, fn) => {
    btn.disabled = true; btn.classList.add("busy");
    try { return await fn(); } catch (e) { H.toast(e.message, "error"); } finally { btn.disabled = false; btn.classList.remove("busy"); }
  };
  const download = (url) => { const a = el("a", { href: url + "?token=" + encodeURIComponent(H.token) }); document.body.append(a); a.click(); a.remove(); };

  H.QTYPES = { explain: ["說明題", "Explain"], compare: ["比較題", "Compare"], critique: ["評論題", "Critique"], apply: ["應用題", "Apply"], creative: ["腦洞應用題", "Theory in an odd setting"] };
  const TYPE_HINT = {
    explain: ["定義概念、說明理論、分點論述，最後一句話回答題目", "Define, explain the theory, argue point by point, conclude"],
    compare: ["兩個概念從至少三個面向比較異同，說明各自適用時機", "Compare two concepts on three or more dimensions"],
    critique: ["評論一篇文獻：摘要、優點、三項限制與改善建議（從你的文獻庫出題）", "Critique a paper from your library"],
    apply: ["用某個理論推導你研究中 X 對 Y 的假設、機制與邊界條件", "Derive your own X → Y hypothesis from a theory"],
    creative: ["拿一個理論分析意想不到的情境（霍格華茲、分組報告搭便車、你的貓…）：誰是誰、理論預測什麼、哪裡失靈", "Apply a theory to an odd situation: who is who, what it predicts, where it breaks"],
  };
  const RUBRIC = {
    explain: [["概念定義", 25, "正確定義題目中的關鍵概念"], ["理論依據與文獻", 25, "指出理論或學者的核心主張"], ["分點論述", 25, "分點、有條理地回答每個子題"], ["舉例", 15, "用自己的研究或一篇文獻具體舉例"], ["結論", 10, "最後用一句話回答題目"]],
    compare: [["各自定義", 20, "分別定義要比較的概念"], ["比較面向", 35, "至少三個面向的異同（目的、假設、資料、適用時機…）"], ["適用時機", 20, "說明各自適合什麼情況"], ["舉例", 15, "各舉一個例子"], ["結論", 10, "總結核心差異"]],
    critique: [["摘要研究", 20, "簡述研究問題、方法與發現"], ["優點", 20, "指出研究的貢獻與優點"], ["限制與批判", 35, "有理由的批判：理論、設計、測量、推論"], ["改善建議", 15, "具體可行的改善方式"], ["結論", 10, "整體評價"]],
    apply: [["理論核心邏輯", 25, "說明理論的核心假設與機制"], ["對應研究情境", 30, "把理論的概念對應到研究中的變數或行動者"], ["推導假設或預測", 25, "依理論推論出可檢驗的假設或預測"], ["邊界條件與限制", 10, "理論在此情境的限制或邊界"], ["結論", 10, "總結理論帶來的洞見"]],
    creative: [["理論核心假設", 25, "先講清楚理論的核心假設，才能套用"], ["情境元素對應", 25, "情境中誰是誰：把角色、資源、規則對應到理論概念"], ["用理論推論", 25, "理論會預測會發生什麼，並說明為什麼"], ["理論解釋不到之處", 15, "指出這個情境裡理論失靈或需要修正的地方"], ["回到學術意涵", 10, "這個分析對研究或管理實務有什麼啟示"]],
  };
  H.defaultRubric = (qtype) => (RUBRIC[qtype] || RUBRIC.explain).map(([n, p, d]) => `${n} | ${p} | ${d}`).join("\n");
  H.guessQtype = function (text) {
    const t = text || "";
    if (/比較|異同|差異|相較|區別|compare|contrast|differ/i.test(t)) return "compare";
    if (/請評論|批判|critique|evaluate|作為審稿人|假設你是.{0,12}審稿人|請指出.{0,20}(?:誤差|偏誤|缺失|問題)/i.test(t)) return "critique";
    if (/請(?:分別)?設計|如果你是研究者|假設你(?:以|要)/.test(t)) return "apply";
    if (/(?:以|用|運用|套用).{0,20}(?:理論|觀點|模式).{0,20}(?:分析|解釋|推導)/.test(t)) return "apply";
    return "explain";
  };

  /* Per-criterion result of a graded answer. */
  H.rubricView = function (r) {
    const rows = r.breakdown || [];
    if (!rows.length) return null;
    return el("table.rb-table", null,
      el("thead", null, el("tr", null, [L("評分項目", "Criterion"), L("得分", "Score"), L("得分要件", "What earns it"), L("回饋", "Note")].map((h) => el("th", { scope: "col" }, h)))),
      el("tbody", null, rows.map((x) => {
        const pct = x.points ? x.earned / x.points : 0;
        return el("tr." + (pct >= 0.7 ? "hi" : pct >= 0.4 ? "mid" : "lo"), null, el("th", { scope: "row" }, x.name),
          el("td.mono", null, `${x.earned} / ${x.points}`, el("span.rb-bar", null, el("i", { style: { width: Math.round(pct * 100) + "%" } }))),
          el("td.muted", null, x.desc || ""), el("td", null, x.note || ""));
      })));
  };

  /* Generate questions of one type. */
  H.openGenerate = function (useAi) {
    let qtype = "creative";
    const theory = H.input("", { placeholder: L("指定理論（選填），例如 代理理論", "Theory (optional)"), list: "gen-theories" });
    const scenario = H.input("", { placeholder: L("指定情境（選填），例如 期末分組報告有人搭便車", "Situation (optional)") });
    const count = H.select("4", [["2", "2"], ["3", "3"], ["4", "4"], ["6", "6"]], { "aria-label": L("題數", "How many") });
    const folder = H.input(H.ui.examFolder && H.ui.examFolder !== "*" ? H.ui.examFolder : "", { placeholder: L("存到資料夾（選填）", "Folder (optional)"), list: "exam-folders" });
    const ai = el("input", { type: "checkbox", checked: !!useAi });
    const types = el("div.hk-choice", { role: "radiogroup" });
    const scenRow = el("div");
    const draw = () => {
      H.put(types, Object.keys(H.QTYPES).map((k) => el("button.hk-opt" + (qtype === k ? ".on" : ""), { type: "button", role: "radio", "aria-checked": String(qtype === k),
        onclick: () => { qtype = k; draw(); } }, el("strong", null, L(...H.QTYPES[k])), el("span", null, L(...TYPE_HINT[k])))));
      scenRow.hidden = qtype !== "creative";
    };
    draw();
    const go = H.btn(L("出題", "Generate"), { icon: "sparkle", variant: "primary", onclick: () => busy(go, async () => {
      const r = await H.api("/api/exam/generate", { body: { qtype, count: Number(count.value), theory: theory.value, scenario: scenario.value, ai: ai.checked, lang: H.lang } });
      r.questions.forEach((q) => { q.folder = folder.value.trim() || L(...H.QTYPES[qtype]); });
      H.showCandidates(r, L(`${H.QTYPES[qtype][0]}：勾選要加入題庫的題目`, `${H.QTYPES[qtype][1]}: tick the ones to keep`),
        r.method === "ai" ? L("由 AI 出題，每題附答題架構與評分標準。", "Written by AI, each with an outline and rubric.")
          : L("依題型範本，從你的理論、變數、文獻與內建情境組合出題；每題附答題架構與評分標準。勾選 AI 可出更多變化的題目。", "From templates combined with your theories, variables and papers; each with an outline and rubric."));
    }) });
    const theories = [...new Set([(H.state.grounding || {}).main_theory, ...(H.state.relations || []).map((x) => x.theory)].filter(Boolean))];
    H.openLayer("modal", L("依題型出題", "Generate questions by type"), el("div.gen", null,
      el("datalist", { id: "gen-theories" }, theories.map((t) => el("option", { value: t }))),
      types,
      el("div.form-grid", null, H.field(L("理論", "Theory"), theory), el("div", { hidden: false }, scenRow, H.field(L("情境（腦洞題）", "Situation"), scenario)),
        H.field(L("題數", "How many"), count), H.field(L("資料夾", "Folder"), folder)),
      el("p.hint", null, L("腦洞題的重點不是答案好笑，而是：先講清楚理論的核心假設，再把情境裡的角色對應到理論概念，推論會發生什麼，最後指出理論在哪裡失靈、回到學術意涵。", "The point of a creative question: state the theory's assumptions, map the situation onto them, predict, find where the theory breaks, and return to research."))),
    [el("label.ci-prov.left", null, ai, el("span", null, L("用 AI 出題", "Use AI"))), H.btn(L("取消", "Cancel"), { variant: "ghost", onclick: H.closeLayer }), go], { wide: true });
  };

  /* ---------- mock exams ---------- */
  H.mockView = function (useAi) {
    const s = H.state, mocks = s.mocks || [];
    const folders = [...new Set(s.questions.map((q) => q.folder || "").filter(Boolean))];
    const count = H.select("4", [["2", "2"], ["3", "3"], ["4", "4"], ["5", "5"], ["6", "6"]], { "aria-label": L("題數", "Questions") });
    const minutes = H.input("", { type: "number", min: 0, max: 600, placeholder: L("自動", "auto"), "aria-label": L("作答時間", "Minutes") });
    const folder = H.select(H.ui.examFolder && H.ui.examFolder !== "*" ? H.ui.examFolder : "", [["", L("全部資料夾", "All folders")], ...folders.map((f) => [f, f])]);
    const mode = H.select("mixed", [["mixed", L("難度與題型混合", "Mixed difficulty and types")], ["weak", L("弱點優先（低分、到期）", "Weak spots first")], ["random", L("隨機", "Random")]]);
    const build = H.btn(L("組一份試卷並開始作答", "Build a paper and start"), { icon: "play", variant: "primary", onclick: () => busy(build, async () => {
      const r = await H.api("/api/exam/mock", { body: { count: Number(count.value), minutes: Number(minutes.value || 0), folder: folder.value, mode: mode.value } });
      await H.refresh(true);
      H.takeMock(H.state.mocks.find((m) => m.id === r.id), useAi);
    }) });
    const exportBtn = (m, key) => H.btn(key ? L("匯出解答", "Answer key") : L("匯出試卷", "Export paper"), { icon: "download", small: true, variant: "ghost",
      onclick: async (e) => { try { const r = await H.api("/api/export/mock-docx", { body: { id: m.id, key, lang: H.lang } }); download(r.url); } catch (err) { H.toast(err.message, "error"); } } });
    return el("div.mk", null,
      el("div.card", null, el("div.card-head", null, el("h4", null, L("組一份模擬試卷", "Build a mock exam"))),
        el("div.mk-form", null, H.field(L("題數", "Questions"), count), H.field(L("作答時間（分鐘）", "Minutes"), minutes), H.field(L("範圍", "Scope"), folder), H.field(L("選題方式", "Selection"), mode), build),
        el("p.hint", null, L("整份作答完才交卷，每題依評分標準逐項給分，成績會記進練習紀錄與弱點分析。也可以匯出 Word 試卷列印，另附解答與評分標準。", "Answer the whole paper, then hand in: each question is graded by its rubric and recorded in your history. Export to Word to print, with a separate answer key."))),
      mocks.length ? el("div.ex-list", null, mocks.map((m) => {
        const n = (m.question_ids || "").split(",").filter(Boolean).length;
        return el("article.ex-card." + (m.status === "done" ? "practiced" : ""), null,
          el("div.ex-card-head", null, el("strong", null, m.title), el("span.pill" + (m.status === "done" ? (m.score >= 80 ? ".approved" : "") : ".warn"), null,
            m.status === "done" ? L(`${m.score} 分`, `${m.score}`) : L("未作答", "Not taken")),
            el("span.mono.muted.sm.push", null, L(`${n} 題 · ${m.minutes} 分鐘`, `${n} questions · ${m.minutes} min`))),
          el("div.ex-actions", null,
            H.btn(m.status === "done" ? L("看結果／重考", "Results / retake") : L("開始作答", "Start"), { icon: "play", small: true, variant: "outline", onclick: () => H.takeMock(m, useAi) }),
            exportBtn(m, false), exportBtn(m, true)));
      })) : el("p.empty", null, L("還沒有模擬試卷。", "No mock exams yet.")));
  };

  H.takeMock = function (mock, useAi) {
    if (!mock) return;
    const s = H.state;
    const ids = (mock.question_ids || "").split(",").map(Number).filter(Boolean);
    const qs = ids.map((id) => H.by(s.questions, id)).filter(Boolean);
    const total = (mock.minutes || 30 * qs.length) * 60;
    let left = total, timer = null, done = false, current = 0;
    const answers = Object.fromEntries(qs.map((q) => [q.id, ""]));
    const clock = el("span.ex-clock.mono");
    const show = () => { clock.textContent = `${String(Math.floor(Math.abs(left) / 60)).padStart(2, "0")}:${String(Math.abs(left) % 60).padStart(2, "0")}${left < 0 ? " +" : ""}`; clock.classList.toggle("late", left < 0); };
    const tabs = el("div.seg.small.mk-tabs", { role: "tablist" });
    const pane = el("div.mk-pane");
    const result = el("div.mk-result");
    const ai = el("input", { type: "checkbox", checked: !!useAi });
    const count = (t) => (t.match(/[\u3400-\u9fff]/g) || []).length + (t.match(/[A-Za-z]+/g) || []).length;
    const drawTabs = () => H.put(tabs, qs.map((q, i) => el("button.seg-btn", { type: "button", role: "tab", "aria-selected": String(i === current), "aria-checked": String(i === current),
      onclick: () => { current = i; drawTabs(); drawPane(); } }, `${i + 1}${answers[q.id].trim() ? " ✓" : ""}`)));
    const drawPane = () => {
      const q = qs[current];
      const qtype = q.qtype || H.guessQtype(q.text);
      const box = H.textarea(answers[q.id], { rows: 16, class: "ex-answer", placeholder: L("在這裡作答。", "Answer here.") });
      const wc = el("span.mono.muted.sm", null, L(`${count(box.value)} 字`, `${count(box.value)} words`));
      box.addEventListener("input", () => { answers[q.id] = box.value; wc.textContent = L(`${count(box.value)} 字`, `${count(box.value)} words`); if (!timer && !done) timer = setInterval(() => { left -= 1; show(); if (!document.body.contains(clock)) clearInterval(timer); }, 1000); });
      box.addEventListener("blur", drawTabs);
      H.put(pane, el("div.ex-qbox", null, el("div.ex-card-head", null, el("strong.mono", null, L(`第 ${current + 1} 題`, `Question ${current + 1}`)), el("span.pill.qtype", null, L(...(H.QTYPES[qtype] || ["", ""]))),
        q.difficulty ? el("span.pill.diff-" + q.difficulty, null, L(...({ easy: ["簡單", "Easy"], medium: ["中等", "Medium"], hard: ["難", "Hard"] }[q.difficulty] || [q.difficulty, q.difficulty]))) : null), el("p.ex-qtext", null, q.text),
        el("details.c5-more", null, el("summary", null, L("看評分標準", "See the rubric")), el("pre.ex-pre", null, q.rubric || H.defaultRubric(qtype)))), box, wc);
      requestAnimationFrame(() => box.focus());
    };
    show(); drawTabs(); drawPane();
    const warn = el("p.mk-warn", { role: "alert" });
    let warned = false;
    const submit = H.btn(L("交卷", "Hand in"), { icon: "check", variant: "primary", onclick: () => busy(submit, async () => {
      const blank = qs.filter((q) => !answers[q.id].trim()).length;
      // ask inside this window: a separate confirm dialog would replace the exam and its answers
      if (blank && !warned) {
        warned = true;
        warn.textContent = L(`還有 ${blank} 題沒寫。再按一次「交卷」就會送出，沒寫的題目記 0 分。`, `${blank} question(s) are blank. Press Hand in again to submit; blank ones score 0.`);
        return;
      }
      clearInterval(timer); done = true;
      warn.textContent = "";
      const r = await H.api("/api/exam/mock/submit", { body: { id: mock.id, answers, seconds: Math.max(0, total - left), ai: ai.checked, lang: H.lang } });
      H.put(result, el("div.ex-score", null, el("strong.mono", null, r.score), el("span", null, L(" / 100（各題平均）", " / 100 (average)"))),
        r.results.map((x, i) => {
          const q = H.by(qs, x.id) || qs[i];
          return el("details.mk-res", { open: i === 0 || null }, el("summary", null, el("strong.mono", null, `${i + 1}.`), el("span", null, (q ? q.text : "").slice(0, 60) + "…"),
            el("span.pill" + (x.score >= 80 ? ".approved" : x.score >= 60 ? "" : ".warn"), null, x.method === "blank" ? L("未作答", "Blank") : `${x.score}`)),
            H.rubricView(x), x.missed && x.missed.length ? el("ul.ex-miss", null, x.missed.map((p) => el("li", null, H.icon("alert", 13), p))) : null,
            x.gaps ? el("p", null, el("b", null, L("不足 ", "Gaps ")), x.gaps) : null, x.tip ? el("p", null, el("b", null, L("改寫建議 ", "Tip ")), x.tip) : null);
        }));
      result.scrollIntoView({ behavior: "smooth", block: "start" });
      setTimeout(() => { submit.hidden = true; }, 0);  // handed in: retake from the list
      H.refresh(true);
    }) });
    H.openLayer("modal", mock.title, el("div.mk-take", null,
      el("div.ex-meta", null, clock, el("span.muted.sm", null, L(`共 ${qs.length} 題 · ${mock.minutes} 分鐘 · 開始打字後計時`, `${qs.length} questions · ${mock.minutes} min`)), tabs),
      pane, warn, result),
    [el("label.ci-prov.left", null, ai, el("span", null, L("AI 依評分標準講評", "AI grading by rubric"))), H.btn(L("關閉", "Close"), { variant: "ghost", onclick: H.closeLayer }), submit], { wide: true });
  };
})();
