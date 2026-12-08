import {createRoot} from 'react-dom/client'
import {useState,useEffect,useRef} from 'react'
import {VariantMatrix} from '../src/VariantMatrix.tsx'
import {emptyMatrix,toVariants} from '../src/variants.ts'
import {movements,inventory,parse,validate} from './ledger.js'
import {thumbnail,excel,readInvoice} from './files.js'

const actions=['Fotografiar producto','Escanear factura','Importar fotografías','Registrar manualmente','Consultar inventario','Exportar Excel']
const blank=()=>({name:'',code:'',category:'',color:'',size:'',qty:'',cost:'',include:true})
const money=n=>n==null?'Sin costo cargado':(n/100).toLocaleString('es-AR',{style:'currency',currency:'ARS'})
function Fields({row,change,mode}){
  const field=(k,label,numeric=false)=><label>{label}<input value={row[k]??''} inputMode={numeric?'decimal':'text'} onChange={e=>change({...row,[k]:e.target.value})}/></label>
  return <div className="fields">
    {field('name','Producto')}{field('code','Código')}{field('category','Categoría')}{field('cost','Costo unitario ($)',true)}
    {mode!==3&&<>{field('color','Color')}{field('size','Talle')}{field('qty','Cantidad',true)}</>}
    {mode===1&&field('amount','Importe ($)',true)}
  </div>
}
function Camera({load,busy}){
  const ref=useRef(null)
  const [active,start]=useState(false),[ready,setReady]=useState(false),[error,fail]=useState('')
  useEffect(()=>{
    if(!active)return
    let stream,closed=false
    const stop=()=>stream?.getTracks().forEach(track=>track.stop())
    navigator.mediaDevices.getUserMedia({video:{facingMode:'environment'}}).then(s=>{
      stream=s
      if(closed)stop()
      else ref.current.srcObject=s
    }).catch(()=>{if(!closed){fail('No se pudo acceder a la cámara. Podés elegir un archivo.');start(false)}})
    return ()=>{closed=true;stop()}
  },[active])
  function take(){
    const video=ref.current,c=document.createElement('canvas')
    c.width=video.videoWidth;c.height=video.videoHeight
    c.getContext('2d').drawImage(video,0,0)
    c.toBlob(blob=>{if(blob)load([blob])},'image/jpeg',.9)
    start(false);setReady(false)
  }
  if(!navigator.mediaDevices?.getUserMedia)return null
  return active?<><video ref={ref} playsInline muted autoPlay onCanPlay={()=>setReady(true)}/><button disabled={!ready||busy} onClick={take}>Tomar foto</button></>:<><button disabled={busy} onClick={()=>{fail('');start(true)}}>Abrir cámara</button>{error&&<p>{error}</p>}</>
}
function Entry({mode,save,busy,run}){
  const [items,set]=useState(mode===3?[blank()]:[])
  const [matrix,setMatrix]=useState(emptyMatrix)
  const [text,setText]=useState(''),[ref,setRef]=useState(''),[progress,status]=useState('')
  const [key]=useState(()=>crypto.randomUUID())
  const invoice=mode===1,manual=mode===3
  const load=files=>run(async()=>{
    try{
      if(invoice){
        status('Procesando…')
        const raw=await readInvoice(files[0],status)
        setText(raw);set(parse(raw));setRef('')
      }else{
        const batch=[]
        for(const f of files){
          status('Preparando foto '+(batch.length+1)+' de '+files.length)
          batch.push({...blank(),photo:await thumbnail(f)})
        }
        set(old=>old.concat(batch))
      }
    }finally{status('')}
  })
  const confirm=()=>run(async()=>{
    if(invoice&&!ref.trim())throw Error('Ingresá proveedor y número de factura.')
    const selected=manual?toVariants(matrix).map(v=>({...items[0],...v,qty:v.quantity})):items.filter(i=>i.include)
    const rows=validate(selected)
    const id=invoice?'invoice:'+ref.trim().toLowerCase().replace(/\s+/g,' '):key
    await save({id,date:Date.now(),user:'local',source:actions[mode],ref:ref.trim(),items:rows})
  })
  return <>
    {mode===0&&<Camera load={load} busy={busy}/>}
    {!manual&&<label className="upload">{invoice?'Elegí una imagen o un PDF':mode===0?'Tomá una foto o elegí una imagen':'Seleccioná una o varias fotografías'}
      <input type="file" accept={invoice?'image/*,application/pdf':'image/*'} capture={mode===0?'environment':undefined} multiple={mode===2} disabled={busy} onChange={e=>{const files=Array.from(e.target.files);e.target.value='';if(files.length)load(files)}}/>
    </label>}
    {progress&&<p role="status">{progress}</p>}
    {invoice&&<>
      <label>Texto de la factura<textarea rows={5} value={text} placeholder="Pegá el texto o subí el documento" onChange={e=>setText(e.target.value)}/></label>
      <button disabled={busy||!text.trim()} onClick={()=>set(parse(text))}>Releer renglones del texto</button>
      <p>Revisá el texto y las cantidades. Desmarcá los gastos y agregá los productos que falten. Solo los renglones seleccionados sumarán stock.</p>
      <label>Proveedor y número de factura<input value={ref} onChange={e=>setRef(e.target.value)} placeholder="Proveedor · 0001-00012345"/></label>
      {text&&!items.length&&<p>No se detectaron productos. Podés agregarlos manualmente.</p>}
    </>}
    {items.map((row,i)=>{
      const change=r=>set(old=>old.map((x,j)=>j===i?r:x))
      return <article key={i}>
        {row.photo&&<img src={row.photo} alt={'Producto '+(i+1)}/>}
        {invoice&&<label><input type="checkbox" checked={row.include} onChange={()=>change({...row,include:!row.include})}/> Incluir renglón {i+1} · {row.name}</label>}
        {row.include&&<Fields row={row} mode={mode} change={change}/>}
        {manual?<><h3>Variantes y cantidades</h3><p>Agregá los colores y talles antes de completar las cantidades. Para un producto sin variantes, usá la fila Único.</p><VariantMatrix value={matrix} onChange={setMatrix}/></>:<button onClick={()=>set(items.filter((_,j)=>j!==i))}>Quitar</button>}
      </article>
    })}
    {invoice&&<button onClick={()=>set([...items,blank()])}>+ Agregar renglón</button>}
    {items.length>0&&<button disabled={busy} className="primary" onClick={confirm}>{invoice?'Confirmar factura y sumar stock':manual?'Guardar producto':'Guardar en inventario'}</button>}
  </>
}
function List({rows}){
  const [q,query]=useState('')
  const found=rows.filter(r=>[r.name,r.code,r.color,r.category,r.size].join(' ').toLowerCase().includes(q.trim().toLowerCase()))
  return <><input type="search" placeholder="Buscar producto, código, categoría, color o talle" value={q} onChange={e=>query(e.target.value)}/>
    {!found.length&&<p>Sin resultados.</p>}
    {found.map((r,i)=><article className="product" key={i}>
      {r.photo&&<img alt={r.name} src={r.photo}/>}
      <div><strong>{r.name}</strong><br/>{[r.code,r.category,r.color,r.size].filter(Boolean).join(' · ')}<br/>{money(r.cost)}</div><b>{r.qty} u.</b>
    </article>)}</>
}
function Pages(){
  const [mode,go]=useState(-1),[events,setEvents]=useState([]),[busy,lock]=useState(false),[error,fail]=useState(''),[notice,info]=useState('')
  async function run(fn){if(busy)return;lock(true);fail('');info('');try{await fn()}catch(e){fail(e.message||'No se pudo completar la operación.')}finally{lock(false)}}
  useEffect(()=>{void run(async()=>setEvents(await movements()))},[])
  const rows=inventory(events)
  const save=async event=>{setEvents(await movements(event));go(4);info('Registro guardado en este navegador.')}
  const choose=i=>{fail('');info('');go(i)}
  const download=()=>run(async()=>{const data=await movements();await excel(inventory(data),data);info('Archivo Excel generado.')})
  return <main>
    {mode!==-1&&<button disabled={busy} onClick={()=>choose(-1)}>← Inicio</button>}
    <h1>{actions[mode]||'Stock Vision'}</h1>
    <p>{rows.length} variantes · {rows.reduce((n,r)=>n+r.qty,0)} unidades</p>
    {notice&&<p role="status">{notice}</p>}
    {mode===-1?<><div className="grid">{actions.map((a,i)=><button key={a} disabled={busy} onClick={()=>i===5?download():choose(i)}>{a}</button>)}</div>
      <p className="note">Modo local. Los registros y fotos se guardan solo en este navegador. Exportá el Excel antes de borrar los datos del sitio. El archivo incluye el inventario y los movimientos, sin fotos.</p></>:
      mode===4?<><button disabled={busy} onClick={download}>Exportar Excel</button><List rows={rows}/></>:<Entry mode={mode} save={save} run={run} busy={busy}/>}
    {error&&<p role="alert">{error}</p>}
  </main>
}
createRoot(document.getElementById('root')).render(<Pages/>)
