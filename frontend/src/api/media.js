import { ElMessage } from 'element-plus/es/components/message/index'
import client from './client'
import { i18n } from '../i18n'
import { compressImage } from '../utils/image'

const MAX_VIDEO = 100 * 1024 * 1024   // 与后端上限一致

/**
 * 统一媒体上传：图片先压缩，上传超时放宽到 60 秒。
 * params 支持 batch/log/expense/obs/inv/income/scout/treat。
 */
export async function uploadMedia(file, params = {}) {
  const isImage = file.type && file.type.startsWith('image/')
  // 视频不做压缩，必须在传输前拦：否则先传几十兆再被 413 拒绝，弱网下体验极差
  if (!isImage && file.size > MAX_VIDEO) {
    ElMessage.error(i18n.global.t('appMsg.videoTooLarge'))
    throw new Error('video too large')
  }
  const body = isImage ? await compressImage(file) : file
  const buf = await body.arrayBuffer()
  const r = await client.post('/media/upload', buf, {
    params: { type: isImage ? 'image' : 'video', filename: body.name || file.name, ...params },
    headers: { 'Content-Type': 'application/octet-stream' },
    timeout: 60000
  })
  return r.data
}
