import { useMemo, useState } from 'react'
import { Button, Card, Input, Tag } from 'tdesign-react'
import {
  CheckCircleIcon,
  DeleteIcon,
  DownloadIcon,
  FileIcon,
  FolderOpenIcon,
  ImageIcon,
  RefreshIcon,
  StarIcon,
  VideoIcon,
  ViewImageIcon,
} from 'tdesign-icons-react'
import './resources.css'

type ResourceType = 'DOCUMENT' | 'IMAGE' | 'VIDEO'
type ResourceStatus = 'ACTIVE' | 'ARCHIVED'
type ResourceOrigin = 'GENERATED' | 'IMPORTED'

type ResourceItem = {
  id: string
  type: ResourceType
  origin: ResourceOrigin
  status: ResourceStatus
  title: string
  summary: string
  folder: string
  tags: string[]
  updatedAt: string
  size: string
  detail: string
  isFavorite: boolean
  tone: 'blue' | 'teal' | 'orange'
}

const initialResources: ResourceItem[] = [
  {
    id: 'doc-fastapi-agent',
    type: 'DOCUMENT',
    origin: 'GENERATED',
    status: 'ACTIVE',
    title: 'FastAPI AgentScope 接口笔记',
    summary: '从学习对话生成的结构化 Markdown 笔记，包含接口边界和调用示例。',
    folder: 'AgentScope 实战',
    tags: ['FastAPI', 'AgentScope'],
    updatedAt: '刚刚',
    size: '18 KB',
    detail: '资源由学习画像“AgentScope 实战”的文档 Agent 生成，原文已保存到本地文件目录。',
    isFavorite: true,
    tone: 'blue',
  },
  {
    id: 'image-zvec-flow',
    type: 'IMAGE',
    origin: 'GENERATED',
    status: 'ACTIVE',
    title: 'Zvec 检索流程图',
    summary: '用于复习向量写入、召回和重建索引的可视化图片。',
    folder: '向量检索研究',
    tags: ['Zvec', '流程图'],
    updatedAt: '昨天',
    size: '1.4 MB',
    detail: '资源由图像生成适配器生成，缩略图和原图均位于本地 files 目录。',
    isFavorite: false,
    tone: 'teal',
  },
  {
    id: 'video-sqlite-demo',
    type: 'VIDEO',
    origin: 'GENERATED',
    status: 'ACTIVE',
    title: 'SQLite WAL 实战演示',
    summary: '演示本地事务、WAL 和重启恢复的短视频。',
    folder: '后端工程基础',
    tags: ['SQLite', '演示'],
    updatedAt: '周一',
    size: '24.6 MB',
    detail: '资源由视频生成适配器生成，数据库只记录相对路径、大小和时长。',
    isFavorite: false,
    tone: 'orange',
  },
  {
    id: 'doc-local-plan',
    type: 'DOCUMENT',
    origin: 'IMPORTED',
    status: 'ARCHIVED',
    title: '本地版开发计划',
    summary: '项目计划文档的本地副本，已归档但仍可恢复。',
    folder: '项目资料',
    tags: ['计划', 'Markdown'],
    updatedAt: '8 月 12 日',
    size: '12 KB',
    detail: '导入资源不会被 Agent 改写，归档操作只改变资源状态。',
    isFavorite: false,
    tone: 'blue',
  },
]

const typeLabels: Record<ResourceType, string> = { DOCUMENT: '文档', IMAGE: '图片', VIDEO: '视频' }
const originLabels: Record<ResourceOrigin, string> = { GENERATED: '生成', IMPORTED: '导入' }

function ResourceIcon({ type }: { type: ResourceType }) {
  if (type === 'IMAGE') return <ImageIcon />
  if (type === 'VIDEO') return <VideoIcon />
  return <FileIcon />
}

