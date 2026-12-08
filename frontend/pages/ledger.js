// Each IndexedDB record is an immutable receipt. Stock is projected from receipts.
export function cents(value) {
  const s=String(value).trim().replace(/[$\s]/g,'').replace(/\.(?=\d{3}(?:[.,]|$))/g,'').replace(',','.')
  if(!/^\d{1,10}(\.\d{1,2})?$/.test(s)) throw Error('Revisá los importes. Usá hasta dos decimales.')
  const [n,d='']=s.split('.')
  return Number(n)*100+Number(d.padEnd(2,'0'))
}
export function parse(text){
  const rows=[]
  for(const line of text.split(/\r?\n/)){
    const m=line.trim().match(/^(\d+)(?:[.,]0+)?\s+(.+?)\s+\$?\s*([\d.,]+)\s+\$?\s*([\d.,]+)$/)
    if(!m)continue
    const parts=m[2].match(/^([^\s-]+)\s*-\s*(.+)$/)
    const name=parts?.[2]||m[2]
    rows.push({qty:m[1],code:parts?.[1]||'',name,cost:m[3],amount:m[4],include:!/\b(env[ií]o|flete|descuento|iva|percepci[oó]n|gastos)\b/i.test(name)})
  }
  return rows
}
export function validate(rows){
  if(!rows.length)throw Error('Seleccioná al menos un producto.')
  return rows.map(r=>{
    if(!r.name.trim()||!Number.isSafeInteger(+r.qty)||+r.qty<1||+r.qty>999999)throw Error('Completá nombre y cantidad entera positiva en cada renglón.')
    const cost=r.cost?.trim()?cents(r.cost):null
    if(r.amount?.trim()&&(cost===null||cost*Number(r.qty)!==cents(r.amount)))throw Error('Revisá cantidad × costo e importe de '+r.name)
    return {...r,name:r.name.trim(),qty:+r.qty,cost}
  })
}
export function inventory(events){
  const map=new Map()
  for(const event of [...events].sort((a,b)=>a.date-b.date))for(const item of event.items){
    const id=JSON.stringify([item.code,item.name,item.category,item.color,item.size].map(v=>(v||'').trim().toLowerCase()))
    const old=map.get(id)
    map.set(id,{...item,cost:item.cost??old?.cost??null,photo:item.photo||old?.photo,qty:(old?.qty||0)+item.qty})
  }
  return [...map.values()]
}
export function openDB(name){
  return new Promise((resolve,reject)=>{
    const req=indexedDB.open(name,1)
    req.onupgradeneeded=()=>req.result.createObjectStore('outbox',{keyPath:'id'})
    req.onsuccess=()=>resolve(req.result)
    req.onerror=()=>reject(req.error)
  })
}
export async function movements(event){
  const previous=await read('asv')
  return previous.concat(await read('stock-vision-pages',event))
}
async function read(name,event){
  const db=await openDB(name)
  return new Promise((resolve,reject)=>{
    const tx=db.transaction('outbox',event?'readwrite':'readonly')
    const store=tx.objectStore('outbox')
    if(event)store.add({id:event.id,localMovement:event})
    const read=store.getAll()
    tx.onabort=()=>{db.close();reject(Error(tx.error?.name==='ConstraintError'?'La factura o el registro ya existe.':'No se guardó. Revisá el espacio disponible.'))}
    tx.oncomplete=()=>{
      db.close()
      resolve(read.result.flatMap(op=>op.localMovement?[op.localMovement]:op.url==='/api/products'&&op.body?.variants?[{id:op.id,date:op.createdAt,source:'Captura anterior',items:op.body.variants.map(v=>({...v,name:op.body.name,category:op.body.category,qty:v.quantity,cost:null}))}]:[]))
    }
  })
}
