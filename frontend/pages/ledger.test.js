import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {parse,validate,inventory,cents} from './ledger.js'
import {excel} from './files.js'
test('Factura de referencia sin gastos',()=>{
  const rows=parse(readFileSync(new URL('../../tests/fixtures/test_factura_001.txt',import.meta.url),'utf8'))
  assert.equal(rows.length,19)
  assert.equal(validate(rows.filter(r=>r.include)).reduce((n,r)=>n+r.qty,0),28)
  assert.equal(rows[1].code,'01710800')
})
test('Importes y cantidades',()=>{
  assert.equal(cents('1.234,50'),123450)
  assert.throws(()=>validate([{name:'Camisa',qty:'3',cost:'3',amount:'8'}]))
  assert.throws(()=>validate([{name:'Camisa',qty:''}]))
})
test('Acumula variantes iguales y mantiene la imagen',()=>{
  const item={name:'Top',size:'M',qty:2}
  const rows=inventory([{date:1,items:[{...item,photo:'imagen'}]},{date:2,items:[item,{...item,size:'L'}]}])
  assert.deepEqual(rows.map(r=>r.qty),[4,2])
  assert.equal(rows[0].photo,'imagen')
})
test('Excel incluye movimientos, códigos de texto e importes numéricos',async()=>{
  let book
  global.window={XLSX:{utils:{book_new:()=>({}),aoa_to_sheet:lines=>({lines}),book_append_sheet:(b,s,n)=>b[n]=s},writeFile:b=>book=b}}
  const items=[{name:'Top',qty:3,code:'001',cost:1234}]
  await excel(items,[{date:1,items}])
  assert.equal(book.Inventario.lines[1][0],'001')
  assert.equal(book.Movimientos.lines[1].at(-1),37.02)
})
