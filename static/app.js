(() => {
  const statusEl = document.getElementById('status');
  const slidersEl = document.getElementById('sliders');
  const homeBtn = document.getElementById('btn-home');
  const relaxBtn = document.getElementById('btn-relax');
  const shutdownBtn = document.getElementById('btn-shutdown');

  const joints = new Map(); // name -> { config, slider, valueEl }
  const lastSentAt = new Map();
  const pendingTimers = new Map();
  const THROTTLE_MS = 80;
  let draggingJoint = null; // junta que o usuário está arrastando no momento

  function setStatus(text, kind) {
    statusEl.textContent = text;
    statusEl.className = 'status' + (kind ? ' ' + kind : '');
  }

  async function api(path, options) {
    const res = await fetch(path, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.error || ('Erro HTTP ' + res.status));
    }
    return data;
  }

  function renderSliders(list) {
    slidersEl.innerHTML = '';
    joints.clear();
    for (const j of list) {
      const card = document.createElement('div');
      card.className = 'joint-card';
      card.innerHTML = `
        <div class="joint-header">
          <div>
            <div class="joint-name">${j.label}</div>
            <div class="joint-meta">Canal ${j.channel} home ${j.home}deg</div>
          </div>
          <div class="joint-value"><span id="val-${j.name}">${Number(j.angle).toFixed(0)}</span>deg</div>
        </div>
        <div class="slider-row">
          <span class="range-label">${j.min}</span>
          <input type="range" id="slider-${j.name}" min="${j.min}" max="${j.max}" value="${j.angle}" step="1">
          <span class="range-label max">${j.max}</span>
        </div>
      `;
      slidersEl.appendChild(card);

      const slider = card.querySelector(`#slider-${CSS.escape(j.name)}`);
      const valueEl = card.querySelector(`#val-${CSS.escape(j.name)}`);
      joints.set(j.name, { config: j, slider, valueEl });

      slider.addEventListener('input', () => onSliderInput(j.name));
      slider.addEventListener('change', () => onSliderChange(j.name));
      slider.addEventListener('mousedown', () => { draggingJoint = j.name; });
      slider.addEventListener('mouseup', () => { draggingJoint = null; });
      slider.addEventListener('mouseleave', () => { draggingJoint = null; });
      slider.addEventListener('touchstart', () => { draggingJoint = j.name; });
      slider.addEventListener('touchend', () => { draggingJoint = null; });
    }
  }

  function onSliderInput(name) {
    const entry = joints.get(name);
    if (!entry) return;
    const angle = Number(entry.slider.value);
    entry.valueEl.textContent = String(Math.round(angle));

    const now = Date.now();
    const last = lastSentAt.get(name) || 0;
    const elapsed = now - last;
    const remaining = THROTTLE_MS - elapsed;

    if (remaining <= 0) {
      sendJoint(name, angle);
    } else {
      clearTimeout(pendingTimers.get(name));
      pendingTimers.set(name, setTimeout(() => sendJoint(name, Number(entry.slider.value)), remaining));
    }
  }

  function onSliderChange(name) {
    const entry = joints.get(name);
    if (!entry) return;
    clearTimeout(pendingTimers.get(name));
    sendJoint(name, Number(entry.slider.value));
  }

  async function sendJoint(name, angle) {
    lastSentAt.set(name, Date.now());
    try {
      const data = await api('/api/joint', {
        method: 'POST',
        body: JSON.stringify({ joint: name, angle: angle }),
      });
      const entry = joints.get(name);
      if (entry) {
        entry.slider.value = data.angle;
        entry.valueEl.textContent = String(Math.round(data.angle));
      }
      setStatus('Conectado', 'ok');
    } catch (err) {
      setStatus('Erro: ' + err.message, 'error');
    }
  }

  async function pollState() {
    try {
      const data = await api('/api/state');
      for (const j of data.joints || []) {
        const entry = joints.get(j.name);
        if (entry && j.name !== draggingJoint) {
          entry.slider.value = j.angle;
          entry.valueEl.textContent = String(Math.round(j.angle));
        }
      }
      setStatus('Conectado', 'ok');
    } catch (err) {
      setStatus('Erro: ' + err.message, 'error');
    }
  }

  async function goHome() {
    homeBtn.disabled = true;
    try {
      const data = await api('/api/home', { method: 'POST' });
      for (const [name, angle] of Object.entries(data.angles || {})) {
        const entry = joints.get(name);
        if (entry) {
          entry.slider.value = angle;
          entry.valueEl.textContent = String(Math.round(angle));
        }
      }
      setStatus('Posição inicial aplicada', 'ok');
    } catch (err) {
      setStatus('Erro: ' + err.message, 'error');
    } finally {
      homeBtn.disabled = false;
    }
  }

  async function relax() {
    if (!confirm('Relaxar os servos? O braço pode cair por gravidade.')) return;
    relaxBtn.disabled = true;
    try {
      await api('/api/relax', { method: 'POST' });
      setStatus('Servos relaxados (sem sinal PWM)', 'ok');
    } catch (err) {
      setStatus('Erro: ' + err.message, 'error');
    } finally {
      relaxBtn.disabled = false;
    }
  }

  async function shutdownRobot() {
    if (!confirm('Desligar o robô? O braço irá para a posição Home e depois os servos serão relaxados (podem cair por gravidade).')) return;
    shutdownBtn.disabled = true;
    try {
      const data = await api('/api/robot/shutdown', { method: 'POST' });
      setStatus('Robô desligado com segurança', 'ok');
    } catch (err) {
      setStatus('Erro: ' + err.message, 'error');
    } finally {
      shutdownBtn.disabled = false;
    }
  }

async function init() {
    try {
      const data = await api('/api/state');
      renderSliders(data.joints || []);
      setStatus('Conectado', 'ok');
    } catch (err) {
      setStatus('Falha ao carregar estado: ' + err.message, 'error');
    }
  }

  homeBtn.addEventListener('click', goHome);
  relaxBtn.addEventListener('click', relax);
  shutdownBtn.addEventListener('click', shutdownRobot);
  init();
  setInterval(pollState, 500); // atualiza sliders a cada 500ms
})();
