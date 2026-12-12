#pragma once

#include <pgmspace.h>

static const char INDEX_HTML[] PROGMEM = R"HTML(<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ball motor test</title>
<style>
  body { font-family: system-ui, sans-serif; margin: 0; padding: 12px; background: #111; color: #eee; }
  h1 { font-size: 1.2rem; margin: 0 0 8px; display: flex; align-items: center; gap: 8px; }
  #dot { width: 12px; height: 12px; border-radius: 50%; background: #c33; display: inline-block; }
  #dot.ok { background: #3c3; }
  #conn { font-size: .85rem; color: #aaa; font-weight: normal; }
  .global { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; align-items: center; }
  .card { background: #1d1d1d; border: 1px solid #333; border-radius: 8px; padding: 10px; margin-bottom: 10px; }
  .card h2 { font-size: 1.1rem; margin: 0 0 8px; display: flex; justify-content: space-between; }
  .card h2 small { font-weight: normal; color: #9c9; font-size: .85rem; }
  .row { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 8px; }
  label { font-size: .8rem; color: #aaa; display: flex; flex-direction: column; gap: 2px; }
  select, input { font-size: 1rem; padding: 4px; background: #222; color: #eee; border: 1px solid #444; border-radius: 4px; width: 7em; }
  button { font-size: 1rem; padding: 10px 14px; border: 0; border-radius: 6px; background: #2a5db0; color: #fff; }
  button.stop { background: #b03030; }
  .err { color: #f77; font-size: .85rem; min-height: 1em; }
</style>
</head>
<body>
<h1><span id="dot"></span>Motor test <span id="conn">connecting…</span></h1>
<div class="global">
  <button class="stop" onclick="stopAll()">STOP ALL</button>
  <button onclick="allForward()">All forward 1 rev</button>
  <label>Full steps / rev<input id="spr" type="number" value="200" min="1"></label>
</div>
<div class="card">Inputs: <b id="inputs">–</b><div id="guard" style="color:#fc6"></div></div>
<div id="motors"></div>
<script>
const PINS = [[16,'D0'],[5,'D1'],[4,'D2'],[0,'D3'],[2,'D4'],[14,'D5'],[12,'D6'],[13,'D7'],[15,'D8'],[3,'RX']];
const AXES = ['X – main','Y – weight shift','Z – side','A – side'];
const $ = id => document.getElementById(id);

function pinSelect(id) {
  return `<select id="${id}">` + PINS.map(([g,n]) => `<option value="${g}">${n} (GPIO${g})</option>`).join('') + '</select>';
}

$('motors').innerHTML = AXES.map((a, i) => `
  <div class="card">
    <h2>${a} <small id="rem${i}"></small></h2>
    <div class="row">
      <label>STEP pin${pinSelect('step'+i)}</label>
      <label>DIR pin${pinSelect('dir'+i)}</label>
      <label>Steps<input id="steps${i}" type="number" value="200" min="1"></label>
      <label>Half-period µs<input id="half${i}" type="number" value="1000" min="50" max="20000"></label>
      <label>Stop at button<input id="guard${i}" type="checkbox" ${i === 1 ? 'checked' : ''}></label>
    </div>
    <div class="row">
      <button onclick="move(${i},false)">◀ Reverse</button>
      <button onclick="move(${i},true)">Forward ▶</button>
      <button class="stop" onclick="stopAll()">Stop</button>
    </div>
    <div class="err" id="err${i}"></div>
  </div>`).join('');

async function get(url) {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), 1500);
  try { return await fetch(url, { signal: ctl.signal }); } finally { clearTimeout(t); }
}

async function move(i, fwd, steps) {
  const q = new URLSearchParams({
    m: i, fwd: fwd ? 1 : 0,
    step: $('step'+i).value, dir: $('dir'+i).value,
    steps: steps ?? $('steps'+i).value, half: $('half'+i).value,
    guard: $('guard'+i).checked ? 1 : 0,
  });
  $('err'+i).textContent = '';
  try {
    const r = await get('/api/move?' + q);
    if (!r.ok) $('err'+i).textContent = await r.text();
  } catch (e) { $('err'+i).textContent = 'request failed'; }
}

async function stopAll() { try { await get('/api/stop'); } catch (e) {} }

function allForward() { AXES.forEach((_, i) => move(i, true, $('spr').value)); }

let pinsLoaded = false;
async function poll() {
  try {
    const s = await (await get('/api/status')).json();
    $('dot').className = 'ok';
    $('conn').textContent = 'connected, uptime ' + Math.round(s.uptime_ms / 1000) + ' s';
    s.motors.forEach((m, i) => {
      if (!pinsLoaded) { $('step'+i).value = m.step; $('dir'+i).value = m.dir; }
      $('rem'+i).textContent = m.remaining ? m.remaining + ' steps left' : '';
    });
    pinsLoaded = true;
    const fmt = x => `A0=${x.a0} D2=${x.d2} D7=${x.d7}`;
    $('inputs').textContent = fmt(s.inputs);
    const g = s.guard_stop;
    $('guard').textContent = g ? `${AXES[g.motor]} stopped after ${g.steps_done} steps: ${fmt(g.before)} → ${fmt(g.after)}` : '';
  } catch (e) {
    $('dot').className = '';
    $('conn').textContent = 'no connection to ESP';
  }
  setTimeout(poll, 500);
}
poll();
</script>
</body>
</html>
)HTML";
