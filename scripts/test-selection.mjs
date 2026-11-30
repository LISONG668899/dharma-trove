import { test } from 'node:test'
import assert from 'node:assert/strict'
import { sentenceBounds } from '../docs/.vitepress/theme/selection.ts'
import { TIBETAN_COLLECTIONS, isTibetanCanonAsset } from '../lib/tibetan-collections.js'
import { onRequestPost } from '../functions/api/translate-text.js'

const a = 'བོད་ཀྱི་ཆོས་དང་སེམས།'
const b = 'བྱང་ཆུབ་སེམས་།།'
const c = 'བདེ་བར་ཤོག༔'
const full = a + ' ' + b + ' ' + c
function expand(s, part) {
  const start = s.indexOf(part)
  assert.notEqual(start, -1)
  const [x,y] = sentenceBounds(s,start,start+part.length)
  assert.ok(x <= start && y >= start+part.length)
  return s.slice(x,y).trim()
}
test('expand a single syllable to the full punctuation-delimited unit', () => {
  assert.equal(expand(full, 'ཀྱི'), a)
  assert.equal(expand(full, 'ཆུབ'), b)
})
test('preserve multiple selected units, include the paired shad', () => {
  assert.equal(expand(full, 'སེམས། བྱང་'), a + ' ' + b)
  assert.equal(expand(full, 'བྱང་ཆུབ་སེམས་།'), b)
})
test('paired shads separated by spaces and no sentence ending at segment boundary', () => {
  assert.equal(expand('དང་། ། ཡིན།','དང་'), 'དང་། །')
  assert.equal(expand(a+c.slice(0,-1),'བདེ'), c.slice(0,-1))
  assert.equal(expand('ཆོས༔ བདེ༔','བདེ'), 'བདེ༔')
})
test('sentence spanning printed page boundary is not truncated', () => {
  const s = 'མདོ། བྱང་ཆུབ་' + 'སེམས་དཔའ། ཆོས།'
  assert.equal(expand(s,'སེམས'), 'བྱང་ཆུབ་སེམས་དཔའ།')
})
test('every reader collection has a server-approved body source, and other files do not', () => {
  assert.equal(Object.keys(TIBETAN_COLLECTIONS).length,14)
  for (const key of Object.keys(TIBETAN_COLLECTIONS)) assert.ok(isTibetanCanonAsset('/canon/'+key+'/UT123-001/2.json'))
  assert.equal(isTibetanCanonAsset('/canon/kangyur/catalog.json'),false)
  assert.equal(isTibetanCanonAsset('/canon/qianlong/T1/1.json'),false)
})
test('translation endpoint validates all Tibetan collections and returns cached translation', async () => {
  for (const [key,name] of Object.entries(TIBETAN_COLLECTIONS)) {
    const source = '/canon/'+key+'/UT123-001/2.json'
    const req = new Request('https://example.test/api/translate-text', {method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({path:'/'+name+'/read',src:source,text:a,lang:'zh'})})
    const env = { ASSETS: { fetch: async r => {
      const url = new URL(r.url)
      if (url.pathname === '/canon-version.json') return new Response('', {status:404})
      assert.equal(url.pathname,source)
      return Response.json({paras:[['1',a.slice(0,8)],['2',a.slice(8)]]})
    } }, TRANSLATIONS: {get:async()=>({text:'测试译文'})}}
    const res = await onRequestPost({request:req,env})
    assert.equal(res.status,200,key)
    assert.deepEqual(await res.json(),{ok:true,text:'测试译文',cached:true},key)
  }
})
