#pragma once

namespace marble_tray {

static const char SETUP_PORTAL_HTML[] = R"RAWHTML(<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Presence Pebble Setup (v4.1 Solo)</title>
<style>
:root{--bg:#161412;--card:#211e1b;--line:#36312c;--txt:#f2ede4;--mut:#a89f93;--acc:#e07a3c;--ok:#3ca86b;--teal:#1cd4c4}
*{box-sizing:border-box;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
body{margin:0;background:var(--bg);color:var(--txt);padding:16px;max-width:720px;margin-inline:auto;line-height:1.45}
h1{font-size:1.35rem;margin:4px 0 2px}
.sub{color:var(--mut);font-size:.85rem;margin-bottom:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px;margin-bottom:14px}
.card h2{font-size:1.02rem;margin:0 0 10px;color:#fff;display:flex;justify-content:space-between;align-items:center}
.subcard{background:#181614;border:1px solid var(--line);border-radius:10px;padding:12px;margin-top:10px}
label{display:block;font-size:.8rem;color:var(--mut);margin:7px 0 3px}
input[type=text],input[type=password],input[type=number],select,textarea{width:100%;background:#12100e;border:1px solid var(--line);color:var(--txt);padding:8px 10px;border-radius:8px;font-size:.9rem}
input[type=color]{width:48px;height:36px;border:1px solid var(--line);border-radius:7px;background:none;cursor:pointer;padding:2px}
.row{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.slot-grid{display:grid;grid-template-columns:50px 1fr 155px;gap:8px;align-items:center;margin-bottom:8px}
button{background:var(--acc);color:#fff;border:0;border-radius:8px;padding:9px 13px;font-weight:600;font-size:.88rem;cursor:pointer;width:100%;margin-top:8px}
button.sec{background:#302b26;color:var(--txt);border:1px solid var(--line)}
button.ok{background:var(--ok)}
button.sm{padding:6px 10px;font-size:.78rem;width:auto;margin-top:0}
.meter{background:#141210;border:1px solid var(--line);border-radius:8px;padding:8px 10px;margin-bottom:8px}
.mhead{display:flex;justify-content:space-between;font-size:.82rem;margin-bottom:4px}
.bar{height:8px;background:#2a2622;border-radius:4px;overflow:hidden}
.fill{height:100%;background:var(--acc);transition:width .2s}
.pill{font-size:.72rem;padding:2px 8px;border-radius:99px;background:#2e2924;color:var(--mut)}
.pill.on{background:rgba(60,168,107,.22);color:#6ee7a0;font-weight:600}
.mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.79rem;word-break:break-all}
#toast{position:fixed;bottom:16px;left:50%;transform:translateX(-50%);background:#2c2723;border:1px solid var(--acc);padding:10px 16px;border-radius:99px;font-size:.86rem;display:none;z-index:99}
</style>
</head>
<body>
<h1>Paired Presence Pebble <small id="fwBadge" style="color:var(--mut);font-weight:400">v4.1 Solo 8-Bit</small></h1>
<div class="sub">Zero-Knowledge E2EE Setup Portal (Auto-locks after 15m idle)</div>

<div class="card" id="pinCard" style="display:none">
  <h2>Setup PIN Lock</h2>
  <label>Enter Setup PIN to authorize changes</label>
  <input type="password" id="authPin" placeholder="Setup PIN">
</div>

<div class="card">
  <h2>1. Live Hall Sensor Calibration <span class="pill" id="calBadge">Uncalibrated</span></h2>
  <div style="font-size:.81rem;color:var(--mut);margin-bottom:10px">
    Step A: Park the steel sphere in the <b>Rear Home Nest</b> and tap <b>Capture Empty</b>.<br>
    Step B: Roll the sphere forward into the <b>Front Active Nest</b> and tap <b>Capture Occupied</b>.
  </div>
  <div id="meters"></div>
  <div class="row">
    <button class="sec" onclick="calibrate('empty')">1. Capture Empty</button>
    <button class="sec" onclick="calibrate('occupied')">2. Capture Occupied</button>
  </div>
</div>

<div class="card">
  <h2>2. Paired Friends &amp; Signature RGB Colors</h2>
  <div style="font-size:.8rem;color:var(--mut)">
    Pair with your friend (or up to 2 peers directly; 8-peer engine splits the 8-LED ring into color sectors).
  </div>
  <div class="row" style="margin-top:6px">
    <div><label>Default Cloudflare Worker Host (for Generate)</label><input type="text" id="defWorker" placeholder="pebble.sparksnstrokes.com" value="pebble.sparksnstrokes.com"></div>
    <div><label>WORKER_GATE_SECRET (for Generate, write-only)</label><input type="password" id="defGate" placeholder="Paste wrangler secret"></div>
  </div>
  <div id="peerCards"></div>
</div>

<div class="card">
  <h2>3. Wi-Fi Networks (Dual Failover)</h2>
  <div class="row">
    <div><label>Primary Wi-Fi SSID</label><input type="text" id="ssid1"></div>
    <div><label>Primary Password</label><input type="password" id="pass1" placeholder="Leave blank to keep saved"></div>
  </div>
  <div class="row">
    <div><label>Backup / Hotspot SSID</label><input type="text" id="ssid2"></div>
    <div><label>Backup Password</label><input type="password" id="pass2" placeholder="Leave blank to keep saved"></div>
  </div>
</div>

<div class="card">
  <h2>4. Lighting Animations, Waves &amp; Double-Roll Ping</h2>
  <div style="font-size:.8rem;color:var(--mut);margin-bottom:8px">
    Customize how the 8-LED halo glows for each state — steady ember, slow breathe, fast pulse, orbital wave, dual tide wave, or shimmer.
  </div>
  <div class="slot-grid">
    <input type="color" id="c0"><input type="text" id="l0" maxlength="27" placeholder="Presence label">
    <select id="m0"><option value="255">Send: All Peers</option><option value="1">Send: Peer 1 Only</option><option value="2">Send: Peer 2 Only</option></select>
  </div>
  <div class="row">
    <div>
      <label>Friend Present Animation</label>
      <select id="fxPeer">
        <option value="0">Steady Glow (No Blink)</option>
        <option value="1">Slow Breathe</option>
        <option value="2">Fast Pulse / Blink</option>
        <option value="3">Orbital Wave</option>
        <option value="4">Dual Tide Waves</option>
        <option value="5">Aurora Shimmer</option>
      </select>
    </div>
    <div>
      <label>"Together" Animation (Both Active)</label>
      <select id="fxTog">
        <option value="0">Steady Glow (No Blink)</option>
        <option value="1">Slow Breathe (Phase-Locked)</option>
        <option value="2">Fast Pulse / Blink</option>
        <option value="3">Orbital Wave</option>
        <option value="4">Dual Tide Waves</option>
        <option value="5">Aurora Shimmer</option>
      </select>
    </div>
  </div>
  <div class="row">
    <div>
      <label>My Own Marble Confirmation</label>
      <select id="fxLoc">
        <option value="0">Steady Glow (No Blink)</option>
        <option value="1">Slow Breathe</option>
        <option value="2">Fast Pulse / Blink</option>
        <option value="3">Orbital Wave</option>
        <option value="4">Dual Tide Waves</option>
        <option value="5">Aurora Shimmer</option>
      </select>
    </div>
    <div>
      <label>Quick Double-Roll Ping Gesture</label>
      <select id="pingEn">
        <option value="1">Enabled (Roll fwd-back-fwd = 8s Ripple Ping)</option>
        <option value="0">Disabled</option>
      </select>
    </div>
  </div>
  <div class="row">
    <div><label>"Together" Warm Blend Color</label><input type="color" id="cTog" style="width:100%"></div>
    <div><label>Slow Breathe Tempo (BPM, 8–30)</label><input type="number" id="bpm" min="8" max="30"></div>
  </div>
  <label>Daytime Halo Brightness (<span id="dayLbl">75</span>%)</label>
  <input type="range" id="dayBri" min="5" max="100" style="width:100%" oninput="dayLbl.textContent=this.value">
</div>

<div class="card">
  <h2>5. Timezone, Quiet Hours &amp; Portal Security</h2>
  <div class="row">
    <div>
      <label>Timezone Preset</label>
      <select onchange="if(this.value)tz.value=this.value">
        <option value="">Custom POSIX TZ...</option>
        <option value="IST-5:30">India (IST, UTC+5:30)</option>
        <option value="SGT-8">Singapore (UTC+8)</option>
        <option value="GMT0BST,M3.5.0/1,M10.5.0">UK (GMT/BST)</option>
        <option value="CET-1CEST,M3.5.0,M10.5.0/3">Central Europe (CET/CEST)</option>
        <option value="EST5EDT,M3.2.0,M11.1.0">US Eastern (EST/EDT)</option>
        <option value="PST8PDT,M3.2.0,M11.1.0">US Pacific (PST/PDT)</option>
      </select>
    </div>
    <div><label>POSIX Timezone String</label><input type="text" id="tz" placeholder="IST-5:30"></div>
  </div>
  <div class="row">
    <div><label>Quiet Hours Enabled</label><select id="qEn"><option value="1">Yes — Dim at night</option><option value="0">No</option></select></div>
    <div><label>Auto-Rest Fade</label><select id="restMin"><option value="0">Stay lit until marble rolled back</option><option value="120">Fade after 2 hours</option><option value="360">Fade after 6 hours</option><option value="720">Fade after 12 hours</option></select></div>
  </div>
  <div class="row">
    <div><label>Quiet Start Hour (0–23)</label><input type="number" id="qStart" min="0" max="23"></div>
    <div><label>Quiet End Hour (0–23)</label><input type="number" id="qEnd" min="0" max="23"></div>
  </div>
  <label>Quiet Nightlight Ember Brightness (<span id="qLbl">5</span>%)</label>
  <input type="range" id="qBri" min="1" max="30" style="width:100%" oninput="qLbl.textContent=this.value">
  <div class="row">
    <div><label>New Setup Wi-Fi WPA2 Password</label><input type="password" id="apPass" placeholder=">=8 chars (blank = keep)"></div>
    <div><label>Optional Setup UI PIN</label><input type="password" id="newPin" placeholder="Blank = keep, '-' = clear"></div>
  </div>
  <button class="ok" onclick="saveConfig(false)">Save Configuration</button>
  <button onclick="saveConfig(true)">Save &amp; Reboot into Locked Sync Mode</button>
</div>

<div class="card">
  <h2>6. Local Firmware Update (.bin)</h2>
  <input type="file" id="otaFile" accept=".bin" style="margin-bottom:8px;color:var(--mut)">
  <button class="sec" onclick="uploadOta()">Upload Firmware &amp; Reboot</button>
  <div id="otaProg" style="font-size:.82rem;color:var(--mut);margin-top:6px"></div>
</div>

<div id="toast"></div>

<script>
function toast(m){const t=document.getElementById('toast');t.textContent=m;t.style.display='block';setTimeout(()=>t.style.display='none',3400);}
function hdrs(extra={}){const p=document.getElementById('authPin').value;if(p)extra['X-Setup-Pin']=p;return extra;}
function toHex(rgb){return '#'+rgb.map(x=>x.toString(16).padStart(2,'0')).join('');}

function renderPeers(peers){
  let h='';
  peers.forEach((p,idx)=>{
    h+=`<div class="subcard">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
        <b>Peer Slot ${idx+1}</b>
        <div>
          <span class="pill ${p.enabled?'on':''}">${p.enabled?('Paired ('+p.role+' • '+p.room_fp+')'):'Unpaired'}</span>
          ${p.enabled?`<button class="sec sm" style="margin-left:6px" onclick="unpairPeer(${idx})">Unpair</button>`:''}
        </div>
      </div>
      <div style="display:grid;grid-template-columns:52px 1fr;gap:10px;align-items:center">
        <input type="color" id="pc${idx}" value="${toHex(p.color)}">
        <input type="text" id="pn${idx}" maxlength="19" value="${p.name}" placeholder="Friend / Partner Name">
      </div>
      ${p.host?`<div style="font-size:.76rem;color:var(--mut);margin-top:4px">Relay: <span class="mono">${p.host}</span></div>`:''}
      <div class="row" style="margin-top:6px">
        <button class="sec" onclick="generatePair(${idx})">Generate MT1 Token (Role A)</button>
        <button class="sec" onclick="toggleImport(${idx})">Import Partner Token</button>
      </div>
      <div id="genBox${idx}" style="display:none;margin-top:6px">
        <label>Copy Partner Token (paste into friend's pebble):</label>
        <textarea id="genTok${idx}" class="mono" rows="2" readonly onclick="this.select()"></textarea>
      </div>
      <div id="impBox${idx}" style="display:none;margin-top:6px">
        <textarea id="impTok${idx}" class="mono" rows="2" placeholder="Paste MT1-... token here"></textarea>
        <button class="ok" onclick="importPair(${idx})">Confirm Import into Peer ${idx+1}</button>
      </div>
    </div>`;
  });
  document.getElementById('peerCards').innerHTML=h;
  if(!defWorker.value){
    const firstHost=peers.find(x=>x.host);
    if(firstHost) defWorker.value=firstHost.host;
  }
}

function toggleImport(idx){
  const el=document.getElementById('impBox'+idx);
  el.style.display=(el.style.display==='none')?'block':'none';
}

async function loadCfg(){
  const r=await fetch('/api/config'); const d=await r.json();
  if(d.fw) document.getElementById('fwBadge').textContent='v'+d.fw+' Solo 8-Bit';
  document.getElementById('pinCard').style.display=d.pin_required?'block':'none';
  document.getElementById('calBadge').textContent=d.cal_valid?'Calibrated':'Uncalibrated';
  document.getElementById('calBadge').className='pill'+(d.cal_valid?' on':'');
  renderPeers(d.peers);
  document.getElementById('ssid1').value=d.ssid1||'';
  document.getElementById('ssid2').value=d.ssid2||'';
  document.getElementById('c0').value=toHex(d.slot_rgb[0]);
  document.getElementById('l0').value=d.slot_label[0];
  const m=d.slot_mask[0];
  document.getElementById('m0').value=(m===1||m===2)?String(m):'255';
  document.getElementById('fxLoc').value=String(d.fx_loc ?? 0);
  document.getElementById('fxPeer').value=String(d.fx_peer ?? 1);
  document.getElementById('fxTog').value=String(d.fx_tog ?? 3);
  document.getElementById('pingEn').value=d.ping_en?'1':'0';
  document.getElementById('cTog').value=toHex(d.together_rgb);
  document.getElementById('bpm').value=d.bpm;
  document.getElementById('dayBri').value=d.day_bri; document.getElementById('dayLbl').textContent=d.day_bri;
  document.getElementById('tz').value=d.tz;
  document.getElementById('qEn').value=d.q_en?1:0;
  document.getElementById('qStart').value=d.q_start;
  document.getElementById('qEnd').value=d.q_end;
  document.getElementById('qBri').value=d.q_bri; document.getElementById('qLbl').textContent=d.q_bri;
  document.getElementById('restMin').value=d.rest_min;
}

async function pollLive(){
  try{
    const r=await fetch('/api/live'); const d=await r.json();
    const on=(d.mask)&1;
    const pct=Math.min(100,Math.max(2,Math.round(d.mv[0]/33)));
    document.getElementById('meters').innerHTML=
      `<div class="meter"><div class="mhead"><span><b>Active Nest Sensor</b>: ${d.mv[0]} mV <small style="color:var(--mut)">(empty ${d.emp[0]} / occ ${d.occ[0]})</small></span><span class="pill ${on?'on':''}">${on?'MARBLE ACTIVE':'HOME / EMPTY'}</span></div><div class="bar"><div class="fill" style="width:${pct}%"></div></div></div>`;
  }catch(e){}
}

async function calibrate(step){
  const r=await fetch('/api/calibrate?step='+step,{method:'POST',headers:hdrs()});
  toast(await r.text()); if(r.ok)loadCfg();
}

async function generatePair(peerIdx){
  const name=document.getElementById('pn'+peerIdx).value;
  const col=document.getElementById('pc'+peerIdx).value;
  const body=new URLSearchParams({peer:String(peerIdx),host:defWorker.value,gate:defGate.value,name,color:col});
  const r=await fetch('/api/pair/generate',{method:'POST',headers:hdrs({'Content-Type':'application/x-www-form-urlencoded'}),body});
  const d=await r.json();
  if(!r.ok){toast(d.error||'Failed');return;}
  await loadCfg();
  const gb=document.getElementById('genBox'+peerIdx);
  const gt=document.getElementById('genTok'+peerIdx);
  gb.style.display='block'; gt.value=d.partner_token;
  toast('Peer '+(peerIdx+1)+' token ready! Copy and share with partner.');
}

async function importPair(peerIdx){
  const tok=document.getElementById('impTok'+peerIdx).value;
  const name=document.getElementById('pn'+peerIdx).value;
  const col=document.getElementById('pc'+peerIdx).value;
  const body=new URLSearchParams({peer:String(peerIdx),token:tok,name,color:col});
  const r=await fetch('/api/pair/import',{method:'POST',headers:hdrs({'Content-Type':'application/x-www-form-urlencoded'}),body});
  const d=await r.json();
  if(!r.ok){toast(d.error||'Invalid MT1 token');return;}
  toast('Imported into Peer '+(peerIdx+1)+' (Role '+d.role+')!');
  loadCfg();
}

async function unpairPeer(peerIdx){
  const body=new URLSearchParams({peer:String(peerIdx)});
  const r=await fetch('/api/pair/unpair',{method:'POST',headers:hdrs({'Content-Type':'application/x-www-form-urlencoded'}),body});
  toast(await r.text()); if(r.ok)loadCfg();
}

async function saveConfig(reboot){
  const p=new URLSearchParams({
    ssid1:ssid1.value, pass1:pass1.value, ssid2:ssid2.value, pass2:pass2.value,
    pn0:document.getElementById('pn0').value, pc0:document.getElementById('pc0').value,
    pn1:document.getElementById('pn1').value, pc1:document.getElementById('pc1').value,
    c0:c0.value, l0:l0.value, m0:m0.value,
    fx_loc:fxLoc.value, fx_peer:fxPeer.value, fx_tog:fxTog.value, ping_en:pingEn.value,
    ctog:cTog.value, bpm:bpm.value, day_bri:dayBri.value, tz:tz.value,
    q_en:qEn.value, q_start:qStart.value, q_end:qEnd.value, q_bri:qBri.value,
    rest_min:restMin.value, ap_pass:apPass.value, new_pin:newPin.value,
    reboot:reboot?'1':'0'
  });
  const r=await fetch('/api/config',{method:'POST',headers:hdrs({'Content-Type':'application/x-www-form-urlencoded'}),body:p});
  toast(await r.text());
  pass1.value=''; pass2.value=''; apPass.value=''; newPin.value='';
  if(r.ok && !reboot)loadCfg();
}

function uploadOta(){
  const f=document.getElementById('otaFile').files[0];
  if(!f){toast('Choose a .bin firmware file first');return;}
  const fd=new FormData(); fd.append('firmware',f);
  const xhr=new XMLHttpRequest();
  xhr.open('POST','/api/ota');
  const pin=document.getElementById('authPin').value;
  if(pin)xhr.setRequestHeader('X-Setup-Pin',pin);
  xhr.upload.onprogress=e=>{if(e.lengthComputable)otaProg.textContent='Uploading: '+Math.round(e.loaded*100/e.total)+'%';};
  xhr.onload=()=>{toast(xhr.responseText); otaProg.textContent=xhr.responseText;};
  xhr.send(fd);
}

loadCfg(); setInterval(pollLive,400); pollLive();
</script>
</body>
</html>
)RAWHTML";

} // namespace marble_tray