export function ResourceLibraryView() {
  const [resources, setResources] = useState(initialResources)
  const [query, setQuery] = useState('')
  const [typeFilter, setTypeFilter] = useState<'ALL' | ResourceType>('ALL')
  const [statusFilter, setStatusFilter] = useState<'ALL' | ResourceStatus>('ALL')
  const [folderFilter, setFolderFilter] = useState('ALL')
  const [selectedId, setSelectedId] = useState<string | null>(initialResources[0].id)

  const folders = useMemo(() => Array.from(new Set(resources.map((resource) => resource.folder))), [resources])
  const filteredResources = useMemo(() => {
    const normalized = query.trim().toLowerCase()
    return resources.filter((resource) => {
      const matchesQuery = !normalized || `${resource.title} ${resource.summary} ${resource.tags.join(' ')}`.toLowerCase().includes(normalized)
      const matchesType = typeFilter === 'ALL' || resource.type === typeFilter
      const matchesStatus = statusFilter === 'ALL' || resource.status === statusFilter
      const matchesFolder = folderFilter === 'ALL' || resource.folder === folderFilter
      return matchesQuery && matchesType && matchesStatus && matchesFolder
    })
  }, [folderFilter, query, resources, statusFilter, typeFilter])

  const selectedResource = resources.find((resource) => resource.id === selectedId) ?? null

  function toggleFavorite(id: string) {
    setResources((current) => current.map((resource) => resource.id === id ? { ...resource, isFavorite: !resource.isFavorite } : resource))
  }

  function toggleArchive(id: string) {
    setResources((current) => current.map((resource) => resource.id === id ? { ...resource, status: resource.status === 'ACTIVE' ? 'ARCHIVED' : 'ACTIVE' } : resource))
  }

  function removeResource(id: string) {
    setResources((current) => current.filter((resource) => resource.id !== id))
    setSelectedId((current) => current === id ? null : current)
  }

  return (
    <section className="resource-library">
      <header className="resource-library-header">
        <div>
          <span className="eyebrow">LOCAL ASSET LIBRARY</span>
          <h1>资源库</h1>
          <p>集中管理 Agent 生成和本地导入的文档、图片与视频，正式文件只保存在本机。</p>
        </div>
        <div className="resource-header-stats">
          <strong>{resources.length}</strong>
          <span>项资源</span>
        </div>
      </header>

      <section className="resource-toolbar" aria-label="资源筛选">
        <div className="resource-search">
          <Input value={query} clearable placeholder="搜索标题、摘要或标签" prefixIcon={<ViewImageIcon />} onChange={setQuery} />
        </div>
        <select value={typeFilter} aria-label="按资源类型筛选" onChange={(event) => setTypeFilter(event.target.value as 'ALL' | ResourceType)}>
          <option value="ALL">全部类型</option>
          <option value="DOCUMENT">文档</option>
          <option value="IMAGE">图片</option>
          <option value="VIDEO">视频</option>
        </select>
        <select value={statusFilter} aria-label="按资源状态筛选" onChange={(event) => setStatusFilter(event.target.value as 'ALL' | ResourceStatus)}>
          <option value="ALL">全部状态</option>
          <option value="ACTIVE">使用中</option>
          <option value="ARCHIVED">已归档</option>
        </select>
        <select value={folderFilter} aria-label="按资源目录筛选" onChange={(event) => setFolderFilter(event.target.value)}>
          <option value="ALL">全部目录</option>
          {folders.map((folder) => <option key={folder} value={folder}>{folder}</option>)}
        </select>
      </section>

      <div className="resource-library-layout">
        <div className="resource-results">
          <div className="resource-results-heading">
            <div><strong>{filteredResources.length} 项结果</strong><span>资源文件与生成记录</span></div>
            <Button variant="text" icon={<RefreshIcon />} onClick={() => setResources(initialResources)}>恢复演示数据</Button>
          </div>
          {filteredResources.length === 0 ? (
            <div className="resource-empty"><FolderOpenIcon /><strong>没有匹配的资源</strong><span>调整筛选条件或生成一份新的学习资源。</span></div>
          ) : (
            <div className="resource-grid">
              {filteredResources.map((resource) => (
                <div className={`resource-card-shell ${resource.id === selectedId ? 'is-selected' : ''}`} key={resource.id} role="button" tabIndex={0} onClick={() => setSelectedId(resource.id)} onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') setSelectedId(resource.id) }}>
                  <Card className="resource-card" bordered={false}>
                    <div className={`resource-preview ${resource.tone}`}><ResourceIcon type={resource.type} /><span>{typeLabels[resource.type]}</span></div>
                    <div className="resource-card-body">
                      <div className="resource-card-title"><strong>{resource.title}</strong><button type="button" aria-label={resource.isFavorite ? '取消收藏' : '收藏'} className={resource.isFavorite ? 'is-favorite' : ''} onClick={(event) => { event.stopPropagation(); toggleFavorite(resource.id) }}><StarIcon /></button></div>
                      <p>{resource.summary}</p>
                      <div className="resource-card-tags">{resource.tags.map((tag) => <Tag size="small" variant="light" key={tag}>{tag}</Tag>)}</div>
                      <div className="resource-card-meta"><span>{originLabels[resource.origin]} · {resource.folder}</span><span>{resource.size}</span></div>
                    </div>
                    {resource.status === 'ARCHIVED' && <div className="resource-archived-mark"><CheckCircleIcon /> 已归档</div>}
                  </Card>
                </div>
              ))}
            </div>
          )}
        </div>

        {selectedResource && (
          <aside className="resource-detail-panel">
            <div className={`resource-detail-preview ${selectedResource.tone}`}><ResourceIcon type={selectedResource.type} /><span>{typeLabels[selectedResource.type]}</span></div>
            <div className="resource-detail-copy"><span className="eyebrow">RESOURCE DETAIL</span><h2>{selectedResource.title}</h2><p>{selectedResource.detail}</p></div>
            <dl className="resource-detail-list"><div><dt>来源</dt><dd>{originLabels[selectedResource.origin]}</dd></div><div><dt>目录</dt><dd>{selectedResource.folder}</dd></div><div><dt>更新时间</dt><dd>{selectedResource.updatedAt}</dd></div><div><dt>文件大小</dt><dd>{selectedResource.size}</dd></div></dl>
            <div className="resource-detail-actions"><Button theme="primary" icon={<DownloadIcon />}>下载文件</Button><Button variant="outline" icon={<FolderOpenIcon />}>移动目录</Button><Button shape="square" variant="text" aria-label={selectedResource.status === 'ARCHIVED' ? '恢复资源' : '归档资源'} icon={selectedResource.status === 'ARCHIVED' ? <RefreshIcon /> : <FolderOpenIcon />} onClick={() => toggleArchive(selectedResource.id)} /><Button shape="square" variant="text" theme="danger" aria-label="删除资源" icon={<DeleteIcon />} onClick={() => removeResource(selectedResource.id)} /></div>
            <div className="resource-detail-note"><strong>本地存储</strong><span>SQLite 保存索引，文件本体位于 `data/files/`，删除缓存不会影响资源。</span></div>
          </aside>
        )}
      </div>
    </section>
  )
}
