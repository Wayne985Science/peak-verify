// Minimal offline harness for the inline page script. Does not emulate layout.
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {runInNewContext} from "node:vm";
import test from "node:test";
import {execFileSync} from "node:child_process";
const load = path => readFileSync(new URL("../"+path,import.meta.url),"utf8");
const html=load("PeakVerify.html");
class Element {
  constructor(){this.value="";this.children=[];this.style={};this.dataset={};}
  append(child){this.children.push(child);}
  replaceChildren(...nodes){this.children=nodes;this.value=nodes[0]?.value??"";}
  setAttribute(name,value){this[name]=value;}
  set selectedIndex(i){this.value=this.children[i].value;}
  click(){this.onclick();}
}
class Option {constructor(text,value){this.text=text;this.value=value;}}
const dom={};
for (const m of html.matchAll(/<[^<>]+?\sid="([^"]+)"[^<>]*>/g)){
  dom[m[1]]=new Element();
  dom[m[1]].value=m[0].match(/value="([^"]+)"/)?.[1]??"";
}
const nav=["batch","measure","units"].map(id=>Object.assign(new Element(),{dataset:{id}}));
const document={
  getElementById:id=>dom[id],createElement:()=>new Element(),createElementNS:()=>new Element(),
  querySelectorAll:q=>q==="nav button"?nav:[]
};
const context={document,Option};
runInNewContext(html.split("<script>")[1].split("</script>")[0],context);
test("defaults and example",()=>{
  assert.equal(dom.state.textContent,"4 / 4 筆相符");
  assert.equal(dom.ratio.textContent,"10 ± 0.1");
  assert.equal(dom.scaled.textContent,"20 m/s");
  assert.equal(dom.csv.value,load("examples/load.csv").trim());
});
test("decimal tolerance is inclusive",()=>{
  assert.ok(context.match("2000","100","20.005"));
  assert.ok(!context.match("2000","100","20.005000000000000001"));
  assert.ok(context.match("-1.5e2","10","-15.005"));
});
test("bad example points to A3; editing disables export",()=>{
  dom.typo.click();
  assert.equal(dom.rows.children[2].className,"bad");
  assert.equal(dom.state.textContent,"3 / 4 筆相符");
  dom.csv.oninput();assert.ok(dom.export.disabled);
  dom.csv.value="invalid";dom.check.click();assert.equal(dom.rows.children.length,0);
});
test("switch panels, swap, guard against zero denominator",()=>{
  nav[2].click();assert.ok(dom.batch.hidden);assert.ok(!dom.units.hidden);
  dom.swap.click();assert.equal(dom.scaled.textContent,"259.2 km/h");
  dom.b.value="0";dom.calc.click();assert.match(dom.ratio.textContent,/分母/);
});
test("offline CSV import",async()=>{
  const file={size:200,text:async()=>load("examples/load.csv")};
  await dom.file.onchange({target:{files:[file]}});
  assert.equal(dom.state.textContent,"4 / 4 筆相符");
});
test("compare JavaScript with independent Python CLI implementation",()=>{
  const raw=load("examples/typo.csv");
  const py=execFileSync(process.env.PYTHON||"python",["-c",
    "import sys,json; from peakverify.audit import analyze; print(json.dumps(analyze(sys.stdin.buffer.read())['rows']))"],{input:raw});
  const rows=JSON.parse(py);
  context.read(raw).forEach((v,i)=>{
    assert.equal(v.passed,rows[i].passed);
    assert.equal(v.expected,Number(rows[i].expected_MPa));
    assert.ok(Math.abs(v.uncertainty-Number(rows[i].u_MPa))<1e-11);
  });
});
