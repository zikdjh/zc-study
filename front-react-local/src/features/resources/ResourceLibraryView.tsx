import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Button, Card, Input, MessagePlugin, Tag } from 'tdesign-react'
import { AddIcon, CheckCircleIcon, DeleteIcon, DownloadIcon, FileIcon, FolderOpenIcon, ImageIcon, JumpIcon, LinkIcon, RefreshIcon, StarIcon, VideoIcon, ViewImageIcon } from 'tdesign-icons-react'
import { createRemoteResource, deleteResource, importLocalResource, listResources, localResourceContentUrl, openRemoteResource, removeResourceLocalCopy, saveRemoteResourceLocally, updateResource, type ResourceRecord, type ResourceType } from '../../api/resourceApi'
import './resources.css'

const typeLabels: Record<ResourceType, string> = { DOCUMENT: '文档', IMAGE: '图片', VIDEO: '视频', ARTICLE: '文章', POST: '帖子' }
const typeTones: Record<ResourceType, 'blue' | 'teal' | 'orange'> = { DOCUMENT: 'blue', ARTICLE: 'blue', POST: 'blue', IMAGE: 'teal', VIDEO: 'orange' }
const originLabels: Record<string, string> = { GENERATED: '生成', IMPORTED: '导入', SEARCH: '搜索引用' }

function ResourceIcon({ type }: { type: ResourceType }) {
  if (type === 'IMAGE') return <ImageIcon />
  if (type === 'VIDEO') return <VideoIcon />
  return <FileIcon />
}

