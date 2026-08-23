import { useEffect, useMemo, useRef, useState } from 'react'
import { Button, Card, Input, Tag } from 'tdesign-react'
import {
  CheckCircleIcon,
  CloseIcon,
  ImageAddIcon,
  PaletteIcon,
  RefreshIcon,
  SaveIcon,
  UploadIcon,
} from 'tdesign-icons-react'
import { applyTheme } from '../../themes/themeManager'
import { defaultThemeBackground } from '../../themes/themeManager'
import type { ThemeBackground, ThemePreset, ThemeTokens } from '../../themes/themeTypes'
import './themeEditor.css'

type ThemeEditorViewProps = {
  baseTheme: ThemePreset
  onSave: (theme: ThemePreset, backgroundFile: File | null | undefined) => void | Promise<void>
  onCancel: () => void
  onDelete: (themeId: ThemePreset['id']) => void
}

type ColorKey = Exclude<keyof ThemeTokens, 'shadow' | 'borderOpacity'>

const colorFields: Array<{ key: ColorKey; label: string; hint: string }> = [
  { key: 'brand', label: '品牌色', hint: '主要操作与选中态' },
  { key: 'brandStrong', label: '强调色', hint: '悬停与深色按钮' },
  { key: 'canvas', label: '画布色', hint: '页面背景' },
  { key: 'surface', label: '面板色', hint: '卡片与工作区' },
  { key: 'surfaceMuted', label: '辅助面板', hint: '侧栏与输入区' },
  { key: 'text', label: '主文字', hint: '标题与正文' },
  { key: 'textMuted', label: '次文字', hint: '说明与元信息' },
  { key: 'border', label: '边框色', hint: '分隔线与轮廓' },
  { key: 'sidebar', label: '侧栏色', hint: '左侧导航' },
  { key: 'sidebarText', label: '侧栏文字', hint: '导航文字' },
]

function cloneTheme(theme: ThemePreset): ThemePreset {
  return {
    ...theme,
    id: theme.id,
    custom: theme.custom,
    tokens: { ...theme.tokens },
    background: theme.background ? { ...theme.background } : undefined,
  }
}

function normalizeColor(value: string, fallback: string) {
  return /^#[0-9a-f]{6}$/i.test(value) ? value : fallback
}

function ColorField({
  field,
  value,
  onChange,
}: {
  field: (typeof colorFields)[number]
  value: string
  onChange: (value: string) => void
}) {
  const safeColor = normalizeColor(value, '#6b7280')
  return (
    <label className="theme-color-field">
      <span className="theme-color-label"><strong>{field.label}</strong><small>{field.hint}</small></span>
      <span className="theme-color-control">
        <input aria-label={`${field.label}颜色`} type="color" value={safeColor} onChange={(event) => onChange(event.target.value)} />
        <Input size="small" value={value} maxlength={7} onChange={onChange} />
      </span>
    </label>
  )
}

