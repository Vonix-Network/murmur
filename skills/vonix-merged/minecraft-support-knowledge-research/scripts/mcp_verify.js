// mcp_verify.js — verify vonix_* retrieval through the LIVE signed loopback MCP.
// Place in /var/www/VenaryService/server (so require('pg') resolves if extended).
// Run: VELT_HMAC_KEY=$(sudo -u postgres psql -d venary_beta -tAc "SELECT hmac_key_current FROM velt_mcp_config WHERE tenant_id='00000000-0000-0000-0000-000000000001'") node mcp_verify.js
const crypto = require('crypto');
const BASE = 'http://127.0.0.1:3199/mcp/velt';
const KEY = process.env.VELT_HMAC_KEY;
if (!KEY) { console.error('missing VELT_HMAC_KEY'); process.exit(2); }

function sha256Hex(b){ return crypto.createHash('sha256').update(b).digest('hex'); }
function hmacHex(k,m){ return crypto.createHmac('sha256',k).update(m).digest('hex'); }

async function call(tool,args){
  const ts=Date.now().toString();
  const body=Buffer.from(JSON.stringify(args));
  const fullPath=`/mcp/velt/tool/${tool}`;
  const canonical=`POST\n${fullPath}\n${sha256Hex(body)}\n${ts}`;
  const sig=hmacHex(KEY,canonical);
  const headers={'Content-Type':'application/json','x-velt-signature':sig,'x-velt-timestamp':ts};
  const r=await fetch(BASE+`/tool/${tool}`,{method:'POST',headers,body});
  const txt=await r.text();
  if(!r.headers.get('content-type')||!r.headers.get('content-type').includes('application/json')){
    return {_error:`HTTP ${r.status}`,_raw:txt.slice(0,200)};
  }
  try { return JSON.parse(txt); } catch(e){ return {_error:'parse',_raw:txt.slice(0,200)}; }
}

// Edit this list to whatever you just seeded. Use NATURAL single-concept queries.
const qs=[
  'limestone Isle of Berk generate naturally',
  'Night Fury variants',
  'Dragon Whistle IoB Addons',
  'Gronckle Iron Ore where',
  'Speed Stinger spawn biome',
  'biggest alpha dragon Bewilderbeast',
  'FTB Architects Exodus norse mythology',
  'Liminal Industries Minecraft version',
  'Sunlit Cobblemon starter',
  'Ice Tail Spike',
  "Nature's Compass find biome",
  'Leafs Variants baby serum dragon'
];
(async()=>{
  for(const q of qs){
    const res=await call('vonix_wiki_search',{query:q,limit:3});
    const hits=(res?.data?.results||[]).map(r=>`${r.slug}`).slice(0,3);
    console.log('Q:',q,'\n  wiki->',hits.length?hits.join(' | '):'(none)');
    const f=await call('vonix_faq_search',{query:q,limit:3});
    const fh=(f?.data?.results||[]).map(r=>`#${r.id} ${r.question.slice(0,60)}`).slice(0,3);
    console.log('  faq->',fh.length?fh.join(' | '):'(none)');
    console.log('');
  }
})().catch(e=>{console.error('ERR',e);process.exit(1);});
