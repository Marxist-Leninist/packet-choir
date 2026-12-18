"use strict";
const byId = id => document.getElementById(id);
const cards = byId("voices"), events = byId("events"), mode = byId("mode");
const audioButton = byId("audio"), playButton = byId("play");
let ctx, running = false, timer = null, current, seen = false, inFlight = false;
function div(tag, text, cls) { const n = document.createElement(tag); n.textContent = text; if(cls)n.className=cls; return n; }
function render(s) {
  current=s;
  mode.textContent=s.mode==="rehearsal" ? "REHEARSAL / injected failure" : "LIVE / loopback probes";
  playButton.disabled=s.mode==="rehearsal";
  cards.replaceChildren(...s.voices.map(v=>{
    const row=div("article","","voice "+v.state);
    row.append(div("h2",v.name),div("span",v.state.toUpperCase(),"badge"),div("strong",v.ms===null?"—":v.ms+" ms"));
    return row;
  }));
  events.replaceChildren(...s.events.slice(0,7).map(e=>div("li",e.time+"  •  "+e.name+" → "+e.state)));
  if(!seen){seen=true;window.dispatchEvent(new Event("choir-ready"));}
}
async function refresh() {
  if(inFlight) return;
  inFlight=true;
  try{ const r=await fetch("/api/state"); if(!r.ok)throw Error(); render(await r.json()); }
  catch{current=null;mode.textContent="MONITOR UNREACHABLE";}finally{inFlight=false;}
}
function note(hz, at, amplitude) {
  const o=ctx.createOscillator(), g=ctx.createGain();
  o.type="sine"; o.frequency.value=hz;
  g.gain.setValueAtTime(.0001,at);g.gain.exponentialRampToValueAtTime(amplitude,at+.022);
  g.gain.exponentialRampToValueAtTime(.0001,at+.27);
  o.connect(g);g.connect(ctx.destination);o.start(at);o.stop(at+.30);
}
function beat(){
  if(!running||!current||ctx.state!=="running")return;
  current.voices.forEach((v,i)=>{
    if(v.state==="healthy"||v.state==="slow"){
      const ratio=v.state==="slow"?2/3:1;
      note([261.63,329.63,130.81][i]*ratio,ctx.currentTime+.03+i*.11,.055);
    }
  });
}
audioButton.addEventListener("click",async()=>{
  try{
    ctx??=new(window.AudioContext||window.webkitAudioContext)();
    if(!running){await ctx.resume();running=true;beat();timer=setInterval(beat,1700);}
    else{running=false;clearInterval(timer);await ctx.suspend();}
    audioButton.textContent=running?"Mute sound":"Enable sound";
  }catch{running=false;clearInterval(timer);audioButton.textContent="Sound unavailable";}
});
playButton.addEventListener("click",async()=>{
  playButton.disabled=true;
  try{
    const r=await fetch("/api/rehearse",{method:"POST",headers:{"X-Choir-Demo":"1"}});
    if(!r.ok)throw Error();
    await refresh();
  }catch{playButton.disabled=false;}
});
refresh();setInterval(refresh,550);
