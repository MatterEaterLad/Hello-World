function uid() {
  const key = "brt_player_id";
  let v = localStorage.getItem(key);
  if (!v) {
    v = Math.random().toString(16).slice(2) + Date.now().toString(16);
    localStorage.setItem(key, v);
  }
  return v;
}

const playerId = uid();
let roomId = "";
let ws = null;
let state = null;

const $ = (id) => document.getElementById(id);

function status(msg) {
  const el = $("status");
  if (el) el.textContent = msg;
  console.log("[STATUS]", msg);
}

function escapeHtml(str) {
  return String(str || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function formatText(str) {
  const safe = escapeHtml(str || "");
  return safe.replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/\n/g, "<br/>");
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
  try {
    const res = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body || {}),
    });

    const text = await res.text();

    let data = {};
    try {
      data = text ? JSON.parse(text) : {};
    } catch {
      data = { error: text || `HTTP ${res.status}` };
    }

    if (!res.ok) {
      return { ok: false, error: data.error || `HTTP ${res.status}`, ...data };
    }

    return data;
  } catch (err) {
    return { ok: false, error: err.message || "Network error" };
  }
}

async function getJson(path) {
  try {
    const res = await fetch(path);
    const text = await res.text();
    return text ? JSON.parse(text) : {};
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

function getPlayers(s) {
  return s?.players || {};
}

function getMe(s) {
  return getPlayers(s)[playerId] || null;
}

function itemLabel(item) {
  if (typeof item === "string") return item;
  if (item && typeof item === "object") {
    const rarity = item.rarity ? `[${item.rarity}] ` : "";
    return `${rarity}${item.name || "Unknown Item"}`;
  }
  return "Unknown Item";
}

function itemTypeOf(item) {
  if (item && typeof item === "object" && item.type) {
    return String(item.type).toLowerCase();
  }

  const lower = String(itemLabel(item)).toLowerCase();

  if (
    lower.includes("dagger") ||
    lower.includes("blade") ||
    lower.includes("sword") ||
    lower.includes("club") ||
    lower.includes("knuckles") ||
    lower.includes("staff") ||
    lower.includes("bow") ||
    lower.includes("axe") ||
    lower.includes("wand")
  ) {
    return "weapon";
  }

  if (
    lower.includes("cloak") ||
    lower.includes("coat") ||
    lower.includes("hood") ||
    lower.includes("gloves") ||
    lower.includes("armor") ||
    lower.includes("mail") ||
    lower.includes("helm") ||
    lower.includes("shield") ||
    lower.includes("robes") ||
    lower.includes("wrap")
  ) {
    return "armor";
  }

  if (
    lower.includes("potion") ||
    lower.includes("draft") ||
    lower.includes("ration") ||
    lower.includes("vial") ||
    lower.includes("elixir") ||
    lower.includes("powder")
  ) {
    return "consumable";
  }

  return "item";
}

function renderHeader(s) {
  if ($("roomId")) $("roomId").textContent = s.room_id || "(none)";
  if ($("location")) $("location").textContent = s.location || "(unknown)";

  setVisible($("roomBanner"), !!s.room_id);
  if ($("roomCode")) $("roomCode").textContent = s.room_id || "";
  if ($("roomHint")) {
    $("roomHint").textContent = s.room_id
      ? `Invite friends with: ${currentInviteLink()}`
      : "";
  }
}

function renderPlayersPanel(s) {
  const players = getPlayers(s);
  const names = Object.values(players).map((p) => p.name).filter(Boolean);

  setVisible($("playersPanel"), names.length > 0);

  if ($("playersList")) {
    $("playersList").innerHTML = names.length
      ? names.map((n) => `• ${escapeHtml(n)}`).join("<br/>")
      : "";
  }
}

function renderBuilder(me) {
  const hasCharacter = !!(me && me.sheet && me.sheet.archetype);
  setVisible($("builder"), !hasCharacter);
}

function renderQuickSheet(me) {
  const sheetWrap = $("sheet");
  const sheetEmpty = $("sheetEmpty");

  if (!me || !me.sheet || !me.sheet.archetype) {
    if (sheetWrap) sheetWrap.classList.add("hidden");
    if (sheetEmpty) sheetEmpty.classList.remove("hidden");
    return;
  }

  if (sheetWrap) sheetWrap.classList.remove("hidden");
  if (sheetEmpty) sheetEmpty.classList.add("hidden");

  const sheet = me.sheet || {};
  const inv = me.inventory || [];

  if ($("s_name")) $("s_name").textContent = me.name || "";
  if ($("s_arch")) $("s_arch").textContent = (sheet.archetype || "").toUpperCase();
  if ($("s_hp")) $("s_hp").textContent = `${sheet.hp ?? 0}/${sheet.hp_max ?? 0}`;
  if ($("s_str")) $("s_str").textContent = `${sheet.str ?? 0}`;
  if ($("s_clever")) $("s_clever").textContent = `${sheet.clever ?? 0}`;
  if ($("s_luck")) $("s_luck").textContent = `${sheet.luck ?? 0}`;
  if ($("s_inv")) {
    $("s_inv").innerHTML = inv.length
      ? inv.map((i) => `• ${escapeHtml(itemLabel(i))}`).join("<br/>")
      : "(empty)";
  }
  if ($("s_rumor")) $("s_rumor").textContent = sheet.rumor || "(none)";

  const parts = [];
  if (sheet.vice) parts.push(`Vice: ${sheet.vice}`);
  if (sheet.fear) parts.push(`Fear: ${sheet.fear}`);
  if (sheet.promise) parts.push(`Promise: ${sheet.promise}`);

  if ($("s_oaths")) {
    $("s_oaths").innerHTML = parts.length
      ? parts.map((p) => `• ${escapeHtml(p)}`).join("<br/>")
      : "(none)";
  }
}

function renderCharacterTab(me) {
  const charEmpty = $("characterEmpty");
  const charFull = $("characterFull");

  if (!me || !me.sheet || !me.sheet.archetype) {
    if (charEmpty) charEmpty.classList.remove("hidden");
    if (charFull) charFull.classList.add("hidden");
    return;
  }

  if (charEmpty) charEmpty.classList.add("hidden");
  if (charFull) charFull.classList.remove("hidden");

  const sheet = me.sheet || {};

  if ($("c_name")) $("c_name").textContent = me.name || "";
  if ($("c_arch")) $("c_arch").textContent = (sheet.archetype || "").toUpperCase();
  if ($("c_hp")) $("c_hp").textContent = `${sheet.hp ?? 0}/${sheet.hp_max ?? 0}`;
  if ($("c_str")) $("c_str").textContent = `${sheet.str ?? 0}`;
  if ($("c_clever")) $("c_clever").textContent = `${sheet.clever ?? 0}`;
  if ($("c_luck")) $("c_luck").textContent = `${sheet.luck ?? 0}`;
  if ($("c_concept")) $("c_concept").textContent = sheet.concept || "(none)";
  if ($("c_appearance")) $("c_appearance").textContent = sheet.appearance || "(none)";
  if ($("c_rumor")) $("c_rumor").textContent = sheet.rumor || "(none)";
  if ($("c_portraitPrompt")) $("c_portraitPrompt").textContent = me.portrait_prompt || "(not generated yet)";

  const portraitWrap = $("c_portraitWrap");
  const portraitImg = $("c_portrait");

  if (me.portrait_url) {
    if (portraitImg) portraitImg.src = me.portrait_url;
    if (portraitWrap) portraitWrap.classList.remove("hidden");
  } else {
    if (portraitWrap) portraitWrap.classList.add("hidden");
  }
}

function renderInventory(me) {
  const weaponsEl = $("invWeapons");
  const armorEl = $("invArmor");
  const consumablesEl = $("invConsumables");
  const itemsEl = $("invItems");

  if (!me) {
    if (weaponsEl) weaponsEl.textContent = "(none)";
    if (armorEl) armorEl.textContent = "(none)";
    if (consumablesEl) consumablesEl.textContent = "(none)";
    if (itemsEl) itemsEl.textContent = "(none)";
    return;
  }

  const inv = me.inventory || [];
  const weapons = [];
  const armor = [];
  const consumables = [];
  const items = [];

  inv.forEach((item) => {
    const type = itemTypeOf(item);
    if (type === "weapon") weapons.push(item);
    else if (type === "armor") armor.push(item);
    else if (type === "consumable") consumables.push(item);
    else items.push(item);
  });

  if (weaponsEl) {
    weaponsEl.innerHTML = weapons.length
      ? weapons.map((i) => `• ${escapeHtml(itemLabel(i))}`).join("<br/>")
      : "(none)";
  }

  if (armorEl) {
    armorEl.innerHTML = armor.length
      ? armor.map((i) => `• ${escapeHtml(itemLabel(i))}`).join("<br/>")
      : "(none)";
  }

  if (consumablesEl) {
    consumablesEl.innerHTML = consumables.length
      ? consumables.map((i) => `• ${escapeHtml(itemLabel(i))}`).join("<br/>")
      : "(none)";
  }

  if (itemsEl) {
    itemsEl.innerHTML = items.length
      ? items.map((i) => `• ${escapeHtml(itemLabel(i))}`).join("<br/>")
      : "(none)";
  }
}

function renderSpells(me) {
  const spellsEmpty = $("spellsEmpty");
  const spellsList = $("spellsList");
  const spells = me?.spells || [];

  if (!spells.length) {
    if (spellsEmpty) spellsEmpty.classList.remove("hidden");
    if (spellsList) {
      spellsList.classList.add("hidden");
      spellsList.innerHTML = "";
    }
    return;
  }

  if (spellsEmpty) spellsEmpty.classList.add("hidden");
  if (spellsList) {
    spellsList.classList.remove("hidden");
    spellsList.innerHTML = spells
      .map((spell) => {
        if (typeof spell === "string") {
          return `• ${escapeHtml(spell)}`;
        }
        const name = spell?.name || "Unknown Spell";
        const level = spell?.level != null ? ` (Lv ${spell.level})` : "";
        const school = spell?.school ? ` — ${spell.school}` : "";
        return `• ${escapeHtml(name + level + school)}`;
      })
      .join("<br/>");
  }
}

function renderJournal(me) {
  const journal = me?.journal || {};
  const rumors = journal.rumors || [];
  const mainQuests = journal.main_quests || [];
  const sideQuests = journal.side_quests || [];
  const completedQuests = journal.completed_quests || [];
  const importantPeople = journal.important_people || [];

  if ($("journalRumors")) {
    $("journalRumors").innerHTML = rumors.length
      ? rumors.map((r) => `• ${escapeHtml(typeof r === "string" ? r : r.text || "Rumor")}`).join("<br/>")
      : "• No rumors yet.";
  }

  if ($("journalMainQuests")) {
    $("journalMainQuests").innerHTML = mainQuests.length
      ? mainQuests.map((q) => `• ${escapeHtml(typeof q === "string" ? q : q.title || "Main Quest")}`).join("<br/>")
      : "• No main quests yet.";
  }

  if ($("journalSideQuests")) {
    $("journalSideQuests").innerHTML = sideQuests.length
      ? sideQuests.map((q) => `• ${escapeHtml(typeof q === "string" ? q : q.title || "Side Quest")}`).join("<br/>")
      : "• No side quests yet.";
  }

  if ($("journalCompletedQuests")) {
    $("journalCompletedQuests").innerHTML = completedQuests.length
      ? completedQuests.map((q) => `• ${escapeHtml(typeof q === "string" ? q : q.title || "Completed Quest")}`).join("<br/>")
      : "• No completed quests yet.";
  }

  if ($("journalPeople")) {
    $("journalPeople").innerHTML = importantPeople.length
      ? importantPeople.map((p) => {
          if (typeof p === "string") return `• ${escapeHtml(p)}`;
          const name = p.name || "Unknown";
          const role = p.role ? ` — ${p.role}` : "";
          return `• ${escapeHtml(name + role)}`;
        }).join("<br/>")
      : "• No important people recorded yet.";
  }

  const notesEl = $("playerNotes");
  if (notesEl && document.activeElement !== notesEl) {
    notesEl.value = journal.notes || "";
  }
}

function renderMap(s, me) {
  const mapData = me?.map || {};
  const current = mapData.current_location || s.location || "Barrel Rider Tavern";
  const discovered = mapData.discovered_locations || [current];

  if ($("mapCurrentLocation")) {
    $("mapCurrentLocation").textContent = current;
  }

  if ($("mapDiscovered")) {
    $("mapDiscovered").innerHTML = discovered.length
      ? discovered.map((loc) => `• ${escapeHtml(loc)}`).join("<br/>")
      : "• Nothing discovered yet.";
  }
}

function renderPendingRoll(s) {
  const pending = s.pending_roll;
  const rollBtn = $("rollBtn");
  if (!rollBtn) return;

  const mine = pending && pending.player_id === playerId;
  setVisible(rollBtn, !!mine);

  if (mine) {
    const stat = pending.stat || "stat";
    const dc = pending.dc ?? "?";
    rollBtn.textContent = `ROLL (${String(stat).toUpperCase()} DC ${dc})`;
  } else {
    rollBtn.textContent = "ROLL";
  }
}

function renderWhispers(s) {
  const inboxEl = $("whisperInbox");
  if (!inboxEl) return;

  const wsBox = (s.whispers && s.whispers[playerId]) || [];
  inboxEl.innerHTML = wsBox.length
    ? wsBox.map((m) => `• <b>${escapeHtml(m.who)}:</b> ${escapeHtml(m.text)}`).join("<br/>")
    : "(no whispers)";
}

function renderParty(s) {
  const partyEl = $("partyList");
  if (!partyEl) return;

  const players = getPlayers(s);
  const lines = Object.entries(players).map(([pid, p]) => {
    const sheet = p.sheet || {};
    const hp = sheet.hp != null && sheet.hp_max != null ? `${sheet.hp}/${sheet.hp_max}` : "—";
    const arch = sheet.archetype ? sheet.archetype.toUpperCase() : "UNBUILT";
    const meTag = pid === playerId ? " (you)" : "";
    return `• ${escapeHtml(p.name || "Guest")}${meTag} — ${escapeHtml(arch)} — HP ${escapeHtml(hp)}`;
  });

  partyEl.innerHTML = lines.length ? lines.join("<br/>") : "(empty)";
}

function renderLog(s) {
  const log = $("log");
  if (!log) return;

  const shouldStick = log.scrollHeight - log.scrollTop - log.clientHeight < 40;
  log.innerHTML = "";

  for (const m of s.messages || []) {
    const div = document.createElement("div");
    div.className = `msg ${m.kind || ""}`;
    div.innerHTML = `<span class="who">${escapeHtml(m.who)}:</span> <span class="text">${formatText(m.text)}</span>`;
    log.appendChild(div);
  }

  if (shouldStick) {
    log.scrollTop = log.scrollHeight;
  }
}

function render(s) {
  state = s;
  const me = getMe(s);

  renderHeader(s);
  renderPlayersPanel(s);
  renderBuilder(me);
  renderQuickSheet(me);
  renderCharacterTab(me);
  renderInventory(me);
  renderSpells(me);
  renderJournal(me);
  renderMap(s, me);
  renderPendingRoll(s);
  renderWhispers(s);
  renderParty(s);
  renderLog(s);
}

function connect(rid) {
  if (ws) ws.close();

  roomId = rid;
  const proto = location.protocol === "https:" ? "wss" : "ws";
  ws = new WebSocket(`${proto}://${location.host}/ws/${roomId}`);

  ws.onopen = () => {
    setConn(true);
    status(`Connected to room ${roomId}`);
  };

  ws.onclose = () => {
    setConn(false);
    status("Disconnected");
  };

  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.type === "state") render(msg.state);
  };
}

