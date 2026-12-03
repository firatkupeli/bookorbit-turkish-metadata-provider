import assert from 'node:assert/strict';
import {packWork, readWork, writeWork, deleteWork} from '../app/static/work-store.js';

const names = ['title','authors','translators','publisher','series_name','series_index','isbn','published_date','language','tags','description'];
const fields = Object.fromEntries(names.map(key => [key, {value:key === 'title' ? 'Elle başlık' : '',choice:{use:true,manual:true,offered:false}}]));
const original = new File(['unchanged original'], 'Şehit.kepub.epub', {type:'application/epub+zip'});
const cover = new Blob(['manual image'], {type:'image/png'});
const model = {items:[{id:'first', file:original, checked:true, stage:'ready',
  repairFile:new Blob(['repaired original']),repairSummary:'2 dosyada 5 düzeltme',skipped:true,
  current:{metadata:{title:'Özgün',authors:['İpek'],translators:[],tags:['Roman']},epub_version:'3.0',input_format:'kepub'},
  editor:{fields, selected:null, manualCover:cover,coverCandidate:'manual',coverUsed:true,
    outputFormat:'kepub',search:{source:'auto'}, prepared:{blob:new Blob(['private output'])},
    coverUrl:'blob:obsolete', mailCode:'123456', token:'secret'}
}],activeId:'first',view:'send',target:'kindle',query:'ipek',filter:'ready',
  batch:{emptyOnly:true,fields:['publisher','description']},smtp_password:'never save',mailRecipient:'private@example.org'};
const snapshot = packWork(structuredClone(model));
assert.equal(snapshot.items[0].fileName, original.name);
assert.equal(await snapshot.items[0].file.text(), 'unchanged original');
assert.equal(await snapshot.items[0].editor.manualCover.text(), 'manual image');
assert.equal(await snapshot.items[0].repairFile.text(),'repaired original');
assert.equal(snapshot.items[0].skipped,true);
assert.equal(snapshot.items[0].editor.fields.title.value, 'Elle başlık');
assert.equal(snapshot.query, 'ipek');
assert.equal(snapshot.filter, 'ready');
assert.equal(snapshot.batch.emptyOnly, true);
assert.deepEqual(snapshot.items[0].current.metadata.tags,['Roman']);
assert.equal(snapshot.schema,3);
const legacy=structuredClone(model);legacy.schema=1;
delete legacy.items[0].current.metadata.tags;delete legacy.items[0].editor.fields.tags;
const migrated=packWork(legacy);
assert.equal(migrated.items[0].current.metadata.tags,null,'Legacy tags must be recovered from the original file, never assumed empty');
assert.equal(migrated.items[0].editor.fields.tags.choice.use,false);
const serialized = JSON.stringify(snapshot);
for (const privateValue of ['secret','123456','private@example.org','smtp_password','blob:obsolete','prepared']) {
  assert.equal(serialized.includes(privateValue), false, privateValue);
}
assert.throws(() => packWork({...snapshot,schema:999}));
assert.throws(() => packWork({...snapshot,items:[...snapshot.items,...snapshot.items]}));
assert.throws(() => packWork({...snapshot,items:[{...snapshot.items[0],editor:{...snapshot.items[0].editor,manualCover:null}}]}));
assert.throws(() => packWork({...snapshot,items:[{...snapshot.items[0],editor:{...snapshot.items[0].editor,selected:{url:'https://untrusted.invalid/book'}}}]}));

// A write request can succeed and its enclosing transaction still abort (quota, storage failure).
// Model that browser behavior, including atomic preservation of the previous record.
function database() {
  let stored, closed=0;
  const factory={abortWrite:false,requestObserved:null,open() {
    const request={};
    queueMicrotask(() => {
      request.result={close(){closed++;},transaction(_store,mode){
        const tx={};
        tx.objectStore=()=>({get:()=>operate('get'),put:value=>operate('put',value),delete:()=>operate('delete')});
        function operate(kind,value) {
          const operation={};
          queueMicrotask(() => {
            operation.result=kind==='get' ? structuredClone(stored) : undefined;
            operation.onsuccess();
            factory.requestObserved?.();
            setImmediate(() => {
              if(mode==='readwrite' && factory.abortWrite){tx.error=new DOMException('Disk full','QuotaExceededError');tx.onabort();}
              else {
                if(kind==='put')stored=structuredClone(value);
                if(kind==='delete')stored=undefined;
                tx.oncomplete();
              }
            });
          });
          return operation;
        }
        return tx;
      }};
      request.onsuccess();
    });
    return request;
  }};
  return {factory,closed:()=>closed};
}
const db=database();
assert.equal(await readWork(db.factory), null);
let settled=false;
db.factory.requestObserved=()=>assert.equal(settled,false,'Request success must not report the work saved');
const writing=writeWork(model,db.factory).then(value=>{settled=true;return value;});
await writing;
db.factory.requestObserved=null;
assert.equal((await readWork(db.factory)).items.length,1);
db.factory.abortWrite=true;
await assert.rejects(writeWork({...model,query:'replacement'},db.factory),{name:'QuotaExceededError'});
assert.equal((await readWork(db.factory)).query,'ipek','Failed replacement must preserve the previous work');
db.factory.abortWrite=false;
await deleteWork(db.factory);
assert.equal(await readWork(db.factory),null);
assert.equal(db.closed(),7,'Every transaction must close its connection');
await assert.rejects(readWork(null));
console.log('Work snapshots, cover/original bytes, excluded secrets, invalid records and atomic transaction failures passed.');
