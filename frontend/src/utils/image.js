/* 前端图片压缩：棚里弱网时先把手机原图压到长边 1600px / <600KB 再上传 */
function readAsDataURL(file) {
  return new Promise((resolve, reject) => {
    const r = new FileReader()
    r.onload = () => resolve(r.result)
    r.onerror = reject
    r.readAsDataURL(file)
  })
}

function loadImage(src) {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.onload = () => resolve(img)
    img.onerror = reject
    img.src = src
  })
}

function toBlob(canvas, type, quality) {
  return new Promise(resolve => canvas.toBlob(b => resolve(b), type, quality))
}

export async function compressImage(file, opts = {}) {
  const maxSize = opts.maxSize || 1600
  const maxBytes = opts.maxBytes || 600 * 1024
  if (!file || !file.type || !file.type.startsWith('image/')) return file
  if (file.size <= maxBytes) return file
  try {
    const img = await loadImage(await readAsDataURL(file))
    const scale = Math.min(1, maxSize / Math.max(img.width, img.height))
    const canvas = document.createElement('canvas')
    canvas.width = Math.max(1, Math.round(img.width * scale))
    canvas.height = Math.max(1, Math.round(img.height * scale))
    const ctx = canvas.getContext('2d')
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
    let quality = opts.quality || 0.82
    let blob = await toBlob(canvas, 'image/jpeg', quality)
    while (blob && blob.size > maxBytes && quality > 0.45) {
      quality -= 0.1
      blob = await toBlob(canvas, 'image/jpeg', quality)
    }
    if (!blob) return file
    const name = (file.name || 'photo').replace(/\.\w+$/, '') + '.jpg'
    return new File([blob], name, { type: 'image/jpeg' })
  } catch {
    return file
  }
}
