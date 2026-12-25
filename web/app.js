(() => {
  'use strict';
  const byId = id => document.getElementById(id);
  const tabs = [
    ['Ana Sayfa', 'home', 'home'], ['Kumandalar', 'grid', 'library'],
    ['Cihazlar', 'pc', 'devices'], ['Ayarlar', 'settings', 'settings'],
  ];
  const modes = [
    ['Fare', 'touch', 'touchpad'], ['Klavye', 'keyboard', 'keyboard'], ['Mikrofon','mic','mic'],
    ['Medya', 'media', 'media'], ['Sistem', 'power', 'system'],
  ];
  const catalog = [
    ['Medya', 'media', 'media'], ['Sunum', 'pc', 'presentation'], ['Sistem', 'power', 'system'],
    ['VLC', 'vlc', 'vlc'], ['OBS', 'obs', 'obs'], ['Özel', 'grid', 'custom'],
  ];
  const glyphs = {
    mic: 'M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0z M5 11a7 7 0 0 0 14 0 M12 18v4 M9 22h6',
    home: 'M3 11l9-8 9 8v10h-6v-7H9v7H3z',
    grid: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
    pc: 'M2 4h20v13H2z M12 17v4 M7 21h10',
    settings: 'M4 6h16 M4 12h16 M4 18h16 M8 3v6 M16 9v6 M10 15v6',
    media: 'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0 M10 8l6 4-6 4z',
    power: 'M12 2v10 M6 5a9 9 0 1 0 12 0',
    vlc: 'M10 3h4l5 15H5z M3 21h18 M8 11h8',
    obs: 'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0 M12 12q7 1 5-6 M12 12q-4 6 3 8 M12 12q-3-7-9-2',
    touch: 'M5 2l15 11-8 1-3 8z',
    keyboard: 'M2 5h20v14H2z M6 9h1m3 0h1m3 0h1m3 0h1 M7 15h10',
    volume: 'M3 9h4l5-5v16l-5-5H3z M16 8q4 4 0 8 M19 5q7 7 0 14',
    mouse: 'M5 9a7 7 0 1 1 14 0v6a7 7 0 0 1-14 0z M5 10h14 M12 2v8',
    back: 'M20 12H4m7-7-7 7 7 7', arrow: 'm9 5 7 7-7 7',
    up: 'm5 15 7-7 7 7', down: 'm5 9 7 7 7-7',
    options: 'M4 12h1m6 0h1m6 0h1',
    gesture: 'M7 13V6q0-2 2-2t2 2v7-9q0-2 2-2t2 2v8-4q2-2 3 0v5q2-2 3 0v3q0 6-6 6h-3q-2 0-4-3l-4-6q0-2 2-1l2 2',
  };
  function icon(key) {
    return '<svg class="glyph" aria-hidden="true" viewBox="0 0 24 24"><path d="' + glyphs[key] + '"/></svg>';
  }
  function addButton(parent, title, glyph, action) {
    const btn = document.createElement('button');
    if (glyph) btn.innerHTML = icon(glyph);
    btn.append(document.createTextNode(title));
    btn.onclick = action;
    parent.append(btn);
    return btn;
  }

  const SENS_KEY = 'zremote_sensitivity';
  const TOKEN_KEY = 'zremote_token';
  const PC_KEY = 'zremote_computers';
  const touchpadArea = byId('touchpadArea');
  const dragBadge = byId('dragBadge');
  const sensitivitySlider = byId('sensitivitySlider');
  const sensitivityVal = byId('sensitivityVal');
  const params = new URLSearchParams(location.search);
  const nativeShell = params.get('uygulama') === '1';
  const deepLinks = { kontrol:'touchpad', mikrofon:'mic', medya:'media', sunum:'presentation', sistem:'system', vlc:'vlc', obs:'obs', ozel:'custom' };
  const initialMode = deepLinks[location.hash.slice(1)];
  let selectedMode = initialMode || 'touchpad';
  let token = localStorage.getItem(TOKEN_KEY) || '';
  let sensitivity = Number(localStorage.getItem(SENS_KEY)) || 1.3;
  let ws = null;
  let reconnectTimer;
  let connectTimer;
  let lastStateAt = 0;
  let retryDelay = 1000;
  let wantConnection = false;
  let paused = false;
  let allowPower = true;
  let volume = null;
  let remotes = [];
  let catalogLoading = false;
  let catalogError = false;
  let pairing = false;
  let serviceName = location.hostname;
  let installPrompt;
  const reachable = new Map();
  let computers = [];
  try {
    const stored = JSON.parse(localStorage.getItem(PC_KEY) || '[]');
    computers = stored.filter(pc => {
      const url = new URL(pc.origin);
      return ['http:', 'https:'].includes(url.protocol) && url.origin === pc.origin;
    });
  } catch { /* Eski ya da bozuk kayıtlar yeniden eşleştirilebilir. */ }
  function remember(origin, name) {
    const known = computers.find(pc => pc.origin === origin);
    if (known?.name === name) return;
    if (known) known.name = name;
    else computers.push({ origin, name });
    localStorage.setItem(PC_KEY, JSON.stringify(computers));
    renderDevices();
  }
  function renderDevices() {
    const list = byId('pcList');
    list.replaceChildren();
    list.classList.toggle('empty', !computers.length);
    if (!computers.length) {
      const title = document.createElement('strong');
      title.textContent = 'Kayıtlı bilgisayar yok';
      list.append(title, document.createTextNode('İlk bilgisayarınızı Ekle ile bağlayın.'));
      return;
    }
    for (const pc of computers) {
      const here = pc.origin === location.origin;
      const online = (here && ws?.readyState === WebSocket.OPEN) || reachable.get(pc.origin);
      const btn = document.createElement('button');
      btn.className = 'device' + (online && here ? ' current' : '');
      btn.innerHTML = '<span class="computer-icon">' + icon('pc') + '</span><span class="name"><strong></strong><small></small></span><span class="arrow">' + icon('arrow') + '</span>';
      btn.querySelector('strong').textContent = pc.name;
      const state = btn.querySelector('small');
      state.classList.toggle('online', Boolean(online));
      state.textContent = online ? '● Çevrimiçi' : reachable.has(pc.origin) ? '○ Çevrimdışı' : 'Kontrol ediliyor…';
      btn.onclick = () => here ? openControl() : location.assign(pc.origin + '/#kontrol');
      list.append(btn);
    }
  }
  async function fetchWithTimeout(url, options, milliseconds) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), milliseconds);
    try {
      const response = await fetch(url, { ...options, signal: controller.signal });
      return { response, data: response.ok ? await response.json() : null };
    } finally {
      clearTimeout(timer);
    }
  }
  async function inspect(origin) {
    try {
      const { data } = await fetchWithTimeout(origin + '/api/info', { cache: 'no-store' }, 3500);
      if (typeof data?.name !== 'string') throw Error();
      reachable.set(origin, true);
      if (origin === location.origin) {
        serviceName = data.name;
        byId('serverTitle').textContent = serviceName;
      }
      if (computers.some(pc => pc.origin === origin) || (origin === location.origin && token)) remember(origin, data.name);
    } catch {
      reachable.set(origin, false);
    }
  }
  async function probe() {
    await Promise.all(computers.map(pc => inspect(pc.origin)));
    renderDevices();
  }
  function canControl() {
    return ws?.readyState === WebSocket.OPEN && !paused;
  }
  function sendJson(data) {
    if (ws?.readyState !== WebSocket.OPEN) return;
    if (!paused || data.type === 'state' || data.action === 'up') ws.send(JSON.stringify(data));
  }
  function sendBinaryMove(opcode, x, y) {
    if (!canControl()) return;
    const buffer = new ArrayBuffer(9);
    const view = new DataView(buffer);
    view.setUint8(0, opcode);
    view.setFloat32(1, x);
    view.setFloat32(5, y);
    ws.send(buffer);
  }
  function updateControls(message) {
    if (!canControl() && live) kbInput.value = previousText = '';
    kbInput.disabled = live && !canControl();
    const online = ws?.readyState === WebSocket.OPEN;
    byId('statusDot').textContent = message || (paused ? 'Ⅱ Kontrol duraklatıldı' : online ? '● Bağlı' : '○ Bağlantı kesildi');
    byId('statusDot').classList.toggle('online', online && !paused);
    for (const btn of document.querySelectorAll('.mouse button, #mediaTools button, #micToggle, #sendTextBtn, #keyGrid button, .remote-item')) {
      btn.disabled = !canControl() || (!allowPower && btn.dataset.power === 'true');
    }
    const available = online && Number.isFinite(volume);
    byId('volume').disabled = !available || paused;
    if (available && document.activeElement !== byId('volume')) byId('volume').value = volume;
    byId('volValue').textContent = available ? '%' + volume : '—';
    byId('volume').title = available ? 'Bilgisayarın ses seviyesi' : 'Ses düzeyi alınamadı';
  }
  let recording = false;
  let pendingMic = false;
  function stopMic(message = 'Mikrofon kapalı') {
    if (pendingMic || recording) {
      window.ZMic?.postMessage('stop');
      sendJson({type:'mic_stop'});
    }
    pendingMic = recording = false;
    byId('micStatus').textContent = message;
    byId('micToggle').classList.remove('active');
    byId('modeNav').classList.remove('recording');
  }
  byId('micToggle').onclick = () => {
    if (pendingMic || recording) return stopMic();
    if (!window.ZMic) return stopMic('Mikrofon için Z-Remote 1.1 mobil uygulamasından bağlanın.');
    pendingMic = true;
    byId('micStatus').textContent = 'Bağlantı hazırlanıyor…';
    sendJson({type:'mic_start'});
  };
  window.micData = data => {
    if (!pendingMic && !recording) return;
    if (!data || !canControl()) return stopMic('Aktarım durdu. Mikrofon iznini kontrol edin.');
    if (!recording) {
      recording = true;
      pendingMic = false;
      byId('micStatus').textContent = 'Yayında · Durdurmak için dokunun';
      byId('micToggle').classList.add('active');
      byId('modeNav').classList.add('recording');
    }
    if (ws.bufferedAmount > 12000) return;
    const bytes = Uint8Array.from(atob(data), c => c.charCodeAt(0));
    const frame = new Uint8Array(bytes.length + 1);
    frame[0] = 3;
    frame.set(bytes, 1);
    ws.send(frame);
  };
  function stopSocket() {
    stopMic();
    clearTimeout(reconnectTimer);
    clearTimeout(connectTimer);
    resetGesture();
    const previous = ws;
    ws = null;
    previous?.close();
    paused = false;
    volume = null;
    updateControls();
  }
  function retryConnection() {
    updateControls('○ Bağlantı kesildi · yeniden deneniyor');
    if (!wantConnection || !token) return;
    clearTimeout(reconnectTimer);
    reconnectTimer = setTimeout(connect, retryDelay);
    retryDelay = Math.min(retryDelay * 2, 10000);
  }
  function invalidateSession() {
    stopSocket();
    token = '';
    remotes = [];
    localStorage.removeItem(TOKEN_KEY);
    if (wantConnection) showPin('Oturum geçersiz. Bilgisayardaki güncel PIN kodunu girin.');
  }
  function connect() {
    clearTimeout(reconnectTimer);
    if (!wantConnection) return;
    if (!token) { showPin(); return; }
    if (ws && ws.readyState < WebSocket.CLOSING) return;
    const scheme = location.protocol === 'https:' ? 'wss:' : 'ws:';
    const socket = new WebSocket(scheme + '//' + location.host + '/ws?token=' + encodeURIComponent(token));
    ws = socket;
    connectTimer = setTimeout(() => {
      if (ws !== socket || socket.readyState !== WebSocket.CONNECTING) return;
      stopSocket();
      retryConnection();
    }, 6000);
    updateControls('Bağlanıyor…');
    socket.onopen = () => {
      if (ws !== socket) return;
      clearTimeout(connectTimer);
      lastStateAt = performance.now();
      retryDelay = 1000;
      reachable.set(location.origin, true);
      updateControls();
      sendJson({type: 'state'});
      loadRemotes();
    };
    socket.onmessage = event => {
      if (ws !== socket) return;
      let state;
      try { state = JSON.parse(event.data); } catch { return; }
      if (state?.type === 'mic' && pendingMic) {
        if (state.error) stopMic(state.error);
        else window.ZMic.postMessage('start');
        return;
      }
      if (state?.type === 'input_error') {
        updateControls('● Bağlı · Girdi gönderilemedi');
        return;
      }
      if (state?.type !== 'state') return;
      lastStateAt = performance.now();
      if (state.paused && !paused) { resetGesture(); stopMic(); }
      paused = Boolean(state.paused);
      allowPower = state.allow_power !== false;
      volume = state.volume;
      updateControls();
    };
    socket.onclose = async event => {
      if (ws !== socket) return;
      clearTimeout(connectTimer);
      resetGesture();
      stopMic();
      ws = null;
      volume = null;
      paused = false;
      reachable.set(location.origin, false);
      if (event.code === 1008) { invalidateSession(); return; }
      if (wantConnection) {
        // WebSocket el sıkışması başarısız olursa tarayıcı HTTP durumunu gizler.
        if (event.code === 1006) loadRemotes();
        retryConnection();
      }
    };
  }
  function showPin(message = '') {
    byId('pinError').textContent = message;
    if (!byId('pinModal').open) byId('pinModal').showModal();
    byId('pinInput').focus();
  }
  async function pairWithPin(pin) {
    if (pairing) return;
    pairing = true;
    byId('pairSubmitBtn').disabled = true;
    try {
      const { response: result, data } = await fetchWithTimeout('/api/pair', {
        method: 'POST', headers: { 'Content-Type':'application/json' }, body: JSON.stringify({ pin })
      }, 6000);
      if (!result.ok) {
        showPin(result.status === 429 ? 'Çok sayıda deneme yapıldı. Bir süre sonra yeniden deneyin.' : 'PIN doğrulanamadı. Bilgisayardaki güncel kodu kontrol edin.');
        return;
      }
      if (typeof data?.token !== 'string' || !data.token) throw Error();
      stopSocket();
      token = data.token;
      localStorage.setItem(TOKEN_KEY, token);
      remember(location.origin, serviceName);
      byId('pinModal').close();
      byId('pinInput').value = '';
      openControl(selectedMode);
    } catch {
      showPin('Bilgisayara ulaşılamadı. Aynı ağa bağlı olduğunuzu kontrol edin.');
    } finally {
      pairing = false;
      byId('pairSubmitBtn').disabled = false;
    }
  }
  // --- Touchpad Hareket Motoru ---
  let activeTouches = new Map();
  let startX = 0;
  let startY = 0;
  let startTime = 0;
  let movedDist = 0;
  let lastTapTime = 0;
  let isDragging = false;
  let twoFingerStart = false;
  let twoFingerMoved = 0;

  let pendingDx = 0;
  let pendingDy = 0;
  let pendingSx = 0;
  let pendingSy = 0;
  let rafScheduled = false;

  function flushMotion() {
    rafScheduled = false;
    if (pendingDx !== 0 || pendingDy !== 0) {
      sendBinaryMove(1, pendingDx * sensitivity, pendingDy * sensitivity);
      pendingDx = 0;
      pendingDy = 0;
    }
    if (pendingSx !== 0 || pendingSy !== 0) {
      sendBinaryMove(2, pendingSx, pendingSy);
      pendingSx = 0;
      pendingSy = 0;
    }
  }

  function scheduleFlush() {
    if (!rafScheduled) {
      rafScheduled = true;
      requestAnimationFrame(flushMotion);
    }
  }

  let holdTimer;
  let heldPointer = null;
  const leftButton = document.querySelector('[data-btn=left]');
  function releaseLeft() {
    if (heldPointer === null) return;
    flushMotion();
    heldPointer = null;
    leftButton.classList.remove('held');
    dragBadge.hidden = true;
    sendJson({type:'click',button:'left',action:'up'});
  }
  leftButton.addEventListener('pointerdown', event => {
    if (!canControl() || heldPointer !== null || isDragging || event.button !== 0) return;
    clearTimeout(holdTimer);
    heldPointer = event.pointerId;
    leftButton.setPointerCapture(heldPointer);
    leftButton.classList.add('held');
    dragBadge.hidden = false;
    sendJson({type:'click',button:'left',action:'down'});
  });
  for (const type of ['pointerup','pointercancel','lostpointercapture']) {
    leftButton.addEventListener(type, event => {
      if (event.pointerId === heldPointer) releaseLeft();
    });
  }
  function beginDrag() {
    if (heldPointer !== null || !canControl() || activeTouches.size !== 1 || movedDist >= 9 || twoFingerStart) return;
    lastTapTime = 0;
    isDragging = true;
    dragBadge.hidden = false;
    sendJson({type:'click', button:'left', action:'down'});
    navigator.vibrate?.(18);
  }
  touchpadArea.addEventListener('touchstart', (e) => {
    e.preventDefault();
    for (const t of e.changedTouches) {
      activeTouches.set(t.identifier, { x: t.clientX, y: t.clientY });
    }

    if (!canControl()) { resetGesture(); return; }
    if (e.targetTouches.length === 1) {
      startTime = Date.now();
      movedDist = 0;
      twoFingerStart = false;

      clearTimeout(holdTimer);
      if (startTime - lastTapTime < 260) beginDrag();
      else holdTimer = setTimeout(beginDrag, 340);
    } else if (e.targetTouches.length === 2) {
      clearTimeout(holdTimer);
      twoFingerStart = true;
      twoFingerMoved = 0;
      if (isDragging) {
        isDragging = false;
        dragBadge.hidden = true;
        sendJson({ type: 'click', button: 'left', action: 'up' });
      }
    }
  }, { passive: false });

  touchpadArea.addEventListener('touchmove', (e) => {
    e.preventDefault();
    if (e.targetTouches.length === 1 && !twoFingerStart) {
      const t = e.targetTouches[0];
      const prev = activeTouches.get(t.identifier);
      if (prev) {
        const dx = t.clientX - prev.x;
        const dy = t.clientY - prev.y;
        movedDist += Math.hypot(dx, dy);
        pendingDx += dx;
        pendingDy += dy;
        scheduleFlush();
      }
      activeTouches.set(t.identifier, { x: t.clientX, y: t.clientY });
    } else if (e.targetTouches.length === 2) {
      let sumDx = 0;
      let sumDy = 0;
      let count = 0;
      for (const t of e.targetTouches) {
        const prev = activeTouches.get(t.identifier);
        if (prev) {
          sumDx += t.clientX - prev.x;
          sumDy += t.clientY - prev.y;
          count++;
        }
        activeTouches.set(t.identifier, { x: t.clientX, y: t.clientY });
      }
      if (count > 0) {
        const avgDx = sumDx / count;
        const avgDy = sumDy / count;
        twoFingerMoved += Math.hypot(avgDx, avgDy);
        pendingSx += avgDx;
        pendingSy += -avgDy; // Doğal kaydırma yönü
        scheduleFlush();
      }
    }
  }, { passive: false });

  touchpadArea.addEventListener('touchend', (e) => {
    e.preventDefault();
    for (const t of e.changedTouches) {
      activeTouches.delete(t.identifier);
    }

    clearTimeout(holdTimer);
    if (e.targetTouches.length === 0) {
      flushMotion();
      const elapsed = Date.now() - startTime;
      if (isDragging) {
        isDragging = false;
        dragBadge.hidden = true;
        sendJson({ type: 'click', button: 'left', action: 'up' });
      } else if (heldPointer !== null) {
        lastTapTime = 0;
      } else if (twoFingerStart && twoFingerMoved < 14 && elapsed < 260) {
        sendJson({ type: 'click', button: 'right', action: 'tap' });
        navigator.vibrate?.(15);
      } else if (!twoFingerStart && movedDist < 10 && elapsed < 340) {
        sendJson({ type: 'click', button: 'left', action: 'tap' });
        lastTapTime = Date.now();
        navigator.vibrate?.(10);
      }
      twoFingerStart = false;
    }
  }, { passive: false });

  // Fare butonları
  document.querySelectorAll('.mouse-btn').forEach((btn) => {
    btn.addEventListener('click', event => {
      if (btn === leftButton && event.detail !== 0) return;
      sendJson({ type: 'click', button: btn.dataset.btn, action: 'tap' });
      navigator.vibrate?.(12);
    });
  });

  sensitivitySlider.addEventListener('input', () => {
    sensitivity = parseFloat(sensitivitySlider.value);
    sensitivityVal.textContent = `${sensitivity.toFixed(1)}x`;
    localStorage.setItem(SENS_KEY, String(sensitivity));
  });

  for (const button of document.querySelectorAll('#mediaTools button')) {
    const {key,kind} = button.dataset;
    button.onclick = () => sendJson(key ? {type:'key',key} : {type:'library',kind});
  }

  // --- Klavye ---
  const kbInput = document.getElementById('kbInput');
  let previousText = '';
  let live = localStorage.getItem('typingMode') === 'live';
  function setTypingMode(mode) {
    live = mode === 'live';
    for (const select of document.querySelectorAll('.typingMode')) select.value = mode;
    byId('sendTextBtn').hidden = live;
    kbInput.disabled = live && !canControl();
    kbInput.placeholder = live ? 'Etkin pencereye anında yazılır' : 'Metninizi girin';
    previousText = kbInput.value = '';
    localStorage.setItem('typingMode', mode);
  }
  for (const select of document.querySelectorAll('.typingMode')) {
    select.onchange = () => setTypingMode(select.value);
  }
  setTypingMode(live ? 'live' : 'send');
  function syncText(event) {
    if (!live || !canControl() || event.isComposing) return;
    const before = Array.from(previousText), after = Array.from(kbInput.value);
    let common = 0;
    while (common < before.length && before[common] === after[common]) common++;
    for (let i = common; i < before.length; i++) sendJson({type:'key',key:'backspace'});
    if (common < after.length) sendJson({type:'text',value:after.slice(common).join('')});
    previousText = kbInput.value;
  }
  kbInput.addEventListener('input', syncText);
  kbInput.addEventListener('compositionend', syncText);
  document.getElementById('sendTextBtn').addEventListener('click', () => {
    if (live || !kbInput.value || !canControl()) return;
    sendJson({ type: 'text', value: kbInput.value });
    kbInput.value = '';
    navigator.vibrate?.(12);
  });

  document.getElementById('clearTextBtn').addEventListener('click', () => {
    previousText = kbInput.value = '';
  });


  function resetGesture() {
    releaseLeft();
    clearTimeout(holdTimer);
    if (isDragging) sendJson({ type: 'click', button: 'left', action: 'up' });
    isDragging = false;
    dragBadge.hidden = true;
    activeTouches.clear();
    pendingDx = pendingDy = pendingSx = pendingSy = 0;
    lastTapTime = 0;
    twoFingerStart = false;
  }
  touchpadArea.addEventListener('touchcancel', resetGesture);
  window.addEventListener('pagehide', resetGesture);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) { resetGesture(); stopMic(); }
    else if (wantConnection) connect();
  });

  async function loadRemotes() {
    const requestedToken = token;
    if (!requestedToken || catalogLoading) return;
    catalogLoading = true;
    catalogError = false;
    try {
      const { response: res, data } = await fetchWithTimeout('/api/remotes', {
        headers: { Authorization: 'Bearer ' + requestedToken }
      }, 5000);
      if (requestedToken !== token) return;
      if (res.status === 401) { invalidateSession(); return; }
      if (!res.ok) throw Error();
      remotes = Array.isArray(data?.remotes) ? data.remotes : [];
    } catch {
      catalogError = true;
    } finally {
      catalogLoading = false;
      renderRemotes();
    }
  }
  function renderRemotes() {
    if (byId('tab-remotes').hidden) return;
    const grid = byId('remoteGrid');
    const selector = byId('remoteSelector');
    grid.replaceChildren();
    selector.replaceChildren();
    let current = remotes.find(r => r.id === selectedMode);
    const custom = selectedMode === 'custom' || !catalog.some(item => item[2] === selectedMode);
    if (custom) {
      const customRemotes = remotes.filter(r => !catalog.some(item => item[2] === r.id && item[2] !== 'custom'));
      if (!current) current = customRemotes[0];
      for (const r of customRemotes) {
        const tab = addButton(selector, r.title, null, () => switchMode(r.id));
        tab.classList.toggle('active', current?.id === r.id);
      }
    }
    const descriptor = catalog.find(item => item[2] === selectedMode);
    byId('remoteName').textContent = current?.title || descriptor?.[0] || 'Özel kumandalar';
    if (!current) {
      const note = document.createElement('p');
      note.className = 'empty';
      note.style.gridColumn = '1 / -1';
      note.textContent = catalogError ? 'Kumandalar alınamadı. Bağlantınızı kontrol edin.' :
        catalogLoading || !canControl() ? 'Bağlantı bekleniyor…' :
        custom ? 'Kişisel kumanda bulunmuyor. Bilgisayardaki remotes klasörüne eklediğiniz JSON kumandaları burada görünür.' :
        'Bu kumanda bağlı bilgisayarda yüklü değil.';
      grid.append(note);
      if (catalogError) addButton(grid, 'Yeniden dene', null, loadRemotes);
      return;
    }
    grid.style.gridTemplateColumns = 'repeat(' + current.columns + ', minmax(0, 1fr))';
    for (const item of current.items) {
      const power = item.action.type === 'power';
      const btn = addButton(grid, item.label, null, () => {
        if (power && !confirm(item.label + ' işlemi uygulansın mı?')) return;
        sendJson({ type: 'action', action: item.action });
      });
      btn.className = 'remote-item ' + (item.variant || '');
      btn.dataset.power = String(power);
      if (item.span > 1) btn.style.gridColumn = 'span ' + Math.min(item.span, current.columns);
    }
    updateControls();
  }
  function setActive(nav, key) {
    for (const btn of nav.children) {
      const active = btn.dataset.page === key;
      btn.classList.toggle('active', active);
      if (active) btn.setAttribute('aria-current', 'page');
      else btn.removeAttribute('aria-current');
    }
  }
  function hub(page = 'home') {
    wantConnection = false;
    stopSocket();
    byId('hub').hidden = false;
    byId('control').hidden = true;
    for (const id of ['home', 'devices', 'library', 'settings']) {
      byId(id).hidden = id !== page && !(page === 'home' && ['devices', 'library'].includes(id));
    }
    setActive(byId('homeNav'), page);
    byId('libraryTitle').textContent = page === 'library' ? 'Kumandalar' : 'Hızlı Kumandalar';
    byId('seeAll').hidden = page === 'library';
    probe();
  }
  function openControl(mode = 'touchpad') {
    byId('hub').hidden = true;
    byId('control').hidden = false;
    wantConnection = true;
    switchMode(mode);
    connect();
  }
  function switchMode(mode) {
    resetGesture();
    if (live && selectedMode !== mode) previousText = kbInput.value = '';
    selectedMode = mode;
    byId('mediaTools').hidden = mode !== 'media';
    byId('volume').closest('label').hidden = mode === 'touchpad' || mode === 'keyboard';
    const panel = ['touchpad', 'keyboard', 'mic'].includes(mode) ? mode : 'remotes';
    for (const id of ['touchpad', 'keyboard', 'mic', 'remotes']) byId('tab-' + id).hidden = id !== panel;
    setActive(byId('modeNav'), mode);
    if (panel === 'remotes') renderRemotes();
    updateControls();
  }
  for (const target of document.querySelectorAll('[data-icon]')) target.innerHTML = icon(target.dataset.icon);
  for (const [name, glyph, page] of tabs) {
    addButton(byId('homeNav'), name, glyph, () => hub(page)).dataset.page = page;
  }
  for (const [name, glyph, mode] of modes) {
    addButton(byId('modeNav'), name, glyph, () => switchMode(mode)).dataset.page = mode;
  }
  for (const [name, glyph, id] of catalog) {
    addButton(byId('tiles'), name, glyph, () => openControl(id)).dataset.kind = id;
  }
  const keys = [['Esc','esc'], ['Tab','tab'], ['Sil','backspace'], ['Enter','enter'],
    ['Ctrl+C','ctrl,c'], ['Ctrl+V','ctrl,v'], ['Ctrl+Z','ctrl,z'], ['Alt+Tab','alt,tab'],
    ['←','left'], ['↑','up'], ['↓','down'], ['→','right']];
  for (const [name, key] of keys) {
    addButton(byId('keyGrid'), name, null, () => {
      if (live) previousText = kbInput.value = '';
      sendJson(key.includes(',') ? { type:'hotkey', keys:key.split(',') } : { type:'key', key });
    });
  }
  function showOptions() {
    const connected = ws?.readyState === WebSocket.OPEN;
    byId('connectionInfo').textContent = serviceName + ' · ' + location.host + (connected ? ' · Bağlı' : ' · Bağlantı kapalı');
    byId('retry').textContent = connected ? 'Yeniden bağlan' : 'Bu bilgisayara bağlan';
    byId('disconnect').hidden = !wantConnection;
    byId('middleClick').hidden = !canControl();
    byId('connectionDialog').showModal();
  }
  if (nativeShell) {
    const saved = addButton(byId('connectionDialog'), 'Kayıtlı bilgisayarlar', 'pc', () => location.assign('zremote://computers'));
    byId('connectionDialog').insertBefore(saved, byId('newConnection'));
  }
  byId('homeOptions').onclick = byId('options').onclick = showOptions;
  byId('retry').onclick = () => { byId('connectionDialog').close(); stopSocket(); openControl(selectedMode); };
  byId('disconnect').onclick = () => { byId('connectionDialog').close(); hub(); };
  byId('newConnection').onclick = () => { byId('connectionDialog').close(); byId('addDialog').showModal(); };
  byId('middleClick').onclick = () => { byId('connectionDialog').close(); sendJson({type:'click', button:'middle', action:'tap'}); };
  byId('back').onclick = () => nativeShell ? location.assign('zremote://computers') : hub();
  byId('add').onclick = () => byId('addDialog').showModal();
  byId('seeAll').onclick = () => hub('library');
  for (const btn of document.querySelectorAll('[data-close]')) btn.onclick = () => btn.closest('dialog').close();
  byId('pairHere').onclick = () => { byId('addDialog').close(); selectedMode = 'touchpad'; showPin(); };
  byId('pairOpenBtn').onclick = () => showPin();
  byId('addressForm').onsubmit = event => {
    event.preventDefault();
    const input = byId('address');
    const raw = input.value.trim();
    try {
      const url = new URL(raw.includes('://') ? raw : 'http://' + raw);
      if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password) throw Error();
      remember(url.origin, url.host);
      byId('addDialog').close();
      input.value = '';
      hub('devices');
    } catch {
      input.setCustomValidity('Geçerli bir bilgisayar adresi girin.');
      input.reportValidity();
    }
  };
  byId('address').oninput = event => event.target.setCustomValidity('');
  byId('pinForm').onsubmit = event => { event.preventDefault(); pairWithPin(byId('pinInput').value); };
  function dismissPin() {
    byId('pinModal').close();
    if (!token) hub();
  }
  byId('dismissPin').onclick = dismissPin;
  byId('pinModal').oncancel = event => { event.preventDefault(); dismissPin(); };
  byId('scrollUp').onclick = () => sendBinaryMove(2, 0, 8);
  byId('scrollDown').onclick = () => sendBinaryMove(2, 0, -8);
  byId('volume').oninput = event => { byId('volValue').textContent = '%' + event.target.value; };
  byId('volume').onchange = event => sendJson({type:'volume', value:Number(event.target.value)});
  sensitivitySlider.value = sensitivity;
  sensitivityVal.textContent = sensitivity.toFixed(1) + '×';
  window.addEventListener('beforeinstallprompt', event => {
    event.preventDefault();
    installPrompt = event;
    byId('installBtn').hidden = false;
  });
  byId('installBtn').onclick = async () => {
    if (!installPrompt) return;
    await installPrompt.prompt();
    installPrompt = null;
    byId('installBtn').hidden = true;
  };
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});
  setInterval(() => {
    if (document.hidden) return;
    if (!wantConnection) probe();
    else if (ws?.readyState === WebSocket.OPEN) {
      if (performance.now() - lastStateAt > 16000) {
        stopSocket();
        retryConnection();
      } else {
        sendJson({type:'state'});
      }
    }
  }, 4000);
  async function init() {
    const pin = params.get('pin');
    if (pin) {
      const clean = new URL(location.href);
      clean.searchParams.delete('pin');
      history.replaceState(null, '', clean);
    }
    renderDevices();
    hub(nativeShell && location.hash === '#ayarlar' ? 'settings' : 'home');
    await inspect(location.origin);
    if (pin) await pairWithPin(pin);
    else if (initialMode) openControl(initialMode);
  }
  init();
})();
