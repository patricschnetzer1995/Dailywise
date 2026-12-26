const C="dailywise-7";
const THEMEN=["geschichte","schweiz","politik","wirtschaft","geografie","persoenlichkeiten","natur","klima","koerper","essen","psychologie","religion","technik","ki","wissenschaft","weltall","kunst","musik","sprache","sport"];
const CORE=["./","articles.json","tage.json","art/welt.svg","icon-192.png","fonts/inter.woff2","fonts/serif.woff2",...THEMEN.map(t=>`art/thema-${t}.webp`)].map(p=>new URL(p,self.registration.scope).href);
self.addEventListener("install",e=>{self.skipWaiting();e.waitUntil(caches.open(C).then(c=>c.addAll(CORE.map(u=>new Request(u,{cache:"reload"})))).catch(()=>{}))});
self.addEventListener("activate",e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith("dailywise-")&&x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
const put=(k,s)=>{if(s.ok){const c=s.clone();caches.open(C).then(x=>x.put(k,c))}return s};
self.addEventListener("fetch",e=>{
  const r=e.request;if(r.method!=="GET"||new URL(r.url).origin!==location.origin)return;
  // Ton direkt aus dem Netz: Safari braucht dafür Teilantworten.
  if(r.destination==="audio"||r.headers.has("range")||/\/(audio|video)\//.test(r.url)||r.destination==="video")return;
  // Bilder und Schriften aus dem Speicher: sofort da und ohne Netz lesbar.
  if(r.destination==="image"||r.destination==="font"){e.respondWith(caches.match(r).then(h=>h||fetch(r).then(s=>put(r,s))));return}
  // Texte frisch aus dem Netz. Dauert das zu lange, zuerst der letzte Stand.
  const key=r.url.split(/[?#]/)[0],net=fetch(key,{cache:"no-store"}).then(s=>put(key,s));net.catch(()=>{});
  const alt=()=>caches.match(key);
  e.respondWith(Promise.race([net,new Promise(ok=>setTimeout(()=>alt().then(h=>ok(h||net)),2500))]).catch(()=>alt().then(h=>h||Response.error())));
});
