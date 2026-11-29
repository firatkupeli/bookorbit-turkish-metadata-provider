// Real editor helpers and export-state code; independent of the browser locale.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import vm from 'node:vm';

const dates=await readFile(new URL('../app/static/dates.js',import.meta.url),'utf8');
const editor=await readFile(new URL('../app/static/app.js',import.meta.url),'utf8');
const inputs=new Map();
const context=vm.createContext({document:{getElementById(id){
  if(!inputs.has(id))inputs.set(id,{value:'',checked:false});return inputs.get(id);
}}});
vm.runInContext(dates,context);
const d=context.KunyeDates;
for(const value of ['2025','2025-02','2025-02-27','27.02.2025','29.02.2024','0101-01-01T00:00:00+00:00','2025-02-27T18:30:12.123+03:00',''])assert.equal(d.error(value),'',value);
for(const value of ['0000','2025-13','31.02.2025','29.02.2025','01.01.25','2025-02-27T25:00Z','2025-02-27T12:60Z','2025-02-27T12:00+24:00'])assert.notEqual(d.error(value),'',value);
assert.equal(d.short('0101-01-01T00:00:00+00:00'),'01.01.0101');
assert.equal(d.calendar('27.02.2025'),'2025-02-27');
assert.equal(d.calendar('2025'),'');
vm.runInContext(editor.slice(0,editor.indexOf("$('send-reader').addEventListener")),context);
vm.runInContext(`current={metadata:{published_date:'0101-01-01T00:00:00+00:00'}};setInput('published_date',original('published_date'));`,context);
assert.equal(inputs.get('published_date').value,'01.01.0101');
// Showing a short date does not strip timezone or precision from Keep or unedited Use.
for(const use of [false,true]){
  vm.runInContext(`choices.published_date.use=${use};`,context);
  const result=JSON.parse(vm.runInContext('JSON.stringify(exportOptions())',context));
  assert.equal(result.metadata.published_date,'0101-01-01T00:00:00+00:00');
  assert.equal(result.preserve_published_date,!use);
}
inputs.get('published_date').value='27.02.2025';
vm.runInContext('choices.published_date.manual=true;choices.published_date.use=true;',context);
assert.equal(vm.runInContext('metadata().published_date',context),'27.02.2025');
console.log('Date helpers and actual editor Keep/Use serialization passed.');
