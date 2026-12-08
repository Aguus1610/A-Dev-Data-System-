const cdn='https://cdn.jsdelivr.net/npm/'
async function library(path,key){
  if(window[key])return window[key]
  await new Promise((resolve,reject)=>{
    const s=document.createElement('script')
    s.src=cdn+path;s.onload=resolve;s.onerror=()=>reject(Error('Revisá tu conexión y reintentá.'))
    document.head.append(s)
  })
  return window[key]
}
export async function excel(rows,events){
  const XLSX=await library('xlsx@0.18.5/dist/xlsx.full.min.js','XLSX')
  const book=XLSX.utils.book_new()
  function sheet(name,lines){
    const ws=XLSX.utils.aoa_to_sheet(lines)
    ws['!cols']=lines[0].map((_,i)=>({wch:Math.min(55,Math.max(14,...lines.map(row=>String(row[i]??'').length+3)))}))
    ws['!autofilter']={ref:ws['!ref']}
    XLSX.utils.book_append_sheet(book,ws,name)
  }
  const header=['Código','Producto','Categoría','Color','Talle','Unidades','Costo unitario','Costo total']
  const fields=r=>[r.code||'',r.name,r.category||'',r.color||'',r.size||'',r.qty,r.cost==null?null:r.cost/100,r.cost==null?null:r.cost*r.qty/100]
  sheet('Inventario',[header,...rows.map(fields)])
  sheet('Movimientos',[['Fecha','Origen','Referencia',...header],...events.flatMap(e=>e.items.map(r=>[new Date(e.date).toLocaleString('es-AR'),e.source,e.ref||'',...fields(r)]))])
  XLSX.writeFile(book,'Stock_Vision.xlsx')
}
export async function thumbnail(file){
  const bitmap=await createImageBitmap(file)
  const canvas=document.createElement('canvas'),ratio=Math.min(1,800/Math.max(bitmap.width,bitmap.height))
  canvas.width=bitmap.width*ratio;canvas.height=bitmap.height*ratio
  canvas.getContext('2d').drawImage(bitmap,0,0,canvas.width,canvas.height)
  bitmap.close()
  return canvas.toDataURL('image/jpeg',.8)
}
export async function readInvoice(file,progress){
  if(file.size>20*1024*1024)throw Error('Máximo 20 MB por documento.')
  let worker
  async function ocr(image){
    progress('Leyendo imagen en español…')
    const T=await library('tesseract.js@5.1.1/dist/tesseract.min.js','Tesseract')
    worker ||= await T.createWorker('spa')
    return (await worker.recognize(image)).data.text
  }
  try{
    if(!/\.pdf$/i.test(file.name)&&file.type!=='application/pdf')return await ocr(file)
    const base=cdn+'pdfjs-dist@4.10.38/build/'
    const pdfjs=await import(base+'pdf.min.mjs')
    pdfjs.GlobalWorkerOptions.workerSrc=base+'pdf.worker.min.mjs'
    const doc=await pdfjs.getDocument({data:await file.arrayBuffer(),isEvalSupported:false}).promise
    try{
      if(doc.numPages>20)throw Error('Dividí el PDF en documentos de hasta 20 páginas.')
      const pages=[]
      for(let n=1;n<=doc.numPages;n++){
        progress('Página '+n+' de '+doc.numPages)
        const page=await doc.getPage(n),content=await page.getTextContent()
        let text='',y
        for(const item of content.items){
          if(!item.str)continue
          if(y!=null&&Math.abs(item.transform[5]-y)>3)text+='\n'
          text+=item.str+' ';y=item.transform[5]
        }
        if(text.trim().length<30||!/\d[.,]\d{2}/.test(text)){
          const box=page.getViewport({scale:1})
          const viewport=page.getViewport({scale:Math.min(2.5,2600/Math.max(box.width,box.height))})
          const c=document.createElement('canvas');c.width=viewport.width;c.height=viewport.height
          await page.render({canvasContext:c.getContext('2d'),viewport}).promise
          text=await ocr(c)
        }
        pages.push(text)
      }
      return pages.join('\n')
    }finally{await doc.destroy()}
  }finally{await worker?.terminate()}
}
