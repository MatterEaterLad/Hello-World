function uid() {
  const key = "brt_player_id";
  let v = localStorage.getItem(key);
  if (!v) {
    v = Math.random().toString(16).slice(2) + Date.now().toString(16);
    localStorage.setItem(key, v);
  }
  return v;
}

function status(msg) {
  const el = document.getElementById("status");
  if (el) el.textContent = msg;
  console.log("[STATUS]", msg);
}
console.log("app.js loaded");

const playerId = uid();
let roomId = "";
let ws = null;
let state = null;

const $ = (id) => document.getElementById(id);

function escapeHtml(str) {
  return (str || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function formatText(str) {
  const safe = escapeHtml(str);
  return safe.replaceAll(/\*\*(.+?)\*\*/g, "<b>$1</b>").replaceAll("\n", "<br/>");
}

function setVisible(el, on) {
  if (!el) return;
  el.classList.toggle("hidden", !on);
}

function currentInviteLink() {
  if (!roomId) return "";
  return `${location.origin}/r/${roomId}`;
}

async function api(path, body) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  const text = await res.text();
  try {
    return JSON.parse(text);
  } catch {
    return { ok: false, error: text || `HTTP ${res.status}` };
  }
}

async function getJson(path) {
  const res = await fetch(path);
  const text = await res.text();
  try {
    return JSON.parse(text);
  } catch {
    return {};
  }
}

function setConn(online) {
  const cs = $("connStatus");
  if (!cs) return;
  cs.textContent = online ? "online" : "offline";
  cs.classList.toggle("online", online);
  cs.classList.toggle("offline", !online);
}

function render(s) {
  state = s;

  if ($("roomId")) $("roomId").textContent = s.room_id || "(none)";
  if ($("location")) $("location").textContent = s.location || "(unknown)";

  // Room banner (optional)
  setVisible($("roomBanner"), !!s.room_id);
  if ($("roomCode")) $("roomCode").textContent = s.room_id || "";
  if ($("roomHint")) $("roomHint").textContent = s.room_id
    ? `Invite friends with: ${currentInviteLink()}`
    : "";
const inboxEl = $("whisperInbox");
if (inboxEl) {
  const wsBox = (s.whispers && s.whispers[playerId]) || [];
  inboxEl.innerHTML = wsBox.length
    ? wsBox.map(m => `• <b>${escapeHtml(m.who)}:</b> ${escapeHtml(m.text)}`).join("<br/>")
    : "(no whispers)";
}
  // Players panel (optional)
  const players = s.players || {};
  const names = Object.values(players).map(p => p.name).filter(Boolean);
  setVisible($("playersPanel"), names.length > 0);
  if ($("playersList")) $("playersList").innerHTML = names.map(n => `• ${escapeHtml(n)}`).join("<br/>");

  const me = s.players && s.players[playerId];
  const hasCharacter = !!(me && me.sheet && me.sheet.archetype);

  setVisible($("builder"), !hasCharacter);

  // Sheet rendering
  const sheetWrap = $("sheet");
  const sheetEmpty = $("sheetEmpty");

  if (!me || !me.sheet || !me.sheet.archetype) {
    if (sheetWrap) sheetWrap.classList.add("hidden");
    if (sheetEmpty) sheetEmpty.classList.remove("hidden");
  } else {
    if (sheetWrap) sheetWrap.classList.remove("hidden");
    if (sheetEmpty) sheetEmpty.classList.add("hidden");

    if ($("s_name")) $("s_name").textContent = me.name || "";
    if ($("s_arch")) $("s_arch").textContent = (me.sheet.archetype || "").toUpperCase();

    if ($("s_hp")) $("s_hp").textContent = `${me.sheet.hp}/${me.sheet.hp_max}`;
    if ($("s_str")) $("s_str").textContent = `${me.sheet.str}`;
    if ($("s_clever")) $("s_clever").textContent = `${me.sheet.clever}`;
    if ($("s_luck")) $("s_luck").textContent = `${me.sheet.luck}`;

    const inv = me.inventory || [];
    if ($("s_inv")) $("s_inv").innerHTML = inv.length ? inv.map(i => `• ${escapeHtml(i)}`).join("<br/>") : "(empty)";

    if ($("s_rumor")) $("s_rumor").textContent = me.sheet.rumor || "(none)";

    const vice = me.sheet.vice || "";
    const fear = me.sheet.fear || "";
    const promise = me.sheet.promise || "";
    const parts = [];
    if (vice) parts.push(`Vice: ${vice}`);
    if (fear) parts.push(`Fear: ${fear}`);
    if (promise) parts.push(`Promise: ${promise}`);
    if ($("s_oaths")) $("s_oaths").innerHTML = parts.length ? parts.map(p => `• ${escapeHtml(p)}`).join("<br/>") : "(none)";
  }

  // Log
  const log = $("log");
  if (!log) return;

  log.innerHTML = "";
  for (const m of s.messages || []) {
    const div = document.createElement("div");
    div.className = `msg ${m.kind}`;
    div.innerHTML = `<span class="who">${escapeHtml(m.who)}:</span> <span class="text">${formatText(m.text)}</span>`;
    log.appendChild(div);
  }
  log.scrollTop = log.scrollHeight;
}

function connect(rid) {
  if (ws) ws.close();
  roomId = rid;

  const proto = location.protocol === "https:" ? "wss" : "ws";
  ws = new WebSocket(`${proto}://${location.host}/ws/${roomId}`);

  ws.onopen = () => setConn(true);
  ws.onclose = () => setConn(false);

  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.type === "state") render(msg.state);
  };
}

