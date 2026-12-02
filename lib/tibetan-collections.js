// All reader-backed Tibetan collections that support selection translation.
// Keep this shared between the reader UI and the server's source validation.
export const TIBETAN_COLLECTIONS = Object.freeze({
  kangyur: '甘珠尔',
  tengyur: '丹珠尔',
  longchenpa: '龙钦巴大师全集',
  taranatha: '多罗那他全集',
  'tsele-natsok': '策勒那措让卓全集',
  'jigme-lingpa': '晋美林巴全集',
  'sheja-dzod': '所知藏',
  'kagyu-ngag-dzod': '噶举密咒藏',
  'dam-ngag-dzod': '珍宝教授藏',
  'rinchen-terdzod': '大宝伏藏',
  'gyachen-kadzod': '广大教言藏',
  mipham: '麦彭仁波切全集',
  'khenpo-ngakchung': '堪布阿琼全集',
  'penor-second': '第二世贝诺法王全集',
  'karmapa-third': '第三世噶玛巴全集',
  'khyentse-wangpo': '蒋扬钦哲旺波全集',
})

export function isTibetanCanonAsset(src) {
  const match = /^\/canon\/([a-z][a-z0-9-]*)\/[\w-]+\/\d+\.json$/.exec(src)
  return !!match && Object.hasOwn(TIBETAN_COLLECTIONS, match[1])
}
