#pragma once

namespace marble_tray {

static const char SETUP_PORTAL_HTML[] = R"RAWHTML(<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pebble Setup</title>
<style>
:root{--bg:#151311;--card:#1f1c19;--sub:#171512;--line:#332e29;--txt:#f3eee6;--mut:#a39a8e;--acc:#e88547;--lav:#b58aff;--ok:#3ea86d}
*{box-sizing:border-box;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
body{margin:0;background:var(--bg);color:var(--txt);padding:16px 14px 40px;max-width:640px;margin-inline:auto;line-height:1.45}
header{display:flex;justify-content:space-between;align-items:baseline;margin:2px 2px 14px}
h1{font-size:1.35rem;margin:0;letter-spacing:-.01em}
.ver{color:var(--mut);font-size:.8rem}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:15px;margin-bottom:13px}
.card h2{font-size:1rem;margin:0 0 10px;color:#fff;display:flex;justify-content:space-between;align-items:center}
.subcard{background:var(--sub);border:1px solid var(--line);border-radius:10px;padding:11px;margin-top:9px}
.hint{font-size:.82rem;color:var(--mut);margin:0 0 10px}
label{display:block;font-size:.79rem;color:var(--mut);margin:8px 0 3px}
input[type=text],input[type=password],input[type=number],select,textarea{width:100%;background:#110f0d;border:1px solid var(--line);color:var(--txt);padding:8px 10px;border-radius:8px;font-size:.9rem}
input[type=color]{width:44px;height:36px;border:1px solid var(--line);border-radius:7px;background:none;cursor:pointer;padding:2px}
input[type=range]{width:100%;accent-color:var(--acc)}
.row{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.fxrow{display:grid;grid-template-columns:1fr auto;gap:8px;align-items:end}
.colrow{display:grid;grid-template-columns:46px 1fr;gap:10px;align-items:center}
button{background:var(--acc);color:#fff;border:0;border-radius:9px;padding:9px 13px;font-weight:600;font-size:.87rem;cursor:pointer;width:100%;margin-top:8px}
button.sec{background:#2d2823;color:var(--txt);border:1px solid var(--line)}
button.ok{background:var(--ok)}
button.sm{padding:7px 11px;font-size:.78rem;width:auto;margin-top:0;white-space:nowrap}
button.dash{background:transparent;border:1px dashed var(--line);color:var(--mut);margin-top:10px}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 4px}
.chip{width:auto;margin:0;padding:6px 10px;border-radius:99px;font-size:.78rem;font-weight:500;background:#29241f;border:1px solid var(--line);color:var(--txt)}
.chip:active{border-color:var(--acc);background:#382a21}
.meter{background:var(--sub);border:1px solid var(--line);border-radius:8px;padding:9px 10px;margin-bottom:8px}
.mhead{display:flex;justify-content:space-between;align-items:center;font-size:.82rem;margin-bottom:5px}
.bar{height:8px;background:#2a2622;border-radius:4px;overflow:hidden}
.fill{height:100%;background:var(--acc);transition:width .18s}
.pill{font-size:.72rem;padding:2px 8px;border-radius:99px;background:#2e2924;color:var(--mut)}
.pill.on{background:rgba(62,168,109,.22);color:#78e6a6;font-weight:600}
details{margin-top:10px;border-top:1px solid var(--line);padding-top:8px}
details summary{cursor:pointer;font-size:.84rem;color:var(--mut);user-select:none}
.card>details{margin-top:0;border-top:0;padding-top:0}
.card>details summary{font-size:.94rem;font-weight:600;color:var(--txt)}
.mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.78rem;word-break:break-all}
.actions{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:4px}
#toast{position:fixed;bottom:16px;left:50%;transform:translateX(-50%);background:#2c2723;border:1px solid var(--acc);padding:10px 16px;border-radius:99px;font-size:.85rem;display:none;z-index:99;max-width:92vw;text-align:center}
@media(max-width:460px){.row,.actions{grid-template-columns:1fr}}
</style>
</head>
<body>
<header>
  <h1>Pebble Setup</h1>
  <span class="ver" id="fwBadge">v4.3</span>
</header>

<div class="card" id="pinCard" style="display:none">
  <h2>Unlock Settings</h2>
  <label>Setup PIN</label>
  <input type="password" id="authPin" placeholder="Enter PIN">
</div>

<div class="card">
  <h2>1. Wi-Fi</h2>
  <div class="row">
    <div><label>Wi-Fi Name (2.4 GHz)</label><input type="text" id="ssid1" placeholder="Home Wi-Fi"></div>
    <div><label>Password</label><input type="password" id="pass1" placeholder="Leave blank to keep saved"></div>
  </div>
  <details>
    <summary>Backup Wi-Fi (optional)</summary>
    <div class="row">
      <div><label>Backup Wi-Fi Name</label><input type="text" id="ssid2" placeholder="Phone hotspot"></div>
      <div><label>Backup Password</label><input type="password" id="pass2" placeholder="Leave blank to keep saved"></div>
    </div>
  </details>
</div>

<div class="card">
  <h2>2. Friends <span class="pill" id="peerCount">0 / 8</span></h2>
  <p class="hint">Pair up to 8 friends. Each friend gets their own color on the ring.</p>
  <div id="peerCards"></div>
  <button class="dash" id="addPeerBtn" onclick="addFriendSlot()">+ Add Another Friend</button>
  <details id="srvDet">
    <summary>Relay server (only needed when creating a new invite)</summary>
    <div class="row">
      <div><label>Server Address</label><input type="text" id="defWorker" value="pebble.sparksnstrokes.com"></div>
      <div><label>Invite Secret</label><input type="password" id="defGate" placeholder="Needed only to create invites"></div>
    </div>
  </details>
</div>

<div class="card">
  <h2>3. Light &amp; Quirks</h2>
  <p class="hint">Pick an animation for each moment (or Off), and tap <b>Preview</b> to see it live on your Pebble.</p>
  <div id="quirkRows"></div>
  <details style="margin:10px 0 8px;border-top:1px solid var(--line);padding-top:8px">
    <summary style="font-size:.84rem;font-weight:500;color:var(--mut)">Browse &amp; preview all 12 quirks</summary>
    <div class="chips" id="quirkChips"></div>
  </details>

  <div class="fxrow">
    <div><label>When a friend lights up</label><select id="fxPeer"></select></div>
    <button class="sec sm" onclick="previewFx('fxPeer', firstPeerColor())">Preview</button>
  </div>
  <div class="fxrow">
    <div><label>When you're both lit together</label><select id="fxTog"></select></div>
    <button class="sec sm" onclick="previewFx('fxTog', cTog.value)">Preview</button>
  </div>
  <div class="fxrow">
    <div><label>When your stone is on the ring</label><select id="fxLoc"></select></div>
    <button class="sec sm" onclick="previewFx('fxLoc', c0.value)">Preview</button>
  </div>

  <div class="row" style="margin-top:6px">
    <div>
      <label>My Stone Color</label>
      <div class="colrow"><input type="color" id="c0"><select id="m0"></select></div>
    </div>
    <div>
      <label>Together Blend Color</label>
      <input type="color" id="cTog" style="width:100%">
    </div>
  </div>

  <div class="row">
    <div>
      <label>Roll Gestures</label>
      <select id="pingEn">
        <option value="1">On (2x roll = Ping, 3x roll = Hug)</option>
        <option value="0">Off</option>
      </select>
    </div>
    <div>
      <label>Breathe Speed (BPM, 8–30)</label>
      <input type="number" id="bpm" min="8" max="30">
    </div>
  </div>

  <label>Brightness (<span id="dayLbl">75</span>%)</label>
  <input type="range" id="dayBri" min="5" max="100" oninput="dayLbl.textContent=this.value">
</div>

<div class="card">
  <h2>4. Stone Sensor <span class="pill" id="calBadge">Not Set</span></h2>
  <p class="hint">
    1. Place the stone <b>away from the glowing ring</b> and tap <b>Set Resting</b>.<br>
    2. Move the stone <b>onto the glowing ring</b> and tap <b>Set Active</b> (you can move it back to resting anytime after).
  </p>
  <div id="meters"></div>
  <div class="row">
    <button class="sec" onclick="calibrate('empty')">1. Set Resting</button>
    <button class="sec" onclick="calibrate('occupied')">2. Set Active</button>
  </div>
</div>

<div class="card">
  <details>
    <summary>Night Mode &amp; Timezone</summary>
    <div class="row" style="margin-top:6px">
      <div>
        <label>Timezone</label>
        <select id="tzPreset" onchange="if(this.value)tz.value=this.value">
          <option value="">Custom...</option>
          <option value="IST-5:30">India (IST)</option>
          <option value="SGT-8">Singapore</option>
          <option value="JST-9">Japan (JST)</option>
          <option value="AEST-10AEDT,M10.1.0,M4.1.0/3">Australia (Sydney)</option>
          <option value="GMT0BST,M3.5.0/1,M10.5.0">UK (London)</option>
          <option value="CET-1CEST,M3.5.0,M10.5.0/3">Central Europe</option>
          <option value="EST5EDT,M3.2.0,M11.1.0">US Eastern</option>
          <option value="CST6CDT,M3.2.0,M11.1.0">US Central</option>
          <option value="PST8PDT,M3.2.0,M11.1.0">US Pacific</option>
        </select>
      </div>
      <div><label>Timezone Code</label><input type="text" id="tz" placeholder="IST-5:30"></div>
    </div>
    <div class="row">
      <div><label>Dim at Night</label><select id="qEn"><option value="1">Yes</option><option value="0">No</option></select></div>
      <div><label>Auto-Dim After</label><select id="restMin"><option value="0">Stay lit</option><option value="120">2 hours</option><option value="360">6 hours</option><option value="720">12 hours</option></select></div>
    </div>
    <div class="row">
      <div><label>Night Starts (0–23)</label><input type="number" id="qStart" min="0" max="23"></div>
      <div><label>Night Ends (0–23)</label><input type="number" id="qEnd" min="0" max="23"></div>
    </div>
    <div class="fxrow">
      <div>
        <label>Night Brightness (<span id="qLbl">5</span>%)</label>
        <input type="range" id="qBri" min="1" max="30" oninput="qLbl.textContent=this.value">
      </div>
      <button class="sec sm" onclick="previewQuirk(13)">Preview</button>
    </div>
  </details>
</div>

<div class="card">
  <details>
    <summary>Security &amp; Firmware Update</summary>
    <div class="row" style="margin-top:6px">
      <div><label>Setup Wi-Fi Password</label><input type="password" id="apPass" placeholder="8+ chars (blank = keep)"></div>
      <div><label>Optional Setup PIN</label><input type="password" id="newPin" placeholder="Blank = keep, '-' = clear"></div>
    </div>
    <label style="margin-top:12px">Manual Firmware Update (.bin)</label>
    <input type="file" id="otaFile" accept=".bin" style="margin-bottom:6px;color:var(--mut)">
    <button class="sec" onclick="uploadOta()">Upload Firmware</button>
    <div id="otaProg" style="font-size:.82rem;color:var(--mut);margin-top:6px"></div>
  </details>
</div>

<div class="actions">
  <button class="sec" onclick="saveConfig(false)">Save Only</button>
  <button class="ok" onclick="saveConfig(true)">Save &amp; Connect</button>
</div>

<div id="toast"></div>

<script>
const FX_LIST=[
  [0,'Steady Glow'],
  [1,'Slow Breathe'],
  [2,'Fast Pulse'],
  [3,'Orbital Wave'],
  [4,'Dual Wave'],
  [5,'Soft Shimmer'],
  [6,'Candlelight'],
  [7,'Firefly Drift'],
  [8,'Apricot & Lavender']
];
const QUIRK_LIST=[
  [1,'Connect Swirl','Apricot -> Lavender'],
  [2,'Matcha & Mint Bloom','Sage Green -> Soft Mint'],
  [3,'Sakura Blush Orbit','Cherry Blossom Pink & Pearl'],
  [4,'Seafoam Tide Wave','Aqua Teal & Mint Foam'],
  [5,'Cotton Candy Melt','Blush Pink <-> Lilac'],
  [6,'Firefly Meadow','Meadow Green & Dewdrop'],
  [7,'Rose Heartbeat','Warm Rose Double-Pulse'],
  [8,'Starlight Shimmer','Periwinkle Sky & Ice'],
  [9,'Pastel Hug Aurora','Rose -> Lavender -> Mint'],
  [10,'Soft Ping Comet','Peach-Pink & Apricot'],
  [11,'Morning Dew Sunrise','Butter -> Peach -> Sky'],
  [12,'Cozy Ember Fade','Candlelight -> Ember']
];
const QUIRK_EVENTS=[
  'Cloud Connect',
  'Friend Arrives',
  'Double-Roll Ping',
  'Triple-Roll Hug',
  'Both Together (joined within 12s)',
  'Morning Greeting',
  'Turn-Off Fade'
];
const DEFAULT_QMAP=[1,2,10,9,8,11,12];
let cfgPeers=[];
let visibleSlots=1;
let savedSlotMask=255;
let savedLabel='Thinking of you';

function fillFxSelects(){
  const opts=FX_LIST.map(([v,n])=>`<option value="${v}">${n}</option>`).join('');
  ['fxPeer','fxTog','fxLoc'].forEach(id=>document.getElementById(id).innerHTML=opts);
  const qOpts='<option value="0">Off</option>'+QUIRK_LIST.map(([v,n,p])=>`<option value="${v}">${v}. ${esc(n)} (${esc(p)})</option>`).join('');
  document.getElementById('quirkRows').innerHTML=QUIRK_EVENTS.map((lbl,i)=>
    `<div class="fxrow"><div><label>${esc(lbl)}</label><select id="qm${i}">${qOpts}</select></div><button class="sec sm" onclick="previewQuirkSel('qm${i}')">Preview</button></div>`
  ).join('');
  document.getElementById('quirkChips').innerHTML=QUIRK_LIST.map(([v,n])=>
    `<button class="chip" onclick="previewQuirk(${v})">${v}. ${esc(n)}</button>`
  ).join('');
}
function toast(m){const t=document.getElementById('toast');t.textContent=m;t.style.display='block';setTimeout(()=>t.style.display='none',3200);}
function hdrs(extra={}){const p=document.getElementById('authPin').value;if(p)extra['X-Setup-Pin']=p;return extra;}
function toHex(rgb){return '#'+rgb.map(x=>x.toString(16).padStart(2,'0')).join('');}
function esc(s){return String(s||'').replace(/&/g,'&amp;').replace(/"/g,'&quot;').replace(/</g,'&lt;');}

function firstPeerColor(){
  const el=document.getElementById('pc0');
  return el?el.value:'#ff8442';
}

function rebuildSendTo(){
  const sel=document.getElementById('m0');
  const cur=Number(sel.value||savedSlotMask||255);
  let opts='<option value="255">Send to: All Friends</option>';
  let matched=(cur===255);
  for(let i=0;i<visibleSlots&&i<cfgPeers.length;i++){
    const bit=1<<i;
    const inp=document.getElementById('pn'+i);
    const nm=(inp?inp.value:cfgPeers[i].name)||('Friend '+(i+1));
    if(cur===bit)matched=true;
    opts+=`<option value="${bit}">Only ${esc(nm)}</option>`;
  }
  if(!matched) opts+=`<option value="${cur}">Custom Group (${cur})</option>`;
  sel.innerHTML=opts;
  sel.value=String(cur);
}

function renderPeers(){
  let paired=0;
  cfgPeers.forEach((p,i)=>{if(p.enabled){paired++; if(i+1>visibleSlots)visibleSlots=i+1;}});
  document.getElementById('peerCount').textContent=paired+' / '+cfgPeers.length;
  let h='';
  for(let idx=0;idx<visibleSlots&&idx<cfgPeers.length;idx++){
    const p=cfgPeers[idx];
    h+=`<div class="subcard">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:7px">
        <span class="pill ${p.enabled?'on':''}">${p.enabled?'Paired':'Not paired'}</span>
        ${p.enabled?`<button class="sec sm" onclick="unpairPeer(${idx})">Remove</button>`:''}
      </div>
      <div class="colrow">
        <input type="color" id="pc${idx}" value="${toHex(p.color)}">
        <input type="text" id="pn${idx}" maxlength="19" value="${esc(p.name)}" placeholder="Friend's name" oninput="rebuildSendTo()">
      </div>
      ${p.enabled&&p.room_hex?`<div style="margin-top:6px"><label style="margin-top:2px">Room ID (non-secret, for relay allowlist)</label><input type="text" class="mono" readonly value="${esc(p.room_hex)}" onclick="this.select()"></div>`:''}
      <div class="row" style="margin-top:6px">
        <button class="sec" onclick="generatePair(${idx})">Create Invite Code</button>
        <button class="sec" onclick="toggleImport(${idx})">Enter Invite Code</button>
      </div>
      <div id="genBox${idx}" style="display:none;margin-top:6px">
        <label>Share this invite code with your friend:</label>
        <textarea id="genTok${idx}" class="mono" rows="2" readonly onclick="this.select()"></textarea>
      </div>
      <div id="impBox${idx}" style="display:none;margin-top:6px">
        <textarea id="impTok${idx}" class="mono" rows="2" placeholder="Paste invite code here"></textarea>
        <button class="ok" onclick="importPair(${idx})">Pair Friend</button>
      </div>
    </div>`;
  }
  document.getElementById('peerCards').innerHTML=h;
  document.getElementById('addPeerBtn').style.display=(visibleSlots<cfgPeers.length)?'block':'none';
  if(!defWorker.value){
    const fh=cfgPeers.find(x=>x.host);
    if(fh)defWorker.value=fh.host;
  }
  rebuildSendTo();
}

function addFriendSlot(){
  if(visibleSlots<cfgPeers.length){visibleSlots++; renderPeers();}
}

function toggleImport(idx){
  const el=document.getElementById('impBox'+idx);
  el.style.display=(el.style.display==='none')?'block':'none';
}

async function previewFx(selId,colorHex){
  const fx=document.getElementById(selId).value;
  const body=new URLSearchParams({fx,color:colorHex});
  const r=await fetch('/api/preview',{method:'POST',headers:hdrs({'Content-Type':'application/x-www-form-urlencoded'}),body});
  toast(await r.text());
}

async function previewQuirk(q){
  const body=new URLSearchParams({quirk:String(q),color:c0.value});
  const r=await fetch('/api/preview',{method:'POST',headers:hdrs({'Content-Type':'application/x-www-form-urlencoded'}),body});
  toast(await r.text());
}

function previewQuirkSel(selId){
  const q=Number(document.getElementById(selId).value);
  if(!q){toast('This event quirk is set to Off.');return;}
  previewQuirk(q);
}

async function loadCfg(preserveForm=false,refreshPeers=true){
  const r=await fetch('/api/config'); const d=await r.json();
  if(d.fw)document.getElementById('fwBadge').textContent='v'+d.fw;
  document.getElementById('pinCard').style.display=d.pin_required?'block':'none';
  document.getElementById('calBadge').textContent=d.cal_valid?'Ready':'Not Set';
  document.getElementById('calBadge').className='pill'+(d.cal_valid?' on':'');
  cfgPeers=d.peers||[];
  savedSlotMask=(d.slot_mask&&d.slot_mask[0])?d.slot_mask[0]:255;
  savedLabel=(d.slot_label&&d.slot_label[0])?d.slot_label[0]:'Thinking of you';
  if(refreshPeers)renderPeers();
  if(preserveForm)return;
  document.getElementById('ssid1').value=d.ssid1||'';
  document.getElementById('ssid2').value=d.ssid2||'';
  document.getElementById('c0').value=toHex(d.slot_rgb[0]);
  document.getElementById('fxLoc').value=String(d.fx_loc??0);
  document.getElementById('fxPeer').value=String(d.fx_peer??1);
  document.getElementById('fxTog').value=String(d.fx_tog??3);
  document.getElementById('pingEn').value=d.ping_en?'1':'0';
  document.getElementById('cTog').value=toHex(d.together_rgb);
  document.getElementById('bpm').value=d.bpm;
  document.getElementById('dayBri').value=d.day_bri; document.getElementById('dayLbl').textContent=d.day_bri;
  document.getElementById('tz').value=d.tz||'IST-5:30';
  const tp=document.getElementById('tzPreset');
  tp.value=[...tp.options].some(o=>o.value===d.tz)?d.tz:'';
  document.getElementById('qEn').value=d.q_en?'1':'0';
  document.getElementById('qStart').value=d.q_start;
  document.getElementById('qEnd').value=d.q_end;
  document.getElementById('qBri').value=d.q_bri; document.getElementById('qLbl').textContent=d.q_bri;
  document.getElementById('restMin').value=d.rest_min;
  const qm=Array.isArray(d.qmap)&&d.qmap.length===QUIRK_EVENTS.length?d.qmap:DEFAULT_QMAP;
  for(let i=0;i<QUIRK_EVENTS.length;i++){
    const el=document.getElementById('qm'+i);
    if(el)el.value=String(qm[i]??DEFAULT_QMAP[i]);
  }
}

async function pollLive(){
  try{
    const r=await fetch('/api/live'); const d=await r.json();
    const on=(d.mask)&1;
    const pct=Math.min(100,Math.max(2,Math.round(d.mv[0]/33)));
    document.getElementById('meters').innerHTML=
      `<div class="meter"><div class="mhead"><span>Live signal: <b>${d.mv[0]} mV</b> <small style="color:var(--mut)">(rest ${d.emp[0]} / active ${d.occ[0]})</small></span><span class="pill ${on?'on':''}">${on?'ON RING':'RESTING'}</span></div><div class="bar"><div class="fill" style="width:${pct}%"></div></div></div>`;
  }catch(e){}
}

async function calibrate(step){
  const r=await fetch('/api/calibrate?step='+step,{method:'POST',headers:hdrs()});
  toast(await r.text()); if(r.ok)loadCfg(true,false);
}

async function generatePair(peerIdx){
  const name=document.getElementById('pn'+peerIdx).value;
  const col=document.getElementById('pc'+peerIdx).value;
  if(!defGate.value && !cfgPeers[peerIdx].enabled){
    document.getElementById('srvDet').open=true;
    toast('Enter your Invite Secret under Relay server first.');
    return;
  }
  const body=new URLSearchParams({peer:String(peerIdx),host:defWorker.value,gate:defGate.value,name,color:col});
  const r=await fetch('/api/pair/generate',{method:'POST',headers:hdrs({'Content-Type':'application/x-www-form-urlencoded'}),body});
  const d=await r.json();
  if(!r.ok){toast(d.error||'Could not create invite');return;}
  await loadCfg(true,true);
  const gb=document.getElementById('genBox'+peerIdx);
  const gt=document.getElementById('genTok'+peerIdx);
  gb.style.display='block'; gt.value=d.partner_token;
  toast('Invite code ready! Share it with your friend.');
}

async function importPair(peerIdx){
  const tok=document.getElementById('impTok'+peerIdx).value;
  const name=document.getElementById('pn'+peerIdx).value;
  const col=document.getElementById('pc'+peerIdx).value;
  const body=new URLSearchParams({peer:String(peerIdx),token:tok,name,color:col});
  const r=await fetch('/api/pair/import',{method:'POST',headers:hdrs({'Content-Type':'application/x-www-form-urlencoded'}),body});
  const d=await r.json();
  if(!r.ok){toast(d.error||'Invalid invite code');return;}
  toast('Friend paired!');
  loadCfg(true,true);
}

async function unpairPeer(peerIdx){
  const body=new URLSearchParams({peer:String(peerIdx)});
  const r=await fetch('/api/pair/unpair',{method:'POST',headers:hdrs({'Content-Type':'application/x-www-form-urlencoded'}),body});
  toast(await r.text()); if(r.ok)loadCfg(true,true);
}

async function saveConfig(reboot){
  if(reboot && !ssid1.value.trim()){
    toast('Enter your 2.4 GHz Wi-Fi name before connecting.');
    ssid1.focus();
    return;
  }
  const p=new URLSearchParams({
    ssid1:ssid1.value, pass1:pass1.value, ssid2:ssid2.value, pass2:pass2.value,
    c0:c0.value, l0:savedLabel, m0:m0.value,
    fx_loc:fxLoc.value, fx_peer:fxPeer.value, fx_tog:fxTog.value, ping_en:pingEn.value,
    ctog:cTog.value, bpm:bpm.value, day_bri:dayBri.value, tz:tz.value,
    q_en:qEn.value, q_start:qStart.value, q_end:qEnd.value, q_bri:qBri.value,
    rest_min:restMin.value, ap_pass:apPass.value, new_pin:newPin.value,
    reboot:reboot?'1':'0'
  });
  for(let i=0;i<visibleSlots&&i<cfgPeers.length;i++){
    const ni=document.getElementById('pn'+i);
    const ci=document.getElementById('pc'+i);
    if(ni)p.set('pn'+i,ni.value);
    if(ci)p.set('pc'+i,ci.value);
  }
  for(let i=0;i<QUIRK_EVENTS.length;i++){
    const qi=document.getElementById('qm'+i);
    if(qi)p.set('qm'+i,qi.value);
  }
  const r=await fetch('/api/config',{method:'POST',headers:hdrs({'Content-Type':'application/x-www-form-urlencoded'}),body:p});
  toast(await r.text());
  pass1.value=''; pass2.value=''; apPass.value=''; newPin.value='';
  if(r.ok && !reboot)loadCfg();
}

function uploadOta(){
  const f=document.getElementById('otaFile').files[0];
  if(!f){toast('Choose a .bin file first');return;}
  const fd=new FormData(); fd.append('firmware',f);
  const xhr=new XMLHttpRequest();
  xhr.open('POST','/api/ota');
  const pin=document.getElementById('authPin').value;
  if(pin)xhr.setRequestHeader('X-Setup-Pin',pin);
  xhr.upload.onprogress=e=>{if(e.lengthComputable)otaProg.textContent='Uploading: '+Math.round(e.loaded*100/e.total)+'%';};
  xhr.onload=()=>{toast(xhr.responseText); otaProg.textContent=xhr.responseText;};
  xhr.send(fd);
}

fillFxSelects(); loadCfg(); setInterval(pollLive,450); pollLive();
</script>
</body>
</html>
)RAWHTML";

} // namespace marble_tray
