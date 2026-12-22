'use strict';
// Start with browser execution and registered listeners, never CommonJS exports or tests.
const {parse}=require('acorn'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
function unreachable(source){
 const tree=parse(source,{ecmaVersion:2024,sourceType:'script'}),defs=new Map(),roots=[];
 for(const item of tree.body){
  if(item.type==='FunctionDeclaration')defs.set(item.id.name,item.body);
  else if(item.type==='VariableDeclaration'){
   for(const v of item.declarations){
    if(v.id.type==='Identifier'&&['ArrowFunctionExpression','FunctionExpression'].includes(v.init?.type))defs.set(v.id.name,v.init);
    else roots.push(v.init);
   }
  }else if(!/^if\s*\(typeof module\s*!==/.test(source.slice(item.start,item.end)))roots.push(item);
 }
 const live=new Set();
 function visit(n){
  if(!n||typeof n!=='object')return;
  if(n.type==='Identifier'&&defs.has(n.name)&&!live.has(n.name)){
   live.add(n.name);visit(defs.get(n.name));
  }
  for(const [k,v] of Object.entries(n)){
   if(!n.computed&&(k==='property'&&n.type==='MemberExpression'||k==='key'&&n.type==='Property'))continue;
   if(k==='id'||k==='params')continue;
   visit(v);
  }
 }
 visit(roots);
 return [...defs.keys()].filter(k=>!live.has(k));
}
assert.deepEqual(unreachable("function f(){g()}const g=()=>f();if(typeof module!=='undefined')module.exports={f}; let a={f:1};a.g()"),['f','g']);
assert.deepEqual(unreachable("const f=()=>0;document.addEventListener('click',f)"),[]);
const files=require('../../src/templates/entries.json').scripts;
const js=files.map(f=>fs.readFileSync(path.join(__dirname,'../../dist',f),'utf8')).join('\n;\n');
assert.deepEqual(unreachable(js),[],'Unreachable functions in client scripts');
console.log('Client entry points OK',files.length);