function formatSize(value: number | null) {
  if (!value) return '链接索引'
  if (value < 1024) return `${value} B`
  if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`
  return `${(value / 1024 / 1024).toFixed(1)} MB`
}

function formatDate(value: string) {
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleDateString('zh-CN')
}

export function ResourceLibraryView() {
  const [resources, setResources] = useState<ResourceRecord[]>([])
  const [query, setQuery] = useState('')
  const [typeFilter, setTypeFilter] = useState<'ALL' | ResourceType>('ALL')
  const [statusFilter, setStatusFilter] = useState<'ALL' | 'ACTIVE' | 'ARCHIVED'>('ALL')
  const [storageFilter, setStorageFilter] = useState<'ALL' | 'REMOTE_REFERENCE' | 'LOCAL_FILE'>('ALL')
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [showAdd, setShowAdd] = useState(false)
  const [newTitle, setNewTitle] = useState('')
  const [newUrl, setNewUrl] = useState('')
  const [newType, setNewType] = useState<ResourceType>('ARTICLE')
  const [saving, setSaving] = useState(false)
  const [importing, setImporting] = useState(false)
  const [copyingId, setCopyingId] = useState<string | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const loadResources = useCallback(async () => {
    setLoading(true)
    try {
      const next = await listResources({ query: query || undefined, resourceType: typeFilter === 'ALL' ? undefined : typeFilter, status: statusFilter === 'ALL' ? undefined : statusFilter, storageMode: storageFilter === 'ALL' ? undefined : storageFilter })
      setResources(next)
      setSelectedId((current) => current && next.some((item) => item.id === current) ? current : next[0]?.id ?? null)
    } catch {
      MessagePlugin.error('资源库加载失败')
    } finally {
      setLoading(false)
    }
  }, [query, statusFilter, storageFilter, typeFilter])

  useEffect(() => { void loadResources() }, [loadResources])

  const selectedResource = resources.find((resource) => resource.id === selectedId) ?? null
  const folders = useMemo(() => Array.from(new Set(resources.map((resource) => resource.folder).filter(Boolean))), [resources])

  async function toggleFavorite(resource: ResourceRecord) {
    try {
      const updated = await updateResource(resource.id, { isFavorite: !resource.isFavorite })
      setResources((current) => current.map((item) => item.id === updated.id ? updated : item))
    } catch { MessagePlugin.error('收藏状态更新失败') }
  }

  async function toggleArchive(resource: ResourceRecord) {
    try {
      const updated = await updateResource(resource.id, { status: resource.status === 'ACTIVE' ? 'ARCHIVED' : 'ACTIVE' })
      setResources((current) => current.map((item) => item.id === updated.id ? updated : item))
    } catch { MessagePlugin.error('归档状态更新失败') }
  }

  async function removeResource(resource: ResourceRecord) {
    try {
      await deleteResource(resource.id)
      setResources((current) => current.filter((item) => item.id !== resource.id))
      setSelectedId((current) => current === resource.id ? null : current)
      MessagePlugin.success('资源索引已删除')
    } catch { MessagePlugin.error('删除资源失败') }
  }

  async function openResource(resource: ResourceRecord) {
    if (resource.storageMode === 'LOCAL_FILE') {
      window.open(localResourceContentUrl(resource.id), '_blank', 'noopener,noreferrer')
      return
    }
    try {
      const result = await openRemoteResource(resource.id)
      window.open(result.url, '_blank', 'noopener,noreferrer')
    } catch { MessagePlugin.error('远程链接不可用') }
  }

  async function openSource(resource: ResourceRecord) {
    try {
      const result = await openRemoteResource(resource.id)
      window.open(result.url, '_blank', 'noopener,noreferrer')
    } catch { MessagePlugin.error('远程来源不可用') }
  }

  async function saveLocalCopy(resource: ResourceRecord) {
    setCopyingId(resource.id)
    try {
      const updated = await saveRemoteResourceLocally(resource.id)
      setResources((current) => current.map((item) => item.id === updated.id ? updated : item))
      MessagePlugin.success('资源已保存到本地')
    } catch { MessagePlugin.error('保存本地副本失败，请检查来源链接或网络') } finally { setCopyingId(null) }
  }

  async function removeLocalCopy(resource: ResourceRecord) {
    setCopyingId(resource.id)
    try {
      const updated = await removeResourceLocalCopy(resource.id)
      setResources((current) => current.map((item) => item.id === updated.id ? updated : item))
      MessagePlugin.success('本地副本已移除，来源引用仍保留')
    } catch { MessagePlugin.error('移除本地副本失败') } finally { setCopyingId(null) }
  }

  async function importFile(file: File | undefined) {
    if (!file) return
    setImporting(true)
    try {
      const created = await importLocalResource(file)
      setResources((current) => [created, ...current])
      setSelectedId(created.id)
      MessagePlugin.success('本地文件已导入')
    } catch {
      MessagePlugin.error('文件导入失败')
    } finally {
      setImporting(false)
      if (fileInputRef.current) fileInputRef.current.value = ''
    }
  }

  function ResourcePreview({ resource, detail = false }: { resource: ResourceRecord; detail?: boolean }) {
    const className = detail ? `resource-detail-preview ${typeTones[resource.resourceType]}` : `resource-preview ${typeTones[resource.resourceType]}`
    if (resource.storageMode === 'LOCAL_FILE' && resource.resourceType === 'IMAGE') {
      return <div className={`${className} has-media`}><img src={localResourceContentUrl(resource.id)} alt={resource.title} /></div>
    }
    if (detail && resource.storageMode === 'LOCAL_FILE' && resource.resourceType === 'VIDEO') {
      return <div className={`${className} has-media`}><video src={localResourceContentUrl(resource.id)} controls preload="metadata" /></div>
    }
    return <div className={className}><ResourceIcon type={resource.resourceType} /><span>{typeLabels[resource.resourceType]}</span></div>
  }

  async function addRemoteResource() {
    if (!newTitle.trim() || !newUrl.trim()) return
    setSaving(true)
    try {
      const created = await createRemoteResource({ title: newTitle.trim(), sourceUrl: newUrl.trim(), resourceType: newType })
      setResources((current) => [created, ...current])
      setSelectedId(created.id)
      setNewTitle('')
      setNewUrl('')
      setShowAdd(false)
      MessagePlugin.success('远程资源索引已保存')
    } catch { MessagePlugin.error('保存链接失败，请检查 URL') } finally { setSaving(false) }
  }

  return (
    <section className="resource-library">
      <header className="resource-library-header">
        <div><span className="eyebrow">LOCAL ASSET INDEX</span><h1>资源库</h1><p>集中管理本地文件与网络资源索引。图片、视频、文章和帖子默认只保存来源链接，不主动下载。</p></div>
        <div className="resource-header-actions"><input ref={fileInputRef} className="resource-file-input" type="file" onChange={(event) => void importFile(event.target.files?.[0])} /><Button variant="outline" loading={importing} icon={<DownloadIcon />} onClick={() => fileInputRef.current?.click()}>导入文件</Button><Button variant="outline" icon={<AddIcon />} onClick={() => setShowAdd((current) => !current)}>添加链接</Button><div className="resource-header-stats"><strong>{resources.length}</strong><span>项索引</span></div></div>
      </header>

      {showAdd && <section className="resource-add-panel" aria-label="添加远程资源"><div className="resource-add-heading"><div><strong>添加远程资源引用</strong><span>只保存 URL 和索引元数据，不下载媒体文件。</span></div><LinkIcon /></div><div className="resource-add-fields"><Input value={newTitle} placeholder="资源标题" onChange={setNewTitle} /><Input value={newUrl} placeholder="https://example.com/article" onChange={setNewUrl} /><select value={newType} aria-label="资源类型" onChange={(event) => setNewType(event.target.value as ResourceType)}><option value="ARTICLE">文章</option><option value="POST">帖子</option><option value="IMAGE">图片</option><option value="VIDEO">视频</option><option value="DOCUMENT">文档</option></select><Button theme="primary" loading={saving} onClick={() => void addRemoteResource()}>保存索引</Button></div></section>}

      <section className="resource-toolbar" aria-label="资源筛选"><div className="resource-search"><Input value={query} clearable placeholder="搜索标题、摘要、来源或链接" prefixIcon={<ViewImageIcon />} onChange={setQuery} /></div><select value={typeFilter} aria-label="按资源类型筛选" onChange={(event) => setTypeFilter(event.target.value as 'ALL' | ResourceType)}><option value="ALL">全部类型</option>{Object.entries(typeLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select><select value={statusFilter} aria-label="按资源状态筛选" onChange={(event) => setStatusFilter(event.target.value as typeof statusFilter)}><option value="ALL">全部状态</option><option value="ACTIVE">使用中</option><option value="ARCHIVED">已归档</option></select><select value={storageFilter} aria-label="按存储模式筛选" onChange={(event) => setStorageFilter(event.target.value as typeof storageFilter)}><option value="ALL">全部存储</option><option value="REMOTE_REFERENCE">远程引用</option><option value="LOCAL_FILE">本地文件</option></select></section>

      <div className="resource-library-layout"><div className="resource-results"><div className="resource-results-heading"><div><strong>{loading ? '正在加载…' : `${resources.length} 项结果`}</strong><span>索引记录与本地文件</span></div><Button variant="text" icon={<RefreshIcon />} onClick={() => void loadResources()}>刷新</Button></div>{loading ? <div className="resource-empty"><RefreshIcon /><strong>正在读取资源索引</strong></div> : resources.length === 0 ? <div className="resource-empty"><FolderOpenIcon /><strong>暂无资源索引</strong><span>添加网络引用或导入一个本地文件开始。</span></div> : <div className="resource-grid">{resources.map((resource) => <div className={`resource-card-shell ${resource.id === selectedId ? 'is-selected' : ''}`} key={resource.id} role="button" tabIndex={0} onClick={() => setSelectedId(resource.id)} onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') setSelectedId(resource.id) }}><Card className="resource-card" bordered={false}><ResourcePreview resource={resource} /><div className="resource-card-body"><div className="resource-card-title"><strong>{resource.title}</strong><button type="button" aria-label={resource.isFavorite ? '取消收藏' : '收藏'} className={resource.isFavorite ? 'is-favorite' : ''} onClick={(event) => { event.stopPropagation(); void toggleFavorite(resource) }}><StarIcon /></button></div><p>{resource.summary || resource.sourceSite || resource.sourceUrl || resource.mimeType || '暂无摘要'}</p><div className="resource-card-tags">{resource.tags.map((tag) => <Tag size="small" variant="light" key={tag}>{tag}</Tag>)}</div><div className="resource-card-meta"><span>{originLabels[resource.origin] || resource.origin} · {resource.storageMode === 'REMOTE_REFERENCE' ? '远程引用' : '本地文件'}</span><span>{formatSize(resource.sizeBytes)}</span></div></div>{resource.status === 'ARCHIVED' && <div className="resource-archived-mark"><CheckCircleIcon /> 已归档</div>}</Card></div>)}</div>}</div>

        {selectedResource && <aside className="resource-detail-panel"><ResourcePreview resource={selectedResource} detail /><div className="resource-detail-copy"><span className="eyebrow">RESOURCE INDEX</span><h2>{selectedResource.title}</h2><p>{selectedResource.summary || (selectedResource.storageMode === 'LOCAL_FILE' ? selectedResource.mimeType || '本地文件' : '该资源当前仅保存索引信息。')}</p></div><dl className="resource-detail-list"><div><dt>来源</dt><dd>{originLabels[selectedResource.origin] || selectedResource.origin}</dd></div><div><dt>存储</dt><dd>{selectedResource.storageMode === 'REMOTE_REFERENCE' ? '仅远程引用' : selectedResource.sourceUrl ? '本地副本 + 来源' : '本地文件'}</dd></div><div><dt>站点</dt><dd>{selectedResource.sourceSite || '本地'}</dd></div><div><dt>更新时间</dt><dd>{formatDate(selectedResource.updatedAt)}</dd></div></dl><div className="resource-detail-actions">{selectedResource.storageMode === 'REMOTE_REFERENCE' ? <><Button theme="primary" icon={<JumpIcon />} onClick={() => void openSource(selectedResource)}>打开来源</Button><Button variant="outline" loading={copyingId === selectedResource.id} icon={<DownloadIcon />} onClick={() => void saveLocalCopy(selectedResource)}>保存到本地</Button></> : <><Button theme="primary" icon={<ViewImageIcon />} onClick={() => void openResource(selectedResource)}>预览文件</Button><Button variant="outline" icon={<DownloadIcon />} onClick={() => window.open(localResourceContentUrl(selectedResource.id, true), '_blank', 'noopener,noreferrer')}>下载</Button>{selectedResource.sourceUrl && <Button variant="text" icon={<LinkIcon />} onClick={() => void openSource(selectedResource)}>来源</Button>}{selectedResource.sourceUrl && <Button variant="text" loading={copyingId === selectedResource.id} onClick={() => void removeLocalCopy(selectedResource)}>仅保留引用</Button>}</>}<Button shape="square" variant="text" aria-label={selectedResource.status === 'ARCHIVED' ? '恢复资源' : '归档资源'} icon={selectedResource.status === 'ARCHIVED' ? <RefreshIcon /> : <FolderOpenIcon />} onClick={() => void toggleArchive(selectedResource)} /><Button shape="square" variant="text" theme="danger" aria-label="删除资源索引" icon={<DeleteIcon />} onClick={() => void removeResource(selectedResource)} /></div><div className="resource-detail-note"><strong>{selectedResource.storageMode === 'REMOTE_REFERENCE' ? '由用户决定是否下载' : selectedResource.sourceUrl ? '已保存本地副本' : '本地存储'}</strong><span>{selectedResource.storageMode === 'REMOTE_REFERENCE' ? '当前只保存 URL 与元数据。点击“保存到本地”后才会下载文件。' : selectedResource.sourceUrl ? '原始来源仍保留，可随时移除本地副本并恢复为仅引用。' : 'SQLite 保存索引，文件本体位于 data/resources/。删除索引时会同步删除文件。'}</span></div></aside>}
      </div>
      {folders.length > 0 && <span className="resource-folder-hint">已载入目录：{folders.join('、')}</span>}
    </section>
  )
}