async function joinRoom(rid) {
  const name = (($("name") && $("name").value) || "Guest").trim() || "Guest";
  roomId = rid;

  const res = await api(`/api/rooms/${rid}/join`, {
    player_id: playerId,
    name,
  });

  if (res && res.error) {
    status("Join error: " + res.error);
    return;
  }

  connect(rid);
}

async function loadBuilderOptions() {
  const viceSel = $("b_vice");
  const fearSel = $("b_fear");
  const promSel = $("b_promise");
  if (!viceSel || !fearSel || !promSel) return;

  const meta = await getJson("/api/meta/character_options");

  viceSel.innerHTML = (meta.vices || [])
    .map((v) => `<option value="${escapeHtml(v)}">${escapeHtml(v)}</option>`)
    .join("");

  fearSel.innerHTML = (meta.fears || [])
    .map((v) => `<option value="${escapeHtml(v)}">${escapeHtml(v)}</option>`)
    .join("");

  promSel.innerHTML = (meta.promises || [])
    .map((v) => `<option value="${escapeHtml(v)}">${escapeHtml(v)}</option>`)
    .join("");
}

function wireTabs() {
  document.querySelectorAll(".tabBtn").forEach((btn) => {
    btn.onclick = () => {
      document.querySelectorAll(".tabBtn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tabPanel").forEach((p) => p.classList.remove("active"));

      btn.classList.add("active");
      const tabId = btn.dataset.tab;
      const panel = document.getElementById(tabId);
      if (panel) panel.classList.add("active");
    };
  });

  document.querySelectorAll(".subtabBtn").forEach((btn) => {
    btn.onclick = () => {
      const parent = btn.closest(".panel");
      if (!parent) return;

      parent.querySelectorAll(".subtabBtn").forEach((b) => b.classList.remove("active"));
      parent.querySelectorAll(".subtabPanel").forEach((p) => p.classList.remove("active"));

      btn.classList.add("active");
      const panelId = btn.dataset.subtab;
      const panel = document.getElementById(panelId);
      if (panel) panel.classList.add("active");
    };
  });
}

