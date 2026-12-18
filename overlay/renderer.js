// Desenha o aviso e os anéis a partir do estado que vem do Python.

const statusEl = document.getElementById('status');
const statusText = document.getElementById('status-text');
const cursorRing = document.getElementById('cursor-ring');
const menuRing = document.getElementById('menu-ring');
let flashUntil = 0; // mantém o anel visível um instante depois do clique

function setProgress(svg, progress) {
  const bar = svg.querySelector('.bar');
  const r = Number(bar.getAttribute('r'));
  const length = 2 * Math.PI * r;
  bar.style.strokeDasharray = `${length}`;
  bar.style.strokeDashoffset = `${length * (1 - progress)}`;
}

function pulse(el, className, ms) {
  el.classList.add(className);
  setTimeout(() => el.classList.remove(className), ms);
}

let lastState = {};

function render(s) {
  lastState = s;
  const hideAll = Boolean(s.calibrating);
  statusEl.classList.toggle('hidden', hideAll);

  let text = s.click_enabled ? 'Clique ATIVADO' : 'Clique DESATIVADO';
  let kind = s.click_enabled ? 'on' : '';
  if (!s.face) {
    text = 'Rosto não encontrado';
    kind = 'warn';
  } else if (s.paused) {
    text = 'Pausado';
    kind = 'warn';
  }
  statusText.textContent = text;
  statusEl.classList.toggle('on', kind === 'on');
  statusEl.classList.toggle('warn', kind === 'warn');

  const showDwell = !hideAll && typeof s.dwell === 'number';
  if (s.event === 'click') {
    flashUntil = Date.now() + 250;
    // Redesenha depois do brilho, mesmo que nenhuma mensagem nova chegue.
    setTimeout(() => render({ ...lastState, event: null }), 260);
  }
  const flashing = Date.now() < flashUntil;
  cursorRing.classList.toggle('visible', showDwell || flashing);
  if (typeof s.x === 'number') {
    cursorRing.style.left = `${s.x}px`;
    cursorRing.style.top = `${s.y}px`;
  }
  if (!flashing) setProgress(cursorRing, showDwell ? s.dwell : 0);

  const showMenu = !hideAll && typeof s.menu === 'number';
  menuRing.classList.toggle('visible', showMenu);
  setProgress(menuRing, showMenu ? s.menu : 0);

  if (s.event === 'click') {
    setProgress(cursorRing, 1);
    pulse(cursorRing, 'flash', 250);
  }
  if (s.event === 'toggle') pulse(statusEl, 'pulse', 250);
}

window.feelgaze.onState(render);
