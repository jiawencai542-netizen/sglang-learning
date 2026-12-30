/* ==========================================================================
   《CUDA 与昇腾（Ascend）运行时与任务调度原理与源码精讲》共享交互引擎
   覆盖：主题/字号持久化、侧边栏导航、4标签页、动态沙盘、源码对照、
        全题型自动判卷（判断/单选/多选/填空/解答采分自评）、
        K1-Kn 薄弱点诊断、跨页本地进度追踪与动态高三错题本（localStorage）
   ========================================================================== */

(function () {
  const STORE_PROGRESS = "runtime_tb_progress_v1";
  const STORE_MISTAKES = "runtime_tb_mistakes_v1";
  const STORE_THEME = "runtime_tb_theme_v1";
  const STORE_FONT = "runtime_tb_font_v1";

  function readJSON(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch (_) {
      return fallback;
    }
  }

  function writeJSON(key, val) {
    try {
      localStorage.setItem(key, JSON.stringify(val));
    } catch (_) {}
  }

  function escHtml(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function normStr(s) {
    return String(s || "")
      .trim()
      .toLowerCase()
      .replace(/[\s\-_，,。；;、（）()【】\[\]]+/g, "");
  }

  /* ------------------------------------------------------------------
     Theme, Font Size & Sidebar Chrome
  ------------------------------------------------------------------ */
  function initChrome() {
    const savedTheme = localStorage.getItem(STORE_THEME) || "light";
    document.documentElement.setAttribute("data-theme", savedTheme);
    const savedFont = localStorage.getItem(STORE_FONT) || "normal";
    document.documentElement.setAttribute("data-font", savedFont);

    const themeBtn = document.getElementById("tb-theme-btn");
    if (themeBtn) {
      themeBtn.textContent = savedTheme === "dark" ? "☀️ 亮色纸张" : "🌙 护眼暗色";
      themeBtn.addEventListener("click", function () {
        const cur = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
        document.documentElement.setAttribute("data-theme", cur);
        localStorage.setItem(STORE_THEME, cur);
        themeBtn.textContent = cur === "dark" ? "☀️ 亮色纸张" : "🌙 护眼暗色";
      });
    }

    const fontBtn = document.getElementById("tb-font-btn");
    if (fontBtn) {
      fontBtn.textContent = savedFont === "large" ? "字号: 大" : "字号: 标";
      fontBtn.addEventListener("click", function () {
        const cur = document.documentElement.getAttribute("data-font") === "large" ? "normal" : "large";
        document.documentElement.setAttribute("data-font", cur);
        localStorage.setItem(STORE_FONT, cur);
        fontBtn.textContent = cur === "large" ? "字号: 大" : "字号: 标";
      });
    }

    const sidebar = document.getElementById("tb-sidebar");
    const menuBtn = document.getElementById("tb-menu-btn");
    const backdrop = document.getElementById("tb-sidebar-backdrop");
    if (sidebar && window.innerWidth <= 960) {
      sidebar.classList.add("collapsed");
    }
    if (menuBtn && sidebar) {
      menuBtn.addEventListener("click", function () {
        sidebar.classList.toggle("collapsed");
      });
    }
    if (backdrop && sidebar) {
      backdrop.addEventListener("click", function () {
        sidebar.classList.add("collapsed");
      });
    }

    refreshSidebarBadges();
  }

  function refreshSidebarBadges() {
    const progress = readJSON(STORE_PROGRESS, {});
    document.querySelectorAll("[data-nav-id]").forEach(function (el) {
      const id = el.getAttribute("data-nav-id");
      const rec = progress[id];
      const dot = el.querySelector(".tb-done-dot");
      if (dot && rec && typeof rec.score === "number") {
        dot.textContent = rec.score + "/" + rec.max;
      }
    });
    const mistakes = readJSON(STORE_MISTAKES, []);
    const activeCount = mistakes.filter(function (m) { return !m.mastered; }).length;
    document.querySelectorAll(".tb-mistake-count").forEach(function (el) {
      el.textContent = activeCount > 0 ? " (" + activeCount + ")" : "";
    });
  }

  function recordMistake(entry) {
    const list = readJSON(STORE_MISTAKES, []);
    const idx = list.findIndex(function (m) {
      return m.pageId === entry.pageId && m.qid === entry.qid;
    });
    if (idx >= 0) {
      list[idx] = Object.assign({}, list[idx], entry, {
        mastered: false,
        wrongCount: (list[idx].wrongCount || 1) + 1,
        updatedAt: new Date().toLocaleDateString("zh-CN")
      });
    } else {
      list.unshift(Object.assign({}, entry, {
        mastered: false,
        wrongCount: 1,
        updatedAt: new Date().toLocaleDateString("zh-CN")
      }));
    }
    writeJSON(STORE_MISTAKES, list);
  }

  function markCorrectIfExists(pageId, qid) {
    const list = readJSON(STORE_MISTAKES, []);
    let changed = false;
    list.forEach(function (m) {
      if (m.pageId === pageId && m.qid === qid && !m.mastered) {
        m.streak = (m.streak || 0) + 1;
        if (m.streak >= 2) m.mastered = true;
        changed = true;
      }
    });
    if (changed) writeJSON(STORE_MISTAKES, list);
  }

  /* ------------------------------------------------------------------
     Lesson Interactive Engine (Tabs + Sandbox + Code Cards + Quiz)
  ------------------------------------------------------------------ */
  function initLessonPage(data) {
    // 1. Primary 4-Tab switcher
    const tabNames = ["principle", "sandbox", "code", "quiz"];
    window.tbSwitchTab = function (tab) {
      tabNames.forEach(function (t) {
        const panel = document.getElementById("panel-" + t);
        const btn = document.getElementById("tab-btn-" + t);
        if (panel) panel.classList.toggle("tb-hidden", t !== tab);
        if (btn) btn.classList.toggle("active", t === tab);
      });
      window.scrollTo({ top: 0, behavior: "smooth" });
    };

    // 2. Dynamic Sandbox
    if (data.sandbox && data.sandbox.steps && data.sandbox.steps.length) {
      let curStep = 0;
      const steps = data.sandbox.steps;
      function renderStep() {
        const s = steps[curStep];
        const ind = document.getElementById("sb-indicator");
        const prev = document.getElementById("sb-prev");
        const next = document.getElementById("sb-next");
        if (ind) ind.textContent = "第 " + (curStep + 1) + " / " + steps.length + " 步";
        if (prev) prev.disabled = curStep === 0;
        if (next) next.disabled = curStep === steps.length - 1;

        const pills = document.getElementById("sb-pills");
        if (pills) {
          pills.innerHTML = steps.map(function (st, idx) {
            return '<button type="button" class="tb-btn tb-btn-sm ' + (idx === curStep ? "tb-btn-primary" : "") + '" onclick="tbGoStep(' + idx + ')">' + escHtml(st.badge) + "</button>";
          }).join("");
        }

        const badge = document.getElementById("sb-badge");
        const title = document.getElementById("sb-title");
        const desc = document.getElementById("sb-desc");
        const svgBox = document.getElementById("sb-svg");
        const metricsBox = document.getElementById("sb-metrics");
        const statusLine = document.getElementById("sb-status");
        const ptsBox = document.getElementById("sb-points");

        if (badge) badge.textContent = s.badge;
        if (title) title.textContent = s.title;
        if (desc) desc.textContent = s.desc;
        if (svgBox) svgBox.innerHTML = s.svg;
        if (statusLine) statusLine.textContent = s.status_line || "";
        if (metricsBox) {
          metricsBox.innerHTML = (s.metrics || []).map(function (m) {
            const tone = m.tone === "warning" ? "tint-warning" : m.tone === "success" ? "tint-success" : "tint-primary";
            const col = m.tone === "warning" ? "tb-warning" : m.tone === "success" ? "tb-success" : "tb-primary";
            return '<div class="tb-metric-box ' + tone + '"><div class="tb-xs tb-muted">' + escHtml(m.label) + '</div><div class="tb-metric-val ' + col + '">' + escHtml(m.value) + "</div></div>";
          }).join("");
        }
        if (ptsBox) {
          ptsBox.innerHTML = (s.points || []).map(function (p) {
            return "<li>" + escHtml(p) + "</li>";
          }).join("");
        }
      }
      window.tbGoStep = function (i) { curStep = i; renderStep(); };
      window.tbStepDelta = function (d) {
        const n = curStep + d;
        if (n >= 0 && n < steps.length) { curStep = n; renderStep(); }
      };
      renderStep();
    }

    // 3. Code Mapping Cards
    if (data.code_mapping && data.code_mapping.cards && data.code_mapping.cards.length) {
      const cards = data.code_mapping.cards;
      window.tbSelectCodeCard = function (idx) {
        cards.forEach(function (_, i) {
          const btn = document.getElementById("code-tab-" + i);
          if (btn) btn.classList.toggle("tb-btn-primary", i === idx);
        });
        const c = cards[idx];
        const ex = document.getElementById("code-card-explain");
        const ct = document.getElementById("code-card-title");
        const cf = document.getElementById("code-card-file");
        const cp = document.getElementById("code-card-pre");
        if (ex) ex.innerHTML = c.explain_html;
        if (ct) ct.textContent = c.title;
        if (cf) cf.textContent = c.file + (c.lines ? " : " + c.lines : "");
        if (cp) cp.textContent = c.code;
      };
      window.tbSelectCodeCard(0);
    }

    // 4. Quiz Engine
    initQuizEngine(data, false);
  }

  /* ------------------------------------------------------------------
     Shared Quiz & Exam Grading Engine (Lesson Quiz & Chapter/Mid/Final Exams)
  ------------------------------------------------------------------ */
  function initQuizEngine(data, isExam) {
    const quiz = data.quiz;
    if (!quiz) return;

    const pageId = data.id;
    const pageTitle = (data.section ? data.section + " " : "") + data.title;
    const pageHref = isExam ? "exams/" + pageId + ".html" : "chapters/" + pageId + ".html";
    const totalMax = data.total_points || 100;

    const stateTF = {};
    const stateMC = {};
    const stateRubric = {};
    let graded = false;

    const tfList = quiz.tf || [];
    const mcList = quiz.mc || [];
    const fillList = quiz.fill || [];
    const essayList = quiz.essay || [];

    const objMax =
      tfList.reduce(function (a, q) { return a + q.pts; }, 0) +
      mcList.reduce(function (a, q) { return a + q.pts; }, 0) +
      fillList.reduce(function (a, q) { return a + q.pts; }, 0);
    const essayMax = essayList.reduce(function (a, q) { return a + q.pts; }, 0);

    window.tbPickTF = function (qid, val) {
      stateTF[qid] = val;
      document.querySelectorAll("#opts-" + qid + " .tb-q-opt").forEach(function (b) {
        b.classList.toggle("selected", b.getAttribute("data-val") === val);
      });
    };

    window.tbPickMC = function (qid, val, multi) {
      if (!multi) {
        stateMC[qid] = [val];
      } else {
        const s = new Set(stateMC[qid] || []);
        if (s.has(val)) s.delete(val); else s.add(val);
        stateMC[qid] = Array.from(s).sort();
      }
      const picked = new Set(stateMC[qid] || []);
      document.querySelectorAll("#opts-" + qid + " .tb-q-opt").forEach(function (b) {
        b.classList.toggle("selected", picked.has(b.getAttribute("data-val")));
      });
    };

    window.tbToggleRubric = function (rid) {
      const cb = document.getElementById(rid);
      stateRubric[rid] = cb ? cb.checked : false;
      if (graded) updateDiag();
    };

    function showFb(id, ok, msg) {
      const el = document.getElementById("fb-" + id);
      if (!el) return;
      el.className = "tb-fb " + (ok ? "tint-success" : "tint-error");
      el.textContent = (ok ? "✅ " : "❌ ") + msg;
    }

    function compute() {
      const kEarned = {};
      const kMax = {};
      (data.knowledge_points || []).forEach(function (kp) {
        kEarned[kp.id] = 0;
        kMax[kp.id] = 0;
      });
      function addMax(k, p) { kMax[k] = (kMax[k] || 0) + p; if (kEarned[k] == null) kEarned[k] = 0; }
      function addEarn(k, p) { kEarned[k] = (kEarned[k] || 0) + p; }

      let objScore = 0;
      let essayScore = 0;

      tfList.forEach(function (q) {
        addMax(q.k, q.pts);
        const ok = stateTF[q.id] === q.ans;
        if (ok) {
          objScore += q.pts;
          addEarn(q.k, q.pts);
          markCorrectIfExists(pageId, q.id);
        } else {
          recordMistake({
            pageId: pageId, pageTitle: pageTitle, pageHref: pageHref,
            qid: q.id, qType: "判断题", k: q.k,
            stem: q.text, expected: q.ans === "T" ? "正确" : "错误",
            note: q.bad
          });
        }
        showFb(q.id, ok, ok ? q.ok : (stateTF[q.id] ? "" : "【未作答】") + q.bad);
      });

      mcList.forEach(function (q) {
        addMax(q.k, q.pts);
        const picked = (stateMC[q.id] || []).slice().sort().join(",");
        const expected = q.ans.slice().sort().join(",");
        const ok = picked === expected;
        if (ok) {
          objScore += q.pts;
          addEarn(q.k, q.pts);
          markCorrectIfExists(pageId, q.id);
        } else {
          recordMistake({
            pageId: pageId, pageTitle: pageTitle, pageHref: pageHref,
            qid: q.id, qType: q.multi ? "多选题" : "单选题", k: q.k,
            stem: q.text, expected: q.ans.join("、"),
            note: q.bad
          });
        }
        showFb(q.id, ok, ok ? q.ok : (picked ? "" : "【未作答】") + q.bad);
      });

      fillList.forEach(function (q) {
        addMax(q.k, q.pts);
        const perBlank = q.pts / q.blanks.length;
        let pts = 0;
        const parts = [];
        q.blanks.forEach(function (b, idx) {
          const inp = document.getElementById("in-" + q.id + "-" + idx);
          const raw = inp ? inp.value : "";
          const norm = normStr(raw);
          const accepted = (b.accept || []).map(normStr);
          const ok = norm.length > 0 && accepted.includes(norm);
          if (ok) pts += perBlank;
          parts.push("空" + (idx + 1) + ": " + (ok ? "✓" : "✗ 标答=" + b.std));
        });
        pts = Math.round(pts * 10) / 10;
        objScore += pts;
        addEarn(q.k, pts);
        if (pts === q.pts) {
          markCorrectIfExists(pageId, q.id);
        } else {
          recordMistake({
            pageId: pageId, pageTitle: pageTitle, pageHref: pageHref,
            qid: q.id, qType: "填空题", k: q.k,
            stem: q.prompt,
            expected: q.blanks.map(function (b, i) { return "空" + (i + 1) + ":" + b.std; }).join(" ｜ "),
            note: parts.join(" ｜ ")
          });
        }
        showFb(q.id, pts === q.pts, "得 " + pts + "/" + q.pts + " 分 ｜ " + parts.join(" ｜ "));
      });

      essayList.forEach(function (q) {
        const rb = document.getElementById("rubric-" + q.id);
        if (rb) rb.classList.remove("tb-hidden");
        let qEarn = 0;
        q.rubric.forEach(function (r) {
          addMax(r.k, r.pts);
          if (stateRubric[r.id]) {
            essayScore += r.pts;
            qEarn += r.pts;
            addEarn(r.k, r.pts);
          }
        });
        if (qEarn < q.pts) {
          recordMistake({
            pageId: pageId, pageTitle: pageTitle, pageHref: pageHref,
            qid: q.id, qType: "解答题", k: (q.ks || []).join("/"),
            stem: q.title + "：" + q.prompt,
            expected: q.rubric.map(function (r) { return r.label; }).join("；"),
            note: "当前自评 " + qEarn + "/" + q.pts + " 分，请对照图文详解补齐遗漏采分点。"
          });
        } else {
          markCorrectIfExists(pageId, q.id);
        }
      });

      return { objScore: objScore, essayScore: essayScore, total: objScore + essayScore, kEarned: kEarned, kMax: kMax };
    }

    function updateDiag() {
      const res = compute();
      const diag = document.getElementById("tb-diag-panel");
      if (diag) diag.classList.remove("tb-hidden");
      const tot = document.getElementById("tb-diag-total");
      const spl = document.getElementById("tb-diag-split");
      const ttl = document.getElementById("tb-score-title");
      const bars = document.getElementById("tb-diag-bars");

      if (tot) tot.textContent = "总分：" + res.total + " / " + totalMax + " 分";
      if (spl) spl.textContent = "客观题自动批改 " + res.objScore + "/" + objMax + " 分 ＋ 解答题采分自评 " + res.essayScore + "/" + essayMax + " 分";
      if (ttl) ttl.textContent = "阅卷完成！当前总分 " + res.total + " / " + totalMax + " 分（已自动同步进度与错题本）";

      if (bars) {
        bars.innerHTML = Object.keys(res.kMax).filter(function (k) { return res.kMax[k] > 0; }).map(function (k) {
          const pct = Math.round((res.kEarned[k] / res.kMax[k]) * 100);
          const cls = pct >= 80 ? "tb-success" : pct >= 60 ? "tb-primary" : "tb-error";
          return '<div class="tb-kp-item"><div style="display:flex;justify-content:space-between;font-weight:700;"><span>' + escHtml(k) + '</span><span class="tb-mono ' + cls + '">' + pct + '%</span></div><div class="tb-progress-bar" style="margin:6px 0;"><div class="tb-progress-fill" style="width:' + pct + '%;"></div></div><div class="tb-xs tb-muted tb-mono">' + res.kEarned[k] + " / " + res.kMax[k] + " 分</div></div>";
        }).join("");
      }

      // Persist score to localStorage
      const prog = readJSON(STORE_PROGRESS, {});
      prog[pageId] = { score: res.total, max: totalMax, updatedAt: new Date().toLocaleDateString("zh-CN") };
      writeJSON(STORE_PROGRESS, prog);
      refreshSidebarBadges();
    }

    window.tbGradeAll = function () {
      graded = true;
      updateDiag();
      const lock = document.getElementById("tb-sol-lock");
      const book = document.getElementById("tb-sol-book");
      if (lock) lock.classList.add("tb-hidden");
      if (book) book.classList.remove("tb-hidden");
    };

    window.tbUnlockSolutions = function () {
      const lock = document.getElementById("tb-sol-lock");
      const book = document.getElementById("tb-sol-book");
      if (lock) lock.classList.add("tb-hidden");
      if (book) {
        book.classList.remove("tb-hidden");
        book.scrollIntoView({ behavior: "smooth", block: "start" });
      }
      essayList.forEach(function (q) {
        const rb = document.getElementById("rubric-" + q.id);
        if (rb) rb.classList.remove("tb-hidden");
      });
    };

    window.tbFillDemo = function () {
      tfList.forEach(function (q) { window.tbPickTF(q.id, q.ans); });
      mcList.forEach(function (q) {
        stateMC[q.id] = q.ans.slice();
        const set = new Set(q.ans);
        document.querySelectorAll("#opts-" + q.id + " .tb-q-opt").forEach(function (b) {
          b.classList.toggle("selected", set.has(b.getAttribute("data-val")));
        });
      });
      fillList.forEach(function (q) {
        q.blanks.forEach(function (b, idx) {
          const inp = document.getElementById("in-" + q.id + "-" + idx);
          if (inp) inp.value = (b.accept && b.accept[0]) || b.std;
        });
      });
      essayList.forEach(function (q) {
        const ta = document.getElementById("ta-" + q.id);
        if (ta) ta.value = q.demo || "";
        q.rubric.forEach(function (r) {
          const cb = document.getElementById(r.id);
          if (cb) cb.checked = true;
          stateRubric[r.id] = true;
        });
      });
      window.tbGradeAll();
    };

    window.tbResetQuiz = function () {
      graded = false;
      tfList.forEach(function (q) {
        delete stateTF[q.id];
        document.querySelectorAll("#opts-" + q.id + " .tb-q-opt").forEach(function (b) { b.classList.remove("selected"); });
        const fb = document.getElementById("fb-" + q.id);
        if (fb) fb.className = "tb-fb tb-hidden";
      });
      mcList.forEach(function (q) {
        delete stateMC[q.id];
        document.querySelectorAll("#opts-" + q.id + " .tb-q-opt").forEach(function (b) { b.classList.remove("selected"); });
        const fb = document.getElementById("fb-" + q.id);
        if (fb) fb.className = "tb-fb tb-hidden";
      });
      fillList.forEach(function (q) {
        q.blanks.forEach(function (_, idx) {
          const inp = document.getElementById("in-" + q.id + "-" + idx);
          if (inp) inp.value = "";
        });
        const fb = document.getElementById("fb-" + q.id);
        if (fb) fb.className = "tb-fb tb-hidden";
      });
      essayList.forEach(function (q) {
        const ta = document.getElementById("ta-" + q.id);
        if (ta) ta.value = "";
        const rb = document.getElementById("rubric-" + q.id);
        if (rb) rb.classList.add("tb-hidden");
        q.rubric.forEach(function (r) {
          const cb = document.getElementById(r.id);
          if (cb) cb.checked = false;
          stateRubric[r.id] = false;
        });
      });
      const diag = document.getElementById("tb-diag-panel");
      if (diag) diag.classList.add("tb-hidden");
      const lock = document.getElementById("tb-sol-lock");
      const book = document.getElementById("tb-sol-book");
      if (lock) lock.classList.remove("tb-hidden");
      if (book) book.classList.add("tb-hidden");
      const ttl = document.getElementById("tb-score-title");
      if (ttl) ttl.textContent = "答题卡已清空，可以重新独立作答。";
    };
  }

  /* ------------------------------------------------------------------
     Home Dashboard Progress Hydration
  ------------------------------------------------------------------ */
  function initHomePage() {
    const progress = readJSON(STORE_PROGRESS, {});
    const lessons = document.querySelectorAll("[data-home-lesson]");
    const exams = document.querySelectorAll("[data-home-exam]");
    let doneLessons = 0;
    let doneExams = 0;

    lessons.forEach(function (el) {
      const id = el.getAttribute("data-home-lesson");
      const rec = progress[id];
      const badge = el.querySelector(".home-status");
      if (rec && typeof rec.score === "number") {
        doneLessons++;
        if (badge) {
          badge.textContent = "已练 " + rec.score + "/" + rec.max;
          badge.className = "home-status tb-badge tint-success tb-success tb-mono";
        }
      }
    });

    exams.forEach(function (el) {
      const id = el.getAttribute("data-home-exam");
      const rec = progress[id];
      const badge = el.querySelector(".home-status");
      if (rec && typeof rec.score === "number") {
        doneExams++;
        if (badge) {
          badge.textContent = "成绩 " + rec.score + "/" + rec.max;
          badge.className = "home-status tb-badge tint-primary tb-primary tb-mono";
        }
      }
    });

    const elL = document.getElementById("home-done-lessons");
    const elE = document.getElementById("home-done-exams");
    const elBar = document.getElementById("home-progress-fill");
    const totalItems = lessons.length + exams.length;
    if (elL) elL.textContent = doneLessons + " / " + lessons.length;
    if (elE) elE.textContent = doneExams + " / " + exams.length;
    if (elBar && totalItems > 0) {
      elBar.style.width = Math.round(((doneLessons + doneExams) / totalItems) * 100) + "%";
    }
  }

  /* ------------------------------------------------------------------
     Dynamic Mistake Book Page
  ------------------------------------------------------------------ */
  function initMistakeBookPage() {
    let filterMode = "active";

    function render() {
      const list = readJSON(STORE_MISTAKES, []);
      const filtered = list.filter(function (m) {
        if (filterMode === "active") return !m.mastered;
        if (filterMode === "mastered") return !!m.mastered;
        return true;
      });

      const stats = document.getElementById("mb-stats");
      const activeN = list.filter(function (m) { return !m.mastered; }).length;
      const doneN = list.length - activeN;
      if (stats) {
        stats.textContent = "活跃错题：" + activeN + " 道 ｜ 已销号掌握：" + doneN + " 道 ｜ 累计归档：" + list.length + " 道";
      }

      const wrap = document.getElementById("mb-list");
      if (!wrap) return;
      if (!filtered.length) {
        wrap.innerHTML = '<div class="tb-lock-box"><div style="font-weight:700;margin-bottom:6px;">当前筛选下暂无错题记录</div><div class="tb-xs tb-muted">在任意课时习题或章节/期中/期末试卷中交卷后，失分题目会自动归档至此，连续重做正确 2 次将自动销号。</div></div>';
        return;
      }

      wrap.innerHTML = filtered.map(function (m, idx) {
        const realIdx = list.indexOf(m);
        return (
          '<article class="tb-q-card">' +
            '<div style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px;align-items:center;">' +
              '<div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;">' +
                '<span class="tb-badge ' + (m.mastered ? "tint-success tb-success" : "tint-error tb-error") + '">' + (m.mastered ? "已销号 ✓" : "待重考 · 错 " + (m.wrongCount || 1) + " 次") + "</span>" +
                '<span class="tb-badge tint-muted">' + escHtml(m.qType) + " · " + escHtml(m.k) + "</span>" +
                '<a href="' + escHtml(m.pageHref) + '" class="tb-xs" style="font-weight:700;">来源：' + escHtml(m.pageTitle) + " →</a>" +
              "</div>" +
              '<div style="display:flex;gap:6px;">' +
                '<button type="button" class="tb-btn tb-btn-sm" onclick="tbToggleMistakeMastered(' + realIdx + ')">' + (m.mastered ? "重新激活" : "标记已掌握") + "</button>" +
                '<button type="button" class="tb-btn tb-btn-sm" onclick="tbDeleteMistake(' + realIdx + ')">移除</button>' +
              "</div>" +
            "</div>" +
            '<div style="font-size:14px;font-weight:600;">' + escHtml(m.stem) + "</div>" +
            '<div class="tb-callout tint-primary" style="margin:0;font-size:13px;"><strong>标准答案 / 采分要点：</strong>' + escHtml(m.expected) + "<br/><span class='tb-muted'>记录诊断：" + escHtml(m.note) + "</span></div>" +
          "</article>"
        );
      }).join("");
    }

    window.tbSetMistakeFilter = function (mode) {
      filterMode = mode;
      ["active", "mastered", "all"].forEach(function (f) {
        const b = document.getElementById("mb-f-" + f);
        if (b) b.classList.toggle("tb-btn-primary", f === mode);
      });
      render();
    };
    window.tbToggleMistakeMastered = function (idx) {
      const list = readJSON(STORE_MISTAKES, []);
      if (list[idx]) { list[idx].mastered = !list[idx].mastered; writeJSON(STORE_MISTAKES, list); }
      refreshSidebarBadges();
      render();
    };
    window.tbDeleteMistake = function (idx) {
      const list = readJSON(STORE_MISTAKES, []);
      list.splice(idx, 1);
      writeJSON(STORE_MISTAKES, list);
      refreshSidebarBadges();
      render();
    };
    window.tbClearMistakes = function () {
      if (confirm("确认清空本地全部错题记录吗？")) {
        writeJSON(STORE_MISTAKES, []);
        refreshSidebarBadges();
        render();
      }
    };

    render();
  }

  /* ------------------------------------------------------------------
     Bootstrap on DOMContentLoaded
  ------------------------------------------------------------------ */
  document.addEventListener("DOMContentLoaded", function () {
    initChrome();
    const mode = document.body.getAttribute("data-page-mode");
    if (mode === "lesson" && window.TB_PAGE_DATA) {
      initLessonPage(window.TB_PAGE_DATA);
    } else if (mode === "exam" && window.TB_PAGE_DATA) {
      initQuizEngine(window.TB_PAGE_DATA, true);
    } else if (mode === "home") {
      initHomePage();
    } else if (mode === "mistake_book") {
      initMistakeBookPage();
    }
  });
})();
