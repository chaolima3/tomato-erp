import { defineStore } from 'pinia'
import client from '../api/client'
import { useAuthStore } from './auth'

/* 茬期：全局共享（顶栏标签 + 各页面按茬取数） */
export const useBatchStore = defineStore('batch', {
  state: () => ({ batches: [], currentId: '', loadedFarm: '', _inflight: '', _inflightPromise: null }),
  getters: {
    current: s => s.batches.find(b => b.id === s.currentId) || null
  },
  actions: {
    async load(force) {
      const auth = useAuthStore()
      if (!auth.activeFarmId) return
      // 切换农场：立刻清空上一农场的茬期，避免页面用旧 currentId 请求新农场
      if (this.loadedFarm && this.loadedFarm !== auth.activeFarmId) {
        this.batches = []
        this.currentId = ''
        this.loadedFarm = ''
        force = true
      }
      if (this.loadedFarm === auth.activeFarmId && this.batches.length && !force) return
      // 并发去重：同一农场正在加载时，复用同一个 Promise（以前直接 return，
      // 调用方 await 后拿到的是空的旧状态）
      if (this._inflight === auth.activeFarmId && this._inflightPromise) {
        return this._inflightPromise
      }
      this._inflight = auth.activeFarmId
      const farmId = auth.activeFarmId
      this._inflightPromise = (async () => {
        try {
          const r = await client.get('/batches')
          if (this._inflight !== farmId) return   // 期间又切了农场，丢弃过期响应
          this.batches = r.data
          if (!this.batches.find(b => b.id === this.currentId)) {
            // 与后端 _current_batch_id 对齐：多个 active 时取 start_date 最晚的那个，
            // 避免前后端“当前茬”判定不一致导致成本/收入挂错茬（评审 Bug#1）
            const active = this.batches
              .filter(b => b.status === 'active')
              .sort((a, b) => String(b.start_date || '').localeCompare(String(a.start_date || '')))[0]
            this.currentId = (active || this.batches[0])?.id || ''
          }
          this.loadedFarm = farmId
        } finally {
          // 审计3 P3-1：只有仍是本农场的请求才能清 inflight 状态——旧请求迟到时
          // 会把新请求的 inflight 令牌一起清掉，新响应随后被当成过期丢弃，
          // 页面显示成「当前没有茬期」，要等下次切换农场才自愈
          if (this._inflight === farmId) {
            this._inflight = ''
            this._inflightPromise = null
          }
        }
      })()
      return this._inflightPromise
    },
    reset() {
      this.batches = []
      this.currentId = ''
      this.loadedFarm = ''
    },
    setCurrent(id) { this.currentId = id }
  }
})