async function joinRoom(rid) {
  const name = (($("name") && $("name").value) || "Guest").trim();
  connect(rid);
  const res = await api(`/api/rooms/${rid}/join`, { player_id: playerId, name });
  if (res && res.error) status("Join error: " + res.error);
}

async function loadBuilderOptions() {
  const viceSel = $("b_vice");
  const fearSel = $("b_fear");
  const promSel = $("b_promise");
  if (!viceSel || !fearSel || !promSel) return;

  const meta = await getJson("/api/meta/character_options");
  const vices = meta.vices || [];
  const fears = meta.fears || [];
  const promises = meta.promises || [];

  viceSel.innerHTML = vices.map(v => `<option value="${escapeHtml(v)}">${escapeHtml(v)}</option>`).join("");
  fearSel.innerHTML = fears.map(v => `<option value="${escapeHtml(v)}">${escapeHtml(v)}</option>`).join("");
  promSel.innerHTML = promises.map(v => `<option value="${escapeHtml(v)}">${escapeHtml(v)}</option>`).join("");
}

function wireUI() {
  const createBtn = $("createRoom");
  if (createBtn) {
    createBtn.onclick = async () => {
      try {
        status("Creating room…");
        const r = await api("/api/rooms", {});
        const rid = r.room_id;
        if (!rid) return alert(r.error || "Failed to create room");
const wBtn = $("whisperSend");
if (wBtn) {
  wBtn.onclick = async () => {
    if (!roomId) return alert("Join a room first");
    const to = (($("whisperTo") && $("whisperTo").value) || "").trim();
    const text = (($("whisperText") && $("whisperText").value) || "").trim();
    if (!to || !text) return alert("Whisper needs a player name + message");
    if ($("whisperText")) $("whisperText").value = "";
    await api(`/api/rooms/${roomId}/whisper`, {
      from_player_id: playerId,
      to_player_name: to,
      text
    });
  };
}
        if ($("joinRoomId")) $("joinRoomId").value = rid;
        history.replaceState({}, "", `/r/${rid}`);

        status("Room created: " + rid);
        await joinRoom(rid);
        status("Joined room: " + rid);
      } catch (e) {
        console.error(e);
        alert("Create crashed. Check console.");
      }
    };
  }

  const joinBtn = $("joinRoom");
  if (joinBtn) {
    joinBtn.onclick = async () => {
      try {
        const rid = (($("joinRoomId") && $("joinRoomId").value) || "").trim();
        if (!rid) return alert("Enter a room id");
        status("Joining room… " + rid);
        history.replaceState({}, "", `/r/${rid}`);
        await joinRoom(rid);
        status("Joined room: " + rid);
      } catch (e) {
        console.error(e);
        alert("Join crashed. Check console.");
      }
    };
  }

  const sendBtn = $("send");
  if (sendBtn) {
    sendBtn.onclick = async () => {
      if (!roomId) return alert("Create or join a room first");
      const chat = $("chat");
      const text = (chat && chat.value || "").trim();
      if (!text) return;
      if (chat) chat.value = "";
      await api(`/api/rooms/${roomId}/say`, { player_id: playerId, text });
    };
  }

  const resolveBtn = $("resolve");
  if (resolveBtn) {
    resolveBtn.onclick = async () => {
      if (!roomId) return alert("Create or join a room first");
      const chat = $("chat");
      const text = (chat && chat.value || "").trim();
      if (!text) return alert("Type what you want the DM to resolve, then click DM Resolve");
      if (chat) chat.value = "";
      await api(`/api/rooms/${roomId}/dm`, { player_id: playerId, text });
    };
  }

  const buildBtn = $("buildChar");
  if (buildBtn) {
    buildBtn.onclick = async () => {
      if (!roomId) return alert("Join a room first");

      const payload = {
        player_id: playerId,
        name: (($("b_name") && $("b_name").value) || ($("name") && $("name").value) || "Guest").trim(),
        concept: (($("b_concept") && $("b_concept").value) || "").trim(),
        vice: ($("b_vice") && $("b_vice").value) || "",
        fear: ($("b_fear") && $("b_fear").value) || "",
        promise: ($("b_promise") && $("b_promise").value) || "",
      };

      const res = await api(`/api/rooms/${roomId}/character`, payload);
      if (!res.ok) return alert(res.error || "Failed to build character");

      const out = $("buildResult");
      if (out && res.character) {
        const sheet = res.character.sheet;
        const item = (res.character.inventory && res.character.inventory[0]) || "";
        out.innerHTML =
          `Built <b>${escapeHtml(res.character.name)}</b> — <b>${escapeHtml(sheet.archetype.toUpperCase())}</b> | ` +
          `HP ${sheet.hp}/${sheet.hp_max} | STR ${sheet.str} | CLEVER ${sheet.clever} | LUCK ${sheet.luck}<br/>` +
          `Rumor: ${escapeHtml(sheet.rumor)}<br/>Starting Item: ${escapeHtml(item)}`;
      }
    };
  }
}

(function boot() {
  setConn(false);
  wireUI();
  loadBuilderOptions();

  const ridFromTemplate = (window.__ROOM_ID__ || "").trim();
  if (ridFromTemplate) {
    if ($("joinRoomId")) $("joinRoomId").value = ridFromTemplate;
    joinRoom(ridFromTemplate);
    return;
  }

  const parts = location.pathname.split("/").filter(Boolean);
  if (parts[0] === "r" && parts[1]) {
    if ($("joinRoomId")) $("joinRoomId").value = parts[1];
    joinRoom(parts[1]);
  }
})();