function wireRoomControls() {
  const createBtn = $("createRoom");
  if (createBtn) {
    createBtn.onclick = async () => {
      status("Creating room...");
      const r = await api("/api/rooms", {});
      const rid = r.room_id;

      if (!rid) {
        status("Create failed.");
        alert(r.error || "Failed to create room");
        return;
      }

      if ($("joinRoomId")) $("joinRoomId").value = rid;
      history.replaceState({}, "", `/r/${rid}`);

      await joinRoom(rid);
      status("Joined room: " + rid);
    };
  }

  const joinBtn = $("joinRoom");
  if (joinBtn) {
    joinBtn.onclick = async () => {
      const rid = (($("joinRoomId") && $("joinRoomId").value) || "").trim();
      if (!rid) {
        alert("Enter a room id");
        return;
      }

      history.replaceState({}, "", `/r/${rid}`);
      await joinRoom(rid);
      status("Joined room: " + rid);
    };
  }

  const copyBtn = $("copyLink");
  if (copyBtn) {
    copyBtn.onclick = async () => {
      const link = currentInviteLink();
      if (!link) return;

      try {
        await navigator.clipboard.writeText(link);
        alert("Invite link copied!");
      } catch {
        prompt("Copy this invite link:", link);
      }
    };
  }
}

function wireChatControls() {
  const sendBtn = $("send");
  if (sendBtn) {
    sendBtn.onclick = async () => {
      if (!roomId) {
        alert("Create or join a room first");
        return;
      }

      const chat = $("chat");
      const text = ((chat && chat.value) || "").trim();
      if (!text) return;

      if (chat) chat.value = "";
      const res = await api(`/api/rooms/${roomId}/say`, {
        player_id: playerId,
        text,
      });

      if (res.error) alert(res.error);
    };
  }

  const resolveBtn = $("resolve");
  if (resolveBtn) {
    resolveBtn.onclick = async () => {
      if (!roomId) {
        alert("Create or join a room first");
        return;
      }

      const chat = $("chat");
      const text = ((chat && chat.value) || "").trim();
      if (!text) {
        alert("Type what you want the DM to resolve");
        return;
      }

      if (chat) chat.value = "";
      const res = await api(`/api/rooms/${roomId}/dm`, {
        player_id: playerId,
        text,
      });

      if (res.error) alert(res.error);
    };
  }

  const chat = $("chat");
  if (chat) {
    chat.addEventListener("keydown", async (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        const sendBtn = $("send");
        if (sendBtn) sendBtn.click();
      }
    });
  }
}