export function ThemeEditorView({ baseTheme, onSave, onCancel, onDelete }: ThemeEditorViewProps) {
  const [draft, setDraft] = useState(() => cloneTheme(baseTheme))
  const [backgroundFile, setBackgroundFile] = useState<File | null | undefined>(undefined)
  const [imageError, setImageError] = useState('')
  const [saveError, setSaveError] = useState('')
  const fileInputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    setDraft(cloneTheme(baseTheme))
    setBackgroundFile(undefined)
    setSaveError('')
  }, [baseTheme])

  useEffect(() => {
    applyTheme({ ...draft, id: 'custom-preview' as ThemePreset['id'] })
  }, [draft])

  const background = useMemo<ThemeBackground>(() => ({
    ...defaultThemeBackground,
    ...draft.background,
  }), [draft.background])
  const borderOpacity = Math.min(1, Math.max(0, Number(draft.tokens.borderOpacity ?? '1')))
  const previewBorder = `color-mix(in srgb, ${draft.tokens.border} ${Math.round(borderOpacity * 100)}%, transparent)`

  function updateToken(key: ColorKey, value: string) {
    setDraft((current) => ({ ...current, tokens: { ...current.tokens, [key]: value } }))
  }

  function updateBorderOpacity(value: number) {
    setDraft((current) => ({ ...current, tokens: { ...current.tokens, borderOpacity: String(value) } }))
  }

  function updateBackground(values: Partial<ThemeBackground>) {
    setDraft((current) => ({ ...current, background: { ...background, ...values } }))
  }

  function handleImageChange(file?: File) {
    if (!file) return
    if (!file.type.startsWith('image/')) {
      setImageError('请选择图片文件。')
      return
    }
    setImageError('')
    setBackgroundFile(file)
    updateBackground({ image: URL.createObjectURL(file) })
  }

  function resetDraft() {
    setDraft(cloneTheme(baseTheme))
    setBackgroundFile(undefined)
    setImageError('')
    setSaveError('')
  }

  async function saveDraft() {
    const label = draft.label.trim() || '自定义主题'
    const id: ThemePreset['id'] = draft.custom && draft.id.startsWith('custom-') ? draft.id : `custom-${Date.now()}` as ThemePreset['id']
    setSaveError('')
    try {
      await onSave({ ...draft, id, label, description: draft.description.trim() || '我的本地主题', custom: true, background }, backgroundFile)
    } catch {
      setSaveError('主题保存失败，请确认 Local 后端已启动，并检查本机存储空间。')
    }
  }

  function cancelEditing() {
    applyTheme(baseTheme)
    onCancel()
  }

  return (
    <section className="theme-editor-view">
      <header className="theme-editor-header">
        <div>
          <span className="eyebrow">THEME STUDIO</span>
          <h1>主题编辑器</h1>
          <p>调整颜色、背景和阅读氛围，主题只保存在当前本地工作区。</p>
        </div>
        <div className="theme-editor-header-actions">
          <Button variant="outline" icon={<RefreshIcon />} onClick={resetDraft}>重置</Button>
          <Button variant="text" icon={<CloseIcon />} onClick={cancelEditing}>返回设置</Button>
        </div>
      </header>

      <div className="theme-editor-layout">
        <div className="theme-editor-controls">
          <Card className="panel-card theme-editor-card" bordered={false}>
            <div className="panel-heading compact"><div><span className="eyebrow">IDENTITY</span><h2>主题信息</h2></div><PaletteIcon className="heading-icon" /></div>
            <div className="theme-editor-form-grid">
              <label><span>主题名称</span><Input value={draft.label} maxlength={32} placeholder="例如：夜间专注" onChange={(value) => setDraft((current) => ({ ...current, label: value }))} /></label>
              <label><span>主题描述</span><Input value={draft.description} maxlength={60} placeholder="一句话描述使用场景" onChange={(value) => setDraft((current) => ({ ...current, description: value }))} /></label>
            </div>
          </Card>

          <Card className="panel-card theme-editor-card" bordered={false}>
            <div className="panel-heading compact"><div><span className="eyebrow">COLOR TOKENS</span><h2>颜色系统</h2></div><Tag size="small" variant="light">10 色 + 1 效果</Tag></div>
            <div className="theme-color-grid">
              {colorFields.map((field) => <ColorField field={field} key={field.key} value={draft.tokens[field.key]} onChange={(value) => updateToken(field.key, value)} />)}
            </div>
            <div className="theme-effect-control">
              <span><strong>组件边框透明度</strong><small>统一调整卡片、输入框、工具栏和分隔线</small></span>
              <label><input aria-label="组件边框透明度" type="range" min="0" max="1" step="0.01" value={borderOpacity} onChange={(event) => updateBorderOpacity(Number(event.target.value))} /><strong>{Math.round(borderOpacity * 100)}%</strong></label>
            </div>
          </Card>

          <Card className="panel-card theme-editor-card" bordered={false}>
            <div className="panel-heading compact"><div><span className="eyebrow">BACKGROUND</span><h2>背景图片</h2></div><ImageAddIcon className="heading-icon" /></div>
            <div className="theme-background-upload">
              <input ref={fileInputRef} className="theme-file-input" type="file" accept="image/*" onChange={(event) => handleImageChange(event.target.files?.[0])} />
              <div className="theme-background-preview" style={{ backgroundImage: background.image ? `url("${background.image}")` : undefined, backgroundColor: draft.tokens.canvas, backgroundPosition: background.position, backgroundSize: background.size }}>
                {!background.image && <><ImageAddIcon /><span>尚未添加本地图片</span></>}
              </div>
              <div className="theme-background-actions"><Button variant="outline" icon={<UploadIcon />} onClick={() => fileInputRef.current?.click()}>选择本地图片</Button>{background.image && <Button variant="text" theme="danger" icon={<CloseIcon />} onClick={() => { setBackgroundFile(null); updateBackground({ image: null, imageKey: null }) }}>移除</Button>}<small>{imageError || (backgroundFile instanceof File ? `${backgroundFile.name} · ${(backgroundFile.size / 1024 / 1024).toFixed(1)} MB` : '支持本地图片，不设置文件大小限制，也不会上传网络。')}</small></div>
            </div>
            <div className="theme-range-grid">
              <label><span>图片存在感 <strong>{Math.round(background.opacity * 100)}%</strong></span><input aria-label="图片存在感" type="range" min="0" max="1" step="0.01" value={background.opacity} onChange={(event) => updateBackground({ opacity: Number(event.target.value) })} /></label>
              <label><span>画布遮罩 <strong>{Math.round(background.overlayOpacity * 100)}%</strong></span><input aria-label="画布遮罩" type="range" min="0" max="0.92" step="0.01" value={background.overlayOpacity} onChange={(event) => updateBackground({ overlayOpacity: Number(event.target.value) })} /></label>
              <label><span>背景柔化 <strong>{background.blur}px</strong></span><input aria-label="背景柔化" type="range" min="0" max="18" step="1" value={background.blur} onChange={(event) => updateBackground({ blur: Number(event.target.value) })} /></label>
              <label><span>图片适配</span><select aria-label="图片适配" value={background.size} onChange={(event) => updateBackground({ size: event.target.value as ThemeBackground['size'] })}><option value="cover">铺满裁切</option><option value="contain">完整显示</option></select></label>
              <label><span>视觉焦点</span><select aria-label="视觉焦点" value={background.position} onChange={(event) => updateBackground({ position: event.target.value })}><option value="left top">左上</option><option value="center top">居中上方</option><option value="right top">右上</option><option value="left center">左侧居中</option><option value="center">正中</option><option value="right center">右侧居中</option><option value="left bottom">左下</option><option value="center bottom">居中下方</option><option value="right bottom">右下</option></select></label>
            </div>
          </Card>

          {saveError && <div className="theme-save-error">{saveError}</div>}
          <div className="theme-editor-footer"><span>图片保存在本机 IndexedDB，不设应用限制，仅受本机可用空间影响。</span><div><Button variant="text" onClick={cancelEditing}>取消</Button><Button theme="primary" icon={<SaveIcon />} onClick={() => void saveDraft()}>保存并应用</Button></div></div>
          {draft.custom && <Button className="theme-delete-button" variant="text" theme="danger" onClick={() => onDelete(draft.id)}>删除当前自定义主题</Button>}
        </div>

        <aside className="theme-editor-preview-column">
          <div className="theme-preview-sticky">
            <div className="theme-preview-heading"><div><span className="eyebrow">LIVE PREVIEW</span><h2>{draft.label || '自定义主题'}</h2></div><span className="status-dot online" /></div>
            <div className="theme-preview-window" style={{ backgroundColor: draft.tokens.canvas }}>
              {background.image && <div className="theme-preview-image" style={{ backgroundImage: `url("${background.image}")`, backgroundPosition: background.position, backgroundSize: background.size, opacity: background.opacity, filter: `blur(${background.blur}px)` }} />}
              <div className="theme-preview-sidebar" style={{ backgroundColor: draft.tokens.sidebar, color: draft.tokens.sidebarText }}><strong>Agent Lab</strong><small>Local workspace</small><span className="theme-preview-nav active" style={{ backgroundColor: draft.tokens.brand }}>▣ <em>通用聊天</em></span><span className="theme-preview-nav">▤ <em>学习任务</em></span><span className="theme-preview-nav">▱ <em>资源库</em></span></div>
              <div className="theme-preview-content" style={{ color: draft.tokens.text }}><div className="theme-preview-toolbar" style={{ backgroundColor: draft.tokens.surface, borderColor: previewBorder }}><span>Local 智能工作区 / <strong>主题编辑</strong></span><Tag size="small" variant="light">本地模式</Tag></div><div className="theme-preview-body"><div className="theme-preview-title"><span className="eyebrow">WORKSPACE</span><strong>专注学习工作区</strong><small>颜色和背景会即时应用到整个 Local 界面。</small></div><div className="theme-preview-cards"><div style={{ backgroundColor: draft.tokens.surface, borderColor: previewBorder }}><span style={{ backgroundColor: draft.tokens.brand }} /><strong>学习路径</strong><small style={{ color: draft.tokens.textMuted }}>3 个进行中任务</small></div><div style={{ backgroundColor: draft.tokens.surface, borderColor: previewBorder }}><span style={{ backgroundColor: draft.tokens.success }} /><strong>本地资源</strong><small style={{ color: draft.tokens.textMuted }}>24 项内容</small></div></div><div className="theme-preview-input" style={{ backgroundColor: draft.tokens.surfaceMuted, borderColor: previewBorder, color: draft.tokens.textMuted }}>输入一条消息...</div></div></div>
              {background.image && <div className="theme-preview-overlay" style={{ backgroundColor: draft.tokens.canvas, opacity: background.overlayOpacity }} />}
            </div>
            <div className="theme-preview-note"><CheckCircleIcon /><span>预览会同步到当前页面，保存后刷新仍会保留。</span></div>
          </div>
        </aside>
      </div>
    </section>
  )
}
