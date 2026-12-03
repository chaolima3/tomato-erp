import { describe, it, expect } from 'vitest'
import { escapeHtml } from '../escape.js'

/* escape.js 的输出直接拼进 SVG 字符串再经 v-html 渲染（图表轴标签/图例）。
   漏转义一个引号就能让「编辑角色」在注明/名称里塞进 onerror 属性，
   在农场主浏览器里执行。所以断言要覆盖属性逃逸与标签逃逸两条路径。 */

describe('escapeHtml', () => {
  it('转义 < >，阻断标签注入', () => {
    expect(escapeHtml('<script>alert(1)</script>'))
      .toBe('&lt;script&gt;alert(1)&lt;/script&gt;')
    expect(escapeHtml('<img src=x onerror=alert(1)>'))
      .toBe('&lt;img src=x onerror=alert(1)&gt;')
  })

  it('转义双引号，阻断属性逃逸（SVG 里 x="..." 被提前闭合）', () => {
    expect(escapeHtml('" onmouseover="alert(1)'))
      .toBe('&quot; onmouseover=&quot;alert(1)')
  })

  it('转义单引号（HTML 实体用 &#39;）', () => {
    expect(escapeHtml("'")).toBe('&#39;')
    expect(escapeHtml("a'b")).toBe('a&#39;b')
  })

  it('转义 & 且放在最前，避免二次转义成 &amp;lt;', () => {
    expect(escapeHtml('a&b')).toBe('a&amp;b')
    // 已含实体的文本会被当作字面量再次转义，这是正确且安全的行为
    expect(escapeHtml('&amp;<b>')).toBe('&amp;amp;&lt;b&gt;')
  })

  it('空值归一为空串，不渲染 undefined', () => {
    expect(escapeHtml(null)).toBe('')
    expect(escapeHtml(undefined)).toBe('')
    expect(escapeHtml('')).toBe('')
  })

  it('数字/布尔值转为字符串（图例里的数值不丢）', () => {
    expect(escapeHtml(0)).toBe('0')
    expect(escapeHtml(false)).toBe('false')
    expect(escapeHtml(12.5)).toBe('12.5')
  })

  it('中文与 / 不被改写（枚举值「棚膜/骨架」要原样显示）', () => {
    expect(escapeHtml('棚膜/骨架')).toBe('棚膜/骨架')
  })

  it('组合攻击串整体转义后不含任何裸 <、>、&、引号', () => {
    const evil = `<svg onload=alert('x')>&</svg>`
    const out = escapeHtml(evil)
    expect(out).not.toMatch(/[<>]/)
    expect(out).not.toContain('"')
    expect(out).not.toContain("'")
    expect(out).toContain('&lt;svg')
  })
})
