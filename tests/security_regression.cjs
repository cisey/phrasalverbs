'use strict';
// No network or browser dependencies: execute the actual index consumer in a
// strict sink-recording DOM fixture. Browser integration remains design_smoke.py.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const root = path.join(__dirname, '..');
const read = name => fs.readFileSync(path.join(root,name),'utf8');
const home = read('index.html');
const game = read('oyun/index.html');
const search = read('assets/js/search.js');
const index = JSON.parse(read('index.json'));
const inline = str => [...str.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]).find(t=>t.includes('function safeWordUrl'));
const extract = (source,name) => {
  const start = source.indexOf('function '+name+'(');
  const tail = source.slice(start);
  // Both checked functions end in a catch(return empty) and closing function.
  const match = tail.match(/^(function [\s\S]+?catch\s*\{\s*return\s*["']{2};?\s*\}\s*\})/);
  assert.ok(match, name);
  return vm.runInNewContext('('+match[1]+')',{URL});
};
const fixture = [
 'javascript:/*/phrasal-verbs/example/*/0',
 'data:text/html,/phrasal-verbs/example/',
 'https://phrasalverb.org.evil.invalid/phrasal-verbs/example/',
 'https://phrasalverb.org@evil.invalid/phrasal-verbs/example/',
 'http://phrasalverb.org/phrasal-verbs/example/',
 'https://phrasalverb.org/phrasal-verbs/a%2Fb/',
 'https://phrasalverb.org/phrasal-verbs/example/?next=1',
 'https://phrasalverb.org/phrasal-verbs/example/#fragment',
 'https://phrasalverb.org/phrasal-verbs/../elsewhere/',
 '//phrasalverb.org/phrasal-verbs/example/',
 'https://phrasalverb.org:444/phrasal-verbs/example/',
 'https://phrasalverb.org/phrasal-verbs/abc/"',
 null, {}, 5
];
test('actual home and game allow only canonical word URLs and keep all 4,418 current words',()=>{
 for(const s of [home,game]){
  const fn=extract(s,'safeWordUrl');
  for(const u of fixture) assert.equal(fn(u),'',String(u));
  assert.equal(fn('https://phrasalverb.org/phrasal-verbs/hakkimizda/'),'');
  assert.equal(index.filter(x=>fn(x.permalink)).length,4418);
 }
});
test('full search asset also rejects noncanonical destinations and keeps all current links',()=>{
 const fn=extract(search,'safeSearchUrl');
 for(const u of fixture) assert.equal(fn(u),'',String(u));
 assert.equal(index.filter(x=>fn(x.permalink)).length,index.length);
 assert.ok(search.includes('o.href=url'));
 assert.ok(search.includes('const url=safeSearchUrl(i.item?.permalink);if(!url'));
});
test('actual site home renders title/meaning as literal text and safe URL, rejects unsafe records', async()=>{
 const elements = new Map(); let listener, searchable;
 class El {
  constructor(tag='div'){this.tag=tag; this.children=[]; this.style={};this._text='';this.listeners={};}
  addEventListener(type,cb){this.listeners[type]=cb;}
  set textContent(t){this._text=String(t);this.children=[];}
  get textContent(){return this._text;}
  set innerHTML(t){assert.ok(t === '' || t.includes('Sonuç bulunamadı.'), 'Unexpected markup sink '+t);this.children=[];}
  append(...children){this.children.push(...children);}
  replaceChildren(...children){this.children=children;}
  removeAttribute(name){delete this[name];}
 }
 const get=id=>{if(!elements.has(id))elements.set(id,new El());return elements.get(id);};
 const record={title:'Find <mark data-marker="title">me</mark>',description:'Meaning <mark data-marker="meaning">literal</mark>',summary:'',permalink:'https://phrasalverb.org/phrasal-verbs/find-out/'};
 const invalid=[...fixture].map(permalink=>({title:'Unsafe',description:'bad',permalink}));
 const document={getElementById:get,createElement:t=>new El(t),addEventListener:(t,f)=>{if(t==='DOMContentLoaded')listener=f;},querySelector:()=>({contains:()=>true})};
 function Fuse(data){searchable=data;this.search=()=>data.map(item=>({item}));}
 const context={document,URL,Fuse,fetch:async()=>({json:async()=>[record,...invalid]}),Math,Date,Error};
 vm.runInNewContext(inline(home),context);
 listener();
 await new Promise(r=>setImmediate(r));
 assert.equal(searchable.length,1);assert.equal(searchable[0],record);
 assert.equal(get('daily-pv-meaning').textContent,record.description);
 assert.equal(get('daily-pv-title').textContent,record.title);
 assert.equal(get('daily-pv-link').href,record.permalink);
 get('home-search-input').value='find';get('home-search-input').listeners.input();
 const card=get('home-search-results').children[0];
 assert.equal(card.href,record.permalink);
 assert.equal(card.children[0].textContent,record.title);
 assert.equal(get('home-search-results').children.length,1);
});
test('actual game source keeps text sink, checks selected navigation and parses as JS',()=>{
 new vm.Script(inline(game));
 assert.ok(game.includes('hintEl.textContent = maskHint'));
 assert.ok(game.includes("str.replace(/</g, '&lt;').replace(/>/g, '&gt;')"));
 assert.equal((game.match(/detailLink\.href = url/g)||[]).length,2);
 assert.ok(game.includes('!safeWordUrl(item.permalink)'));
});