function wireRollControls() {
  const rollBtn = $("rollBtn");
  if (rollBtn) {
    rollBtn.onclick = async () => {
      if (!roomId) {
        alert("Join a room first");
        return;
      }

      const res = await api(`/api/rooms/${roomId}/roll`, {
        player_id: playerId,
      });

      if (res.error) alert(res.error);
    };
  }
}

function wireCharacterBuilder() {
  const buildBtn = $("buildChar");
  if (buildBtn) {
    buildBtn.onclick = async () => {
      if (!roomId) {
        alert("Join a room first");
        return;
      }

      const payload = {
        player_id: playerId,
        name: (($("b_name") && $("b_name").value) || ($("name") && $("name").value) || "Guest").trim(),
        archetype: (($("b_archetype") && $("b_archetype").value) || "").trim(),
        concept: (($("b_concept") && $("b_concept").value) || "").trim(),
        appearance: (($("b_appearance") && $("b_appearance").value) || "").trim(),
        vice: ($("b_vice") && $("b_vice").value) || "",
        fear: ($("b_fear") && $("b_fear").value) || "",
        promise: ($("b_promise") && $("b_promise").value) || "",
      };

      const res = await api(`/api/rooms/${roomId}/character`, payload);

      if (!res.ok) {
        alert(res.error || "Failed to build character");
        return;
      }

      if ($("buildResult")) {
        const arch = res.character?.sheet?.archetype || payload.archetype || "wanderer";
        $("buildResult").textContent = `Character created: ${payload.name || "Guest"} the ${String(arch).toUpperCase()}`;
      }
    };
  }
}

function wireWhispers() {
  const wBtn = $("whisperSend");
  if (wBtn) {
    wBtn.onclick = async () => {
      if (!roomId) {
        alert("Join a room first");
        return;
      }

      const to = (($("whisperTo") && $("whisperTo").value) || "").trim();
      const text = (($("whisperText") && $("whisperText").value) || "").trim();

      if (!to || !text) {
        alert("Whisper needs a player name + message");
        return;
      }

      if ($("whisperText")) $("whisperText").value = "";

      const res = await api(`/api/rooms/${roomId}/whisper`, {
        from_player_id: playerId,
        to_player_name: to,
        text,
      });

      if (res.error) alert(res.error);
    };
  }
}

function wireUI() {
  wireTabs();
  wireRoomControls();
  wireChatControls();
  wireRollControls();
  wireCharacterBuilder();
  wireWhispers();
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