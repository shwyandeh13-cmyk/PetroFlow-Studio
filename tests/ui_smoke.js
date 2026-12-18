// Lightweight Node smoke test: exercises all view templates against actual
// generated model results, without claiming an actual browser/pixel test.
const fs=require("fs"),vm=require("vm"),assert=require("assert");
const elements={};
function element(selector){return elements[selector]??={textContent:"",innerHTML:"",className:"",style:{},dataset:{},addEventListener(){},classList:{toggle(){}}}}
const context={console,structuredClone,document:{querySelector:element,querySelectorAll:()=>[],addEventListener(){}},
  window:{addEventListener(){}},fetch:()=>new Promise(()=>{}),requestAnimationFrame:()=>{},setTimeout(){},clearTimeout(){},
  sample:JSON.parse(fs.readFileSync("outputs/study.json","utf8")),scenario:JSON.parse(fs.readFileSync("outputs/scenario.json","utf8")),
  bench:[{check:"Example",computed:1,reference:1,unit:"unit",pass:true}],getContent:()=>element("#content").innerHTML,assert};
vm.createContext(context);
const source=fs.readFileSync("web/app.js","utf8");
vm.runInContext(source+`
cfg=structuredClone(scenario);defaults=structuredClone(scenario);study=sample;validation=bench;solvedConfig=cfg;
for(const t of Object.keys(names)){tab=t;render();assert(getContent().length>1000,t);console.log("Rendered:",t);}
units="field";tab="overview";render();assert(getContent().includes("psig"));
const test=parseCSV('name,length\\r\\n"hill, A",100');
assert(test[0].name==="hill, A");assert(test[0].length==="100");
assert(csv([{a:"x,y",b:3}]).includes('"x,y"'));
console.log("UI template and CSV checks passed.");
`,context);
