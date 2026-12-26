const C="dailywise-1";
const CORE=["./","articles.json","icon-192.png"].map(p=>new URL(p,self.registration.scope).href);
self.addEventListener("install",e=>{self.skipWaiting();e.waitUntil(caches.open(C).then(c=>c.addAll(CORE)).catch(()=>{}))});
self.addEventListener("activate",e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith("dailywise-")&&x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
// Texte immer frisch, Bilder aus dem Speicher: so sind Artikel auch ohne Netz lesbar.
self.addEventListener("fetch",e=>{
  const r=e.request;if(r.method!=="GET")return;
  const own=new URL(r.url).origin===location.origin;
  if(r.destination==="image"){e.respondWith(caches.match(r).then(h=>h||fetch(r).then(s=>{const c=s.clone();if(s.ok||s.type==="opaque")caches.open(C).then(x=>x.put(r,c));return s})));return}
  if(!own)return;
  const key=r.url.split("?")[0];
  e.respondWith(fetch(r.url,{cache:"no-store"}).then(s=>{if(s.ok){const c=s.clone();caches.open(C).then(x=>x.put(key,c))}return s}).catch(()=>caches.match(key)));
});
