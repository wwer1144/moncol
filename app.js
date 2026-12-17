(() => {
  "use strict";

  const CFG = window.MONCOL_CONFIG || {};
  const LS_PREFIX = "moncol-progress-v1";
  const SAVE_DELAY = 700;
  
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => Array.from(document.querySelectorAll(s));

  let data = { api: "", list: [], extra: [], elites: [] };
  let all = [];              // 화면에 쓰는 전체 몬스터
  const byId = new Map();
  let state = emptyState();
  let mode = "local";        // local: Firebase 미설정 · guest: 로그인 안 함(보기 전용) · user: 로그인
  let user = null;
  let db = null;
  let auth = null;
  let saveTimer = null;
  let localOnly = false;     // 로그인했지만 저장소 연결 실패 → 이 기기에만 저장 중
  const filter = { cat: "all", region: "", undone: false, q: "" };
  let tab = "dex";
  let guide = { common: [], tips: {} };   // data/tips.json
  const HIDE_KEY = "moncol-hide-done";
  try { filter.undone = localStorage.getItem(HIDE_KEY) === "1"; } catch {}

  // ── helpers ────────────────────────────────────────────────
  function emptyState() { return { done: new Set(), custom: [] }; }
  function esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }
  function newId() { return "c" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6); }
  function canEdit() { return mode === "local" || mode === "user"; }
  function lsKey(uid) { return uid ? `${LS_PREFIX}:${uid}` : LS_PREFIX; }

  function normalize(j) {
    const done = Array.isArray(j?.done) ? j.done.filter((x) => typeof x === "string") : [];
    const custom = Array.isArray(j?.custom)
      ? j.custom
          .filter((c) => c && typeof c.name === "string" && c.name.trim())
          .map((c) => ({
            id: String(c.id || newId()),
            name: c.name.trim(),
            cat: String(c.cat || "기타"),
            note: String(c.note || ""),
          }))
      : [];
    return { done: new Set(done), custom };
  }
  function serialize() {
    return { exportedAt: new Date().toISOString(), done: [...state.done], custom: state.custom };
  }

  function loadLocal(uid) {
    try {
      const raw = localStorage.getItem(lsKey(uid));
      return raw ? normalize(JSON.parse(raw)) : null;
    } catch { return null; }
  }
  function saveLocal() {
    try { localStorage.setItem(lsKey(user?.id), JSON.stringify(serialize())); } catch {}
  }

  function setStatus(text, kind = "") {
    const el = $("#saveStatus");
    el.textContent = text;
    el.className = "save-status" + (kind ? " " + kind : "");
  }

  // ── remote (Firestore) ─────────────────────────────────────
  const docRef = (uid) => db.collection("progress").doc(uid);
  async function fetchRemote(uid) {
    // 캐시가 아니라 서버 기록을 읽음 (오프라인이면 실패 → 이 기기 기록 사용)
    const snap = await docRef(uid).get({ source: "server" });
    return snap.exists ? snap.data() : null;
  }
  async function pushRemote() {
    await docRef(user.id).set({
      done: [...state.done],
      custom: state.custom,
      updatedAt: firebase.firestore.FieldValue.serverTimestamp(),
    });
  }

  async function flushSave() {
    clearTimeout(saveTimer);
    saveTimer = null;
    if (mode !== "user") return;
    setStatus("저장 중…");
    try {
      await pushRemote();
      localOnly = false;
      setStatus("저장됨", "ok");
    } catch (e) {
      console.error(e);
      localOnly = true;
      setStatus("저장 실패 — 이 기기에 임시 저장됨", "err");
    }
    renderBanner();
  }

  function scheduleSave() {
    saveLocal();
    if (mode === "local") { setStatus("이 기기에 저장됨", "warn"); return; }
    if (mode !== "user") return;
    setStatus("저장 대기…");
    clearTimeout(saveTimer);
    saveTimer = setTimeout(flushSave, SAVE_DELAY);
  }

  // 탭을 닫거나 숨길 때 대기 중인 저장 바로 실행
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden" && saveTimer) flushSave();
    else if (document.visibilityState === "visible") refresh();
  });

  async function refresh() {
    if (mode !== "user" || saveTimer || localOnly) return;
    const uid = user.id, before = JSON.stringify([[...state.done], state.custom]);
    try {
      const row = await fetchRemote(uid);
      // 읽는 사이에 체크했거나 로그아웃했으면 버림
      if (!row || mode !== "user" || user.id !== uid || saveTimer) return;
      if (JSON.stringify([[...state.done], state.custom]) !== before) return;
      state = normalize(row);
      saveLocal();
      render();
      setStatus("동기화됨", "ok");
    } catch (e) { console.error(e); }
  }

  async function applySession(session) {
    const uid = session?.user?.id || null;
    if (uid && mode === "user" && user?.id === uid) return;   // 같은 세션 중복 이벤트 무시
    if (!uid && mode === "guest") return;

    if (saveTimer) await flushSave();

    if (uid) {
      user = session.user;
      mode = "user";
      setStatus("불러오는 중…");
      try {
        const row = await fetchRemote(uid);
        if (row) {
          state = normalize(row);
          localOnly = false;
          saveLocal();
          setStatus("동기화됨", "ok");
        } else {
          // 첫 로그인: 이 기기에 있던 기록이 있으면 올려줌
          const l = loadLocal(uid) || loadLocal(null);
          state = l || emptyState();
          localOnly = false;
          if (l && (l.done.size || l.custom.length)) scheduleSave();
          else setStatus("새 기록", "ok");
        }
      } catch (e) {
        console.error(e);
        localOnly = true;
        state = loadLocal(uid) || emptyState();
        setStatus("저장소 연결 실패 — 이 기기 기록 사용", "err");
      }
    } else {
      user = null;
      mode = "guest";
      localOnly = false;
      state = emptyState();
      setStatus("");
    }
    render();
  }

  // ── rendering ──────────────────────────────────────────────
  const icon = (m) => m.img || (m.mob && !m.noicon ? `${data.api}/mob/${m.mob}/icon` : "");
  const countDone = (list) => list.reduce((n, m) => n + (state.done.has(m.id) ? 1 : 0), 0);
  const imgHTML = (m) => icon(m)
    ? `<img src="${esc(icon(m))}" alt="" loading="lazy" decoding="async" onerror="this.replaceWith(Object.assign(document.createElement('span'),{className:'noimg',textContent:'?'}))">`
    : `<span class="noimg">?</span>`;

  function customs() {
    return state.custom.map((c) => ({ id: c.id, name: c.name, region: "직접 추가", note: c.note, tag: c.cat, kind: "custom" }));
  }
  const kindOf = (m) => (m.kind === "elite" || m.kind === "custom" ? m.kind : m.field ? "field" : "boss");

  // 필드보스 → 보스(각각 지역별) → 엘리트 → 직접 추가
  const RANK = { field: 0, boss: 1, elite: 2, custom: 3 };
  function sections(list) {
    const secs = new Map();
    for (const m of [...list].sort((a, b) => RANK[kindOf(a)] - RANK[kindOf(b)])) {
      const k = kindOf(m);
      const region = m.region === "보스" ? "원정대·주간" : m.region || "그 밖";
      const title = k === "elite" ? "엘리트 몬스터" : k === "custom" ? "직접 추가"
        : `${k === "field" ? "필드보스" : "보스"} · ${region}`;
      if (!secs.has(title)) secs.set(title, []);
      secs.get(title).push(m);
    }
    return secs;
  }

  function tileHTML(m) {
    const done = state.done.has(m.id);
    const meta = [m.level ? `Lv.${m.level}` : "", m.star ? "★".repeat(m.star) + (m.starEst ? "(추정)" : "") : "", m.tag || ""].filter(Boolean).join(" · ");
    const where = m.spot?.[0] || m.maps?.[0] || m.note || m.how?.[0] || "";
    return `<div class="tile${done ? " done" : ""}${canEdit() ? "" : " readonly"}" data-id="${esc(m.id)}">
      <button type="button" class="pick" data-pick="${esc(m.id)}" aria-pressed="${done}" aria-label="${esc(m.name)} ${canEdit() ? "잡음 체크" : "꿀팁 보기"}">
        <span class="pic">${imgHTML(m)}</span>
        <span class="name">${esc(m.name)}</span>
        <span class="meta">${esc(meta)}</span>
        <span class="where">${esc(where)}</span>
      </button>
      ${m.gen ? `<button type="button" class="tm" data-timer="${esc(m.id)}" aria-label="${esc(m.name)} ${m.gen}분 타이머">${m.gen}분</button>` : ""}
      <button type="button" class="info" data-info="${esc(m.id)}" aria-label="${esc(m.name)} 꿀팁 보기">꿀팁</button>
      ${kindOf(m) === "custom" && canEdit() ? `<button type="button" class="del" data-del="${esc(m.id)}" aria-label="삭제">×</button>` : ""}
    </div>`;
  }

  function render() {
    all = [...data.list, ...data.extra, ...data.elites, ...customs()];
    byId.clear();
    all.forEach((m) => byId.set(m.id, m));

    const doneN = countDone(all);
    const pct = all.length ? Math.round((doneN / all.length) * 1000) / 10 : 0;
    $("#doneCount").textContent = doneN;
    $("#totalCount").textContent = all.length;
    $("#pct").textContent = pct + "%";
    $("#barFill").style.width = pct + "%";
    $(".bar").setAttribute("aria-valuenow", String(pct));
    $$(".tab").forEach((t) => t.classList.toggle("on", t.dataset.tab === tab));
    $("#viewDex").hidden = tab !== "dex";
    $("#viewGuide").hidden = tab !== "guide";

    const sel = $("#region");
    if (sel.options.length === 1) {
      for (const r of new Set([...data.list, ...data.extra].map((m) => m.region))) sel.add(new Option(r, r));
    }

    const match = (m) =>
      (filter.cat === "all" || kindOf(m) === filter.cat) &&
      (!filter.region || m.region === filter.region) &&
      (!filter.q || [m.name, m.en, m.region, m.note, m.tag, ...(m.maps || []), ...(m.spot || []), ...(m.how || [])].join(" ").toLowerCase().includes(filter.q));

    let html = "";
    const full = sections(all);
    for (const [title, list] of sections(all.filter(match))) {
      const shown = filter.undone ? list.filter((m) => !state.done.has(m.id)) : list;
      if (!shown.length) continue;
      const whole = full.get(title);
      html += `<section class="sec"><h2>${esc(title)} <span class="cnt">${countDone(whole)} / ${whole.length}</span></h2><div class="grid">${shown.map(tileHTML).join("")}</div></section>`;
    }
    $("#dex").innerHTML = html;
    $("#empty").hidden = !!html;
    $("#customForm").hidden = !canEdit() || filter.cat !== "custom";
    $("#btnImport").hidden = !canEdit();

    renderAuth();
    renderBanner();
  }

  const mapRow = (label, maps) => maps?.length
    ? `<p class="maps"><b>${label}</b> ${maps.map((n) => `<button type="button" class="copy" data-copy="${esc(n)}" title="눌러서 복사">${esc(n)}</button>`).join("")}</p>`
    : "";

  // ── 젠 타이머 (이 기기에만 저장) ───────────────────────────
  const TIMER_KEY = "moncol-timers";
  let timers = [];
  try { timers = JSON.parse(localStorage.getItem(TIMER_KEY)) || []; } catch {}
  let audio = null;
  const saveTimers = () => { try { localStorage.setItem(TIMER_KEY, JSON.stringify(timers)); } catch {} };
  function startTimer(id) {
    const m = byId.get(id);
    if (!m?.gen) return;
    try { audio = audio || new AudioContext(); audio.resume(); } catch {}
    timers = timers.filter((t) => t.id !== id);
    timers.push({ id, name: m.name, end: Date.now() + m.gen * 60000, rang: false });
    saveTimers();
    drawTimers();
  }
  function beep() {
    if (!audio) return;
    for (let i = 0; i < 3; i++) {
      const o = audio.createOscillator(), g = audio.createGain();
      o.frequency.value = 880; g.gain.value = 0.15;
      o.connect(g).connect(audio.destination);
      o.start(audio.currentTime + i * 0.35); o.stop(audio.currentTime + i * 0.35 + 0.2);
    }
  }
  function drawTimers() {
    const box = $("#timers");
    box.hidden = !timers.length;
    box.innerHTML = timers.map((t) => {
      const left = Math.max(0, Math.ceil((t.end - Date.now()) / 1000));
      const time = left ? `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}` : "젠!";
      return `<button type="button" class="chip-t${left ? "" : " ready"}" data-stop="${esc(t.id)}" title="눌러서 지우기">${esc(t.name)} <b>${time}</b> ×</button>`;
    }).join("");
  }
  setInterval(() => {
    if (!timers.length) return;
    for (const t of timers) if (!t.rang && Date.now() >= t.end) { t.rang = true; saveTimers(); beep(); }
    drawTimers();
  }, 1000);

  function tipBox(m) {
    const g = guide.tips[m.id];
    if (!g?.tips?.length) return "";
    const src = (g.sources || []).filter((x) => /^https:\/\//.test(x.url))
      .map((x) => `<a target="_blank" rel="noopener" href="${esc(x.url)}">${esc(x.title || "출처")}${x.year ? ` (${esc(x.year)})` : ""}</a>`).join("");
    return `<div class="honey"><h4>꿀팁</h4><ul>${g.tips.map((t) => `<li>${esc(t)}</li>`).join("")}</ul><p class="src">${src}</p></div>`;
  }

  function openInfo(id) {
    const m = byId.get(id);
    if (!m) return;
    const rows = [
      ["몬컬 등급", m.star ? `${m.star}성 ${"★".repeat(m.star)}${m.starEst ? " (추정)" : ""}` : ""],
      ["레벨", m.level],
      ["지역", m.region || (kindOf(m) === "elite" ? "엘리트" : "")],
      ["젠 시간", m.gen ? `${m.gen}분` : ""],
      ["메모", [m.tag, m.note].filter(Boolean).join(" · ")],
      ["영문 이름", m.en],
    ].filter((r) => r[1]);
    $("#infoBody").innerHTML =
      `<div class="pic big">${imgHTML(m)}</div><h3>${esc(m.name)}</h3>
       ${canEdit()
         ? `<button type="button" class="got${state.done.has(m.id) ? " on" : ""}" data-check="${esc(m.id)}">${state.done.has(m.id) ? "✓ 잡았음 (누르면 해제)" : "잡았어요"}</button>`
         : `<p class="got-hint">구글로 로그인하면 잡은 몬스터를 체크할 수 있어요.</p>`}
       ${tipBox(m)}
       <dl>${rows.map(([k, v]) => `<dt>${k}</dt><dd>${esc(v)}</dd>`).join("")}</dl>
       ${mapRow("등록 맵", m.spot)}${mapRow("출현 맵(게임 데이터)", m.maps)}
       ${m.gen ? `<button type="button" class="timer-btn" data-timer="${esc(m.id)}">${m.gen}분 젠 타이머 시작</button>` : ""}
       <h4>기본 공략</h4><ul>${tips(m).map((t) => `<li>${esc(t)}</li>`).join("")}</ul>
       <p class="links"><a target="_blank" rel="noopener" href="https://namu.wiki/Search?q=${encodeURIComponent(m.name.replace(/ \(.*\)$/, ""))}">나무위키 검색</a>
       <a target="_blank" rel="noopener" href="https://www.google.com/search?q=${encodeURIComponent("메이플 몬컬 " + m.name)}">구글 검색</a>
       <a target="_blank" rel="noopener" href="https://www.youtube.com/results?search_query=${encodeURIComponent("메이플 몬컬 " + m.name)}">유튜브 검색</a></p>`;
    $("#infoDlg").showModal();
  }

  function tips(m) {
    const t = [];
    if (m.note) t.push(m.note);
    (m.how || []).forEach((h) => t.push(h));
    if (kindOf(m) === "elite") (guide.common.length ? guide.common : ["채널을 바꿔 가며 사냥해 엘리트가 나오게 합니다."]).forEach((c) => t.push(c));
    if (kindOf(m) === "elite" && m.maps?.length) t.push(`${m.maps[0]}에서 일반 몬스터를 계속 잡습니다.`);
    if (kindOf(m) !== "elite") {
      const where = m.spot?.[0] || m.maps?.[0];
      if (where) t.push(`${where}에서 잡아 등록합니다.`);
      t.push("실전 모드로 잡아야 합니다. 연습 모드는 등록되지 않습니다.");
    }
    if (m.gen) t.push(`잡은 뒤 타이머를 걸어 두면 ${m.gen}분 뒤에 알려 줍니다.`);
    return t;
  }

  function renderBanner() {
    const b = $("#banner");
    let msg = "";
    if (mode === "local") msg = "이 기기에만 저장됨 — 저장소(Firebase)가 아직 연결되지 않았어요.";
    else if (mode === "user" && localOnly) msg = "이 기기에만 저장됨 — 저장소 연결에 실패했어요. 다음 체크 때 다시 시도합니다.";
    else if (mode === "guest") msg = "구글로 로그인하면 체크 기록이 폰과 컴퓨터에 같이 저장돼요.";
    b.textContent = msg;
    b.hidden = !msg;
  }

  function renderAuth() {
    const a = $("#authArea");
    const foot = $("#foot");
    if (!auth) { a.innerHTML = ""; foot.textContent = ""; return; }
    if (mode === "user") {
      a.innerHTML = `<span class="who" title="${esc(user.email)}">${esc(user.email)}</span><button id="btnLogout">로그아웃</button>`;
      foot.textContent = "";
    } else if (!a.querySelector("#btnLogin")) {
      a.innerHTML = `<button id="btnLogin" class="primary" type="button">구글로 로그인</button>`;
      foot.textContent = "";
    }
  }

  // ── actions ────────────────────────────────────────────────
  // 게임의 몬컬 등록 이펙트(Effect/BasicEff.img/monsterCollectionGet) + 효과음(Sound/UI.img/MonsterCollected)
  const collectedSound = new Audio("sfx/collected.mp3");
  collectedSound.preload = "auto";
  const FX_DELAYS = [180, 180, 180, 1620, 180, 180, 180]; // 게임 원본 프레임 시간(ms)
  const fxFrames = FX_DELAYS.map((_, i) => { const im = new Image(); im.src = `fx/${i}.png`; im.alt = ""; return im; });
  let fxTimer = 0;
  function celebrate() {
    let el = document.getElementById("collectFx");
    if (!el) {
      el = document.createElement("div");
      el.id = "collectFx";
      el.setAttribute("role", "status");
      el.innerHTML = '<span class="sr">몬스터컬렉션에 새로운 몬스터가 추가되었습니다</span>';
      el.append(...fxFrames);
      document.body.appendChild(el);
    }
    clearTimeout(fxTimer); // 연달아 눌러도 처음부터 다시
    const show = (i) => {
      fxFrames.forEach((im, n) => im.classList.toggle("on", n === i));
      el.classList.toggle("show", i >= 0);
      if (i >= 0) fxTimer = setTimeout(() => show(i + 1 < FX_DELAYS.length ? i + 1 : -1), FX_DELAYS[i]);
    };
    show(0);
    collectedSound.currentTime = 0;
    collectedSound.play().catch(() => {});
  }

  function toggle(id) {
    if (!canEdit()) return;
    if (state.done.has(id)) state.done.delete(id); else { state.done.add(id); celebrate(); }
    render();
    scheduleSave();
  }

  function removeCustom(id) {
    if (!canEdit()) return;
    const c = state.custom.find((x) => x.id === id);
    if (!c || !confirm(`'${c.name}' 카드를 삭제할까요?`)) return;
    state.custom = state.custom.filter((x) => x.id !== id);
    state.done.delete(id);
    render();
    scheduleSave();
  }

  function exportJSON() {
    const blob = new Blob([JSON.stringify(serialize(), null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    const d = new Date();
    const stamp = `${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, "0")}${String(d.getDate()).padStart(2, "0")}`;
    a.href = url;
    a.download = `progress-export-${stamp}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  async function importJSON(file) {
    if (!canEdit()) return;
    let parsed;
    try { parsed = JSON.parse(await file.text()); }
    catch { alert("JSON 파일을 읽지 못했어요."); return; }
    if (!parsed || !Array.isArray(parsed.done)) { alert("형식이 맞지 않아요. (done 배열이 필요)"); return; }
    const next = normalize(parsed);
    const known = new Set([...data.list, ...data.extra, ...data.elites, ...next.custom].map((m) => m.id));
    const unknown = [...next.done].filter((id) => !known.has(id));
    const msg = `완료 ${next.done.size}개, 직접 추가 ${next.custom.length}개를 불러옵니다.\n` +
      (unknown.length ? `(목록에 없는 id ${unknown.length}개는 그대로 보관)\n` : "") +
      `지금 기록(완료 ${state.done.size}개)을 덮어쓸까요?`;
    if (!confirm(msg)) return;
    state = next;
    render();
    scheduleSave();
  }

  // ── events ─────────────────────────────────────────────────
  function bindUI() {
    document.querySelector(".tabs").addEventListener("click", (e) => {
      const t = e.target.closest(".tab");
      if (!t) return;
      tab = t.dataset.tab;
      render();
      window.scrollTo(0, 0);
    });
    document.querySelector(".chips").addEventListener("click", (e) => {
      const btn = e.target.closest(".chip");
      if (!btn) return;
      filter.cat = btn.dataset.cat;
      $$(".chip").forEach((c) => c.classList.toggle("on", c === btn));
      render();
    });
    $("#region").addEventListener("change", (e) => { filter.region = e.target.value; render(); });
    $("#undoneOnly").addEventListener("change", (e) => {
      filter.undone = e.target.checked;
      try { localStorage.setItem(HIDE_KEY, filter.undone ? "1" : "0"); } catch {}
      render();
    });
    $("#search").addEventListener("input", (e) => { filter.q = e.target.value.trim().toLowerCase(); render(); });

    drawTimers();
    $("#timers").addEventListener("click", (e) => {
      const b = e.target.closest("[data-stop]");
      if (!b) return;
      timers = timers.filter((t) => t.id !== b.dataset.stop);
      saveTimers();
      drawTimers();
    });

    document.querySelector("main").addEventListener("click", (e) => {
      const tm = e.target.closest("[data-timer]");
      if (tm) return startTimer(tm.dataset.timer);
      const pick = e.target.closest("[data-pick]");
      if (pick) {
        const id = pick.dataset.pick;
        if (!canEdit()) return openInfo(id);
        toggle(id);
        document.querySelector(`[data-pick="${CSS.escape(id)}"]`)?.focus({ preventScroll: true });
        return;
      }
      const info = e.target.closest("[data-info]");
      if (info) return openInfo(info.dataset.info);
      const del = e.target.closest("[data-del]");
      if (del) return removeCustom(del.dataset.del);
      const ck = e.target.closest("[data-check]");
      if (ck) {
        toggle(ck.dataset.check);
        document.querySelector(`[data-check="${CSS.escape(ck.dataset.check)}"]`)?.focus({ preventScroll: true });
      }
    });
    $("#infoDlg").addEventListener("click", (e) => {
      const tm = e.target.closest("[data-timer]");
      if (tm) { startTimer(tm.dataset.timer); e.currentTarget.close(); return; }
      const c = e.target.closest("[data-copy]");
      if (c) {
        navigator.clipboard?.writeText(c.dataset.copy).then(() => c.classList.add("copied")).catch(() => {});
        return;
      }
      const ck = e.target.closest("[data-check]");
      if (ck) { toggle(ck.dataset.check); e.currentTarget.close(); return; }
      if (e.target === e.currentTarget || e.target.closest(".close")) e.currentTarget.close();
    });

    $("#customForm").addEventListener("submit", (e) => {
      e.preventDefault();
      if (!canEdit()) return;
      const name = $("#cName").value.trim();
      if (!name) return;
      state.custom.push({ id: newId(), name, cat: $("#cCat").value, note: $("#cNote").value.trim() });
      $("#cName").value = "";
      $("#cNote").value = "";
      render();
      scheduleSave();
      $("#cName").focus();
    });

    $("#btnExport").addEventListener("click", exportJSON);
    $("#btnImport").addEventListener("click", () => $("#fileImport").click());
    $("#fileImport").addEventListener("change", (e) => {
      const f = e.target.files?.[0];
      if (f) importJSON(f);
      e.target.value = "";
    });

    $("#authArea").addEventListener("click", async (e) => {
      if (e.target.id === "btnLogout") {
        if (saveTimer) await flushSave();
        await auth.signOut();
        return;
      }
      if (e.target.id !== "btnLogin") return;
      try {
        await auth.signInWithPopup(new firebase.auth.GoogleAuthProvider());
      } catch (err) {
        console.error(err);
        if (err.code === "auth/popup-closed-by-user" || err.code === "auth/cancelled-popup-request") return;
        setStatus(err.code === "auth/popup-blocked"
          ? "팝업이 막혔어요. 팝업을 허용하고 다시 눌러주세요."
          : "로그인 실패 — 카카오톡 안에서 열었다면 크롬이나 사파리로 열어주세요.", "err");
      }
    });
  }

  // ── init ───────────────────────────────────────────────────
  async function init() {
    bindUI();
    try {
      const r = await fetch("data/monsters.json", { cache: "no-cache" });
      if (!r.ok) throw new Error(r.status);
      data = await r.json();
    } catch (e) {
      console.error(e);
      setStatus("몬스터 목록(data/monsters.json)을 불러오지 못했어요", "err");
    }

    $("#undoneOnly").checked = filter.undone;
    try {
      const r = await fetch("data/tips.json", { cache: "no-cache" });
      if (r.ok) guide = await r.json();
    } catch (e) { console.error(e); }

    const fb = CFG.FIREBASE;
    if (fb?.apiKey && window.firebase?.auth && window.firebase?.firestore) {
      firebase.initializeApp(fb);
      auth = firebase.auth();
      db = firebase.firestore();
      mode = "init";
      auth.onAuthStateChanged((u) => applySession(u ? { user: { id: u.uid, email: u.email } } : null));
    } else {
      if (fb?.apiKey) console.warn("firebase 로드 실패 → 로컬 모드");
      mode = "local";
      state = loadLocal(null) || emptyState();
      render();
    }
  }

  init();
})();
