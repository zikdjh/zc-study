import { useEffect, useMemo, useState, type ReactElement, type ReactNode } from 'react'
import { Button, Card, Input, Progress, Tag } from 'tdesign-react'
import {
  AddIcon,
  ArrowRightIcon,
  BookOpenIcon,
  ChartIcon,
  ChatIcon,
  CheckIcon,
  CheckCircleIcon,
  ChevronDownIcon,
  CloseIcon,
  DeleteIcon,
  EditIcon,
  FileIcon,
  FolderOpenIcon,
  SearchIcon,
  TimeIcon,
  UserListIcon,
  ViewListIcon,
} from 'tdesign-icons-react'
import {
  LearningProfileChat,
} from './LearningProfileChat'
import { createLearningProfileSession, type LearningProfileSession } from './profileSession'
import {
  createLearningCategory,
  createLearningProfile,
  deleteLearningCategory,
  getLearningConversation,
  listLearningCategories,
  listLearningProfiles,
  renameLearningCategory,
  sendLearningMessage,
  toLearningSession,
  updateLearningProfile,
  type LearningProfile,
} from '../../api/learningApi'
import './learning.css'

type LearningSection = 'conversation' | 'overview' | 'paths' | 'resources' | 'tutor'
type ProfileCategoryId = string

type ProfileCategory = {
  id: ProfileCategoryId
  name: string
  builtIn?: boolean
}

type LearningActivity = {
  title: string
  meta: string
  progress: number
}

type LearningProfileWorkspace = {
  id: string
  name: string
  summary: string
  categoryId: ProfileCategoryId
  stats: {
    paths: string
    resources: string
    completion: string
    focus: string
  }
  activities: LearningActivity[]
}

const sections: Array<{ value: LearningSection; label: string; icon: ReactElement }> = [
  { value: 'conversation', label: '学习对话', icon: <ChatIcon /> },
  { value: 'overview', label: '学习概览', icon: <ViewListIcon /> },
  { value: 'paths', label: '学习路径', icon: <ChartIcon /> },
  { value: 'resources', label: '知识资源', icon: <FolderOpenIcon /> },
  { value: 'tutor', label: '学习辅导', icon: <BookOpenIcon /> },
]

const initialCategories: ProfileCategory[] = [
  { id: 'project', name: '项目实战', builtIn: true },
  { id: 'foundation', name: '基础提升', builtIn: true },
  { id: 'research', name: '研究探索', builtIn: true },
  { id: 'custom', name: '自定义', builtIn: true },
]

function getCategoryLabel(categories: ProfileCategory[], categoryId: ProfileCategoryId) {
  return categories.find((item) => item.id === categoryId)?.name ?? '自定义'
}

const initialProfiles: LearningProfileWorkspace[] = [
  {
    id: 'agentscope-practice',
    name: 'AgentScope 实战',
    summary: '以本地智能体项目为目标',
    categoryId: 'project',
    stats: { paths: '03', resources: '24', completion: '68%', focus: '05h 20m' },
    activities: [
      { title: '完成 AgentScope 消息模型梳理', meta: '学习路径 · 18 分钟前', progress: 100 },
      { title: '整理 FastAPI 智能体接口笔记', meta: '知识资源 · 昨天', progress: 72 },
      { title: '搭建本地工作流草稿', meta: '学习路径 · 周一', progress: 38 },
    ],
  },
  {
    id: 'backend-foundation',
    name: '后端工程基础',
    summary: '补齐 API、数据库与测试能力',
    categoryId: 'foundation',
    stats: { paths: '02', resources: '46', completion: '42%', focus: '03h 45m' },
    activities: [
      { title: '复习依赖注入与分层边界', meta: '学习路径 · 今天', progress: 65 },
      { title: '归档 SQLite 事务示例', meta: '知识资源 · 昨天', progress: 100 },
    ],
  },
  {
    id: 'vector-retrieval',
    name: '向量检索研究',
    summary: '围绕 Zvec 与本地知识库实验',
    categoryId: 'research',
    stats: { paths: '01', resources: '18', completion: '25%', focus: '02h 10m' },
    activities: [
      { title: '比较文本切片策略', meta: '学习路径 · 周二', progress: 45 },
      { title: '导入 Zvec API 资料', meta: '知识资源 · 周一', progress: 100 },
    ],
  },
]

function toWorkspaceProfile(profile: LearningProfile, fallbackCategoryId: string): LearningProfileWorkspace {
  const stats = profile.stats ?? {}
  return {
    id: profile.id,
    name: profile.name,
    summary: profile.summary,
    categoryId: profile.categoryId ?? fallbackCategoryId,
    stats: {
      paths: String(stats.pathCount ?? '00').padStart(2, '0'),
      resources: String(stats.resourceCount ?? '00').padStart(2, '0'),
      completion: `${stats.completionPercent ?? 0}%`,
      focus: String(stats.focusDuration ?? '00h 00m'),
    },
    activities: [],
  }
}

function createInitialSections() {
  return Object.fromEntries(initialProfiles.map((profile) => [profile.id, 'overview'])) as Record<string, LearningSection>
}

function createInitialSessions() {
  return Object.fromEntries(
    initialProfiles.map((profile) => [profile.id, createLearningProfileSession(profile.name)]),
  ) as Record<string, LearningProfileSession>
}

export function LearningModuleView() {
  const [profiles, setProfiles] = useState(initialProfiles)
  const [categories, setCategories] = useState(initialCategories)
  const [activeProfileId, setActiveProfileId] = useState(initialProfiles[0].id)
  const [sectionsByProfile, setSectionsByProfile] = useState(createInitialSections)
  const [sessionsByProfile, setSessionsByProfile] = useState(createInitialSessions)
  const [pickerOpen, setPickerOpen] = useState(false)
  const [categoryFilter, setCategoryFilter] = useState('ALL')
  const [profileQuery, setProfileQuery] = useState('')
  const [renaming, setRenaming] = useState(false)
  const [nameDraft, setNameDraft] = useState('')
  const [categoryManagerOpen, setCategoryManagerOpen] = useState(false)
  const [categoryDraft, setCategoryDraft] = useState('')
  const [editingCategoryId, setEditingCategoryId] = useState<string | null>(null)
  const [apiError, setApiError] = useState('')

  useEffect(() => {
    let active = true
    async function loadWorkspace() {
      try {
        const [loadedCategories, loadedProfiles] = await Promise.all([
          listLearningCategories(),
          listLearningProfiles(),
        ])
        if (!active) return
        const fallbackCategoryId = loadedCategories.find((category) => category.name === '自定义')?.id ?? loadedCategories[0]?.id ?? ''
        const workspaceProfiles = loadedProfiles.map((profile) => toWorkspaceProfile(profile, fallbackCategoryId))
        const sessions = Object.fromEntries(await Promise.all(loadedProfiles.map(async (profile) => {
          const conversation = await getLearningConversation(profile.id)
          return [profile.id, toLearningSession(conversation, profile.name)] as const
        })))
        setCategories(loadedCategories)
        setProfiles(workspaceProfiles)
        setSessionsByProfile(sessions)
        setSectionsByProfile(Object.fromEntries(workspaceProfiles.map((profile) => [profile.id, 'overview'])) as Record<string, LearningSection>)
        if (workspaceProfiles[0]) setActiveProfileId(workspaceProfiles[0].id)
        setApiError('')
      } catch {
        if (active) setApiError('无法连接 Local 后端，当前学习数据尚未同步。')
      }
    }
    void loadWorkspace()
    return () => { active = false }
  }, [])

  const activeProfile = profiles.find((profile) => profile.id === activeProfileId) ?? profiles[0]
  const activeSection = sectionsByProfile[activeProfile.id] ?? 'overview'
  const activeSession = sessionsByProfile[activeProfile.id] ?? createLearningProfileSession(activeProfile.name)
  const filteredProfiles = useMemo(() => {
    const query = profileQuery.trim().toLowerCase()
    return profiles.filter((profile) => {
      const categoryMatches = categoryFilter === 'ALL' || profile.categoryId === categoryFilter
      const queryMatches = !query || `${profile.name} ${profile.summary}`.toLowerCase().includes(query)
      return categoryMatches && queryMatches
    })
  }, [categoryFilter, profileQuery, profiles])

  function selectSection(section: LearningSection) {
    setSectionsByProfile((current) => ({ ...current, [activeProfile.id]: section }))
  }

  function updateActiveSession(session: LearningProfileSession) {
    setSessionsByProfile((current) => ({ ...current, [activeProfile.id]: session }))
  }

  async function createProfile() {
    const sequence = profiles.length + 1
    const categoryId = categories.find((category) => category.name === '自定义')?.id ?? categories[0]?.id ?? null
    try {
      const created = await createLearningProfile({ name: `新学习画像 ${sequence}`, summary: '通过独立对话逐步形成画像', categoryId })
      const profile = toWorkspaceProfile(created, categoryId ?? '')
      const conversation = await getLearningConversation(created.id)
      setProfiles((current) => [...current, profile])
      setSectionsByProfile((current) => ({ ...current, [profile.id]: 'conversation' }))
      setSessionsByProfile((current) => ({ ...current, [profile.id]: toLearningSession(conversation, profile.name) }))
      setActiveProfileId(profile.id)
      setPickerOpen(false)
      setNameDraft(profile.name)
      setRenaming(true)
      setApiError('')
    } catch {
      setApiError('创建学习画像失败，请确认 Local 后端正在运行。')
    }
  }

  async function addCategory() {
    const name = categoryDraft.trim()
    if (!name || categories.some((category) => category.name.toLowerCase() === name.toLowerCase())) return
    try {
      const category = await createLearningCategory(name)
      setCategories((current) => [...current, category])
      setCategoryDraft('')
      setApiError('')
    } catch {
      setApiError('创建画像分类失败，分类名称可能已经存在。')
    }
  }

  async function saveCategoryName() {
    if (!editingCategoryId) return
    const name = categoryDraft.trim()
    if (!name || categories.some((category) => category.id !== editingCategoryId && category.name.toLowerCase() === name.toLowerCase())) return
    try {
      const category = await renameLearningCategory(editingCategoryId, name)
      setCategories((current) => current.map((item) => item.id === editingCategoryId ? category : item))
      setEditingCategoryId(null)
      setCategoryDraft('')
      setApiError('')
    } catch {
      setApiError('重命名分类失败，内置分类不可修改。')
    }
  }

  async function removeCategory(categoryId: string) {
    const category = categories.find((item) => item.id === categoryId)
    if (!category || category.builtIn || profiles.some((profile) => profile.categoryId === categoryId)) return
    try {
      await deleteLearningCategory(categoryId)
      setCategories((current) => current.filter((item) => item.id !== categoryId))
      if (categoryFilter === categoryId) setCategoryFilter('ALL')
      setApiError('')
    } catch {
      setApiError('删除分类失败，请确认分类为空且不是内置分类。')
    }
  }

  async function archiveProfile(profileId: string, categoryId: string) {
    if (!categories.some((category) => category.id === categoryId)) return
    try {
      await updateLearningProfile(profileId, { categoryId })
      setProfiles((current) => current.map((profile) => profile.id === profileId ? { ...profile, categoryId } : profile))
      setApiError('')
    } catch {
      setApiError('画像归档失败。')
    }
  }

  function switchProfile(profileId: string) {
    setActiveProfileId(profileId)
    setPickerOpen(false)
    setRenaming(false)
    setNameDraft('')
  }

  function startRename() {
    setNameDraft(activeProfile.name)
    setRenaming(true)
    setPickerOpen(false)
  }

  async function saveProfileName() {
    const nextName = nameDraft.trim()
    if (!nextName) return

    const previousName = activeProfile.name
    try {
      await updateLearningProfile(activeProfile.id, { name: nextName })
    } catch {
      setApiError('画像重命名失败。')
      return
    }
    setProfiles((current) => current.map((profile) => (
      profile.id === activeProfile.id ? { ...profile, name: nextName } : profile
    )))
    setSessionsByProfile((current) => {
      const session = current[activeProfile.id]
      if (!session || session.messages.length !== 1) return current
      return {
        ...current,
        [activeProfile.id]: {
          ...session,
          messages: session.messages.map((message) => ({
            ...message,
            content: message.content.replace(`“${previousName}”`, `“${nextName}”`),
          })),
        },
      }
    })
    setRenaming(false)
    setApiError('')
  }

  async function sendProfileMessage(content: string) {
    try {
      const exchange = await sendLearningMessage(activeProfile.id, content)
      const session = toLearningSession(exchange, activeProfile.name)
      setProfiles((current) => current.map((profile) => profile.id === activeProfile.id ? toWorkspaceProfile(exchange.profile, profile.categoryId) : profile))
      setApiError('')
      return session
    } catch {
      setApiError('消息保存失败，请检查 Local 后端连接。')
      return undefined
    }
  }

  function cancelRename() {
    setRenaming(false)
    setNameDraft('')
  }

  return (
    <section className="learning-module">
      <header className="learning-module-header">
        <div>
          <span className="eyebrow">LEARNING WORKSPACES</span>
          <h1>学习任务</h1>
          <p>每个学习画像都是独立工作空间，分别维护自己的对话、概览、路径、资源和辅导上下文。</p>
        </div>
        <Button theme="primary" icon={<AddIcon />} onClick={createProfile}>新建学习画像</Button>
      </header>
      {apiError && <div className="learning-api-error">{apiError}</div>}

      <section className="learning-profile-selector" aria-label="学习画像选择器">
        <div className="active-profile-selector">
          <div className="active-profile-leading">
            <span className="active-profile-icon"><UserListIcon /></span>
            {renaming ? (
              <div className="profile-name-editor">
                <Input
                  autofocus
                  maxlength={32}
                  value={nameDraft}
                  placeholder="输入学习画像名称"
                  onChange={setNameDraft}
                  onEnter={saveProfileName}
                />
                <Button shape="square" theme="primary" aria-label="保存画像名称" icon={<CheckIcon />} disabled={!nameDraft.trim()} onClick={saveProfileName} />
                <Button shape="square" variant="text" aria-label="取消重命名" icon={<CloseIcon />} onClick={cancelRename} />
              </div>
            ) : (
              <div className="active-profile-copy">
                <span><Tag size="small" variant="light">{getCategoryLabel(categories, activeProfile.categoryId)}</Tag> 当前学习画像</span>
                <strong>{activeProfile.name}</strong>
                <small>{activeProfile.summary}</small>
              </div>
            )}
          </div>
          {!renaming && (
            <div className="active-profile-actions">
              <Button variant="text" icon={<EditIcon />} onClick={startRename}>重命名</Button>
              <Button
                variant="outline"
                suffix={<ChevronDownIcon className={pickerOpen ? 'is-rotated' : ''} />}
                onClick={() => setPickerOpen((current) => !current)}
              >
                {pickerOpen ? '收起画像' : '切换画像'}
              </Button>
            </div>
          )}
        </div>

        {pickerOpen && (
          <div className="profile-picker-panel">
            <aside className="profile-category-list" aria-label="画像分类">
              <div className="profile-category-heading-row">
                <div className="profile-category-heading">画像分类</div>
                <Button shape="square" size="small" variant="text" icon={<AddIcon />} aria-label="管理画像分类" title="管理画像分类" onClick={() => setCategoryManagerOpen((current) => !current)} />
              </div>
              <button className={categoryFilter === 'ALL' ? 'is-active' : ''} type="button" onClick={() => setCategoryFilter('ALL')}>
                <span>全部画像</span><small>{profiles.length}</small>
              </button>
              {categories.map((category) => {
                const count = profiles.filter((profile) => profile.categoryId === category.id).length
                return (
                  <button
                    className={categoryFilter === category.id ? 'is-active' : ''}
                    key={category.id}
                    type="button"
                    onClick={() => setCategoryFilter(category.id)}
                  >
                    <span>{category.name}</span>
                    <small>{count}</small>
                  </button>
                )
              })}
              {categoryManagerOpen && (
                <div className="category-manager">
                  <div className="category-manager-title">自定义分类</div>
                  <div className="category-manager-form">
                    <Input size="small" value={categoryDraft} placeholder="分类名称" maxlength={24} onChange={setCategoryDraft} onEnter={editingCategoryId ? saveCategoryName : addCategory} />
                    <Button shape="square" size="small" theme="primary" icon={<CheckIcon />} aria-label={editingCategoryId ? '保存分类' : '添加分类'} onClick={editingCategoryId ? saveCategoryName : addCategory} disabled={!categoryDraft.trim()} />
                    {editingCategoryId && <Button shape="square" size="small" variant="text" icon={<CloseIcon />} aria-label="取消编辑分类" onClick={() => { setEditingCategoryId(null); setCategoryDraft('') }} />}
                  </div>
                  {categories.filter((category) => !category.builtIn).map((category) => {
                    const count = profiles.filter((profile) => profile.categoryId === category.id).length
                    return <div className="category-manager-item" key={category.id}><span>{category.name} ({count})</span><span><Button shape="square" size="small" variant="text" icon={<EditIcon />} aria-label={`重命名${category.name}`} title={`重命名${category.name}`} onClick={() => { setEditingCategoryId(category.id); setCategoryDraft(category.name) }} /><Button shape="square" size="small" variant="text" theme="danger" icon={<DeleteIcon />} aria-label={`删除${category.name}`} title={count > 0 ? '分类有画像时不能删除' : `删除${category.name}`} disabled={count > 0} onClick={() => removeCategory(category.id)} /></span></div>
                  })}
                </div>
              )}
            </aside>
            <div className="profile-picker-main">
              <div className="profile-picker-toolbar">
                <div className="profile-search-field">
                  <SearchIcon />
                  <Input value={profileQuery} placeholder="搜索画像名称或描述" clearable onChange={setProfileQuery} />
                </div>
                <span>找到 {filteredProfiles.length} 个画像</span>
              </div>
              {filteredProfiles.length > 0 ? (
                <div className="profile-picker-results">
                  {filteredProfiles.map((profile) => (
                    <div
                      className={profile.id === activeProfile.id ? 'is-active' : ''}
                      key={profile.id}
                    >
                      <button className="profile-result-main" type="button" onClick={() => switchProfile(profile.id)}>
                        <span className="profile-result-icon"><UserListIcon /></span>
                        <span className="profile-result-copy">
                          <span><small>{getCategoryLabel(categories, profile.categoryId)}</small>{profile.id === activeProfile.id && <em>当前</em>}</span>
                          <strong>{profile.name}</strong>
                          <small>{profile.summary}</small>
                        </span>
                        <ChevronDownIcon />
                      </button>
                      <label className="profile-archive-control">
                        <span>归档到</span>
                        <select aria-label={`将${profile.name}归档到分类`} value={profile.categoryId} onChange={(event) => archiveProfile(profile.id, event.target.value)}>
                          {categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
                        </select>
                      </label>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="empty-profile-results">
                  <SearchIcon />
                  <strong>没有匹配的学习画像</strong>
                  <span>尝试更换分类或搜索关键词。</span>
                </div>
              )}
            </div>
          </div>
        )}
      </section>

      <nav className="learning-tabs" aria-label={`${activeProfile.name}功能导航`}>
        {sections.map((item) => (
          <button
            className={activeSection === item.value ? 'is-active' : ''}
            key={item.value}
            type="button"
            onClick={() => selectSection(item.value)}
          >
            {item.icon}
            <span>{item.label}</span>
          </button>
        ))}
      </nav>

      {activeSection === 'conversation' && (
        <LearningProfileChat
          profileName={activeProfile.name}
          session={activeSession}
          onSessionChange={updateActiveSession}
          onSendMessage={sendProfileMessage}
        />
      )}
      {activeSection === 'overview' && <LearningOverview profile={activeProfile} onSelectSection={selectSection} />}
      {activeSection === 'paths' && <LearningPlaceholder profileName={activeProfile.name} icon={<ChartIcon />} eyebrow="LEARNING PATHS" title="学习路径" description="根据当前画像的目标、基础和节奏组织阶段、知识点与可执行任务。" actionLabel="创建学习路径" />}
      {activeSection === 'resources' && <LearningPlaceholder profileName={activeProfile.name} icon={<FolderOpenIcon />} eyebrow="KNOWLEDGE ASSETS" title="知识资源" description="只展示和当前画像关联的本地文档、学习笔记、文件原文与向量索引。" actionLabel="导入学习资源" />}
      {activeSection === 'tutor' && <LearningPlaceholder profileName={activeProfile.name} icon={<BookOpenIcon />} eyebrow="LEARNING TUTOR" title="学习辅导" description="使用当前画像、学习路径和专属资源作为上下文进行独立辅导。" actionLabel="开始学习辅导" />}
    </section>
  )
}

type LearningOverviewProps = {
  profile: LearningProfileWorkspace
  onSelectSection: (section: LearningSection) => void
}

function LearningOverview({ profile, onSelectSection }: LearningOverviewProps) {
  return (
    <div className="learning-overview">
      <section className="stat-grid" aria-label={`${profile.name}学习概览`}>
        <StatCard icon={<ChartIcon />} label="学习路径" value={profile.stats.paths} hint="当前画像专属路径" tone="blue" />
        <StatCard icon={<FileIcon />} label="知识资源" value={profile.stats.resources} hint="仅统计关联资源" tone="teal" />
        <StatCard icon={<CheckCircleIcon />} label="任务完成" value={profile.stats.completion} hint="按当前画像计算" tone="green" />
        <StatCard icon={<TimeIcon />} label="专注时长" value={profile.stats.focus} hint="当前画像累计" tone="orange" />
      </section>

      <section className="content-grid learning-content-grid">
        <Card className="panel-card activity-panel" bordered={false}>
          <div className="panel-heading">
            <div>
              <span className="eyebrow">PROFILE ACTIVITY</span>
              <h2>{profile.name}的最近进展</h2>
            </div>
            <Button variant="text" suffix={<ArrowRightIcon />} onClick={() => onSelectSection('paths')}>查看路径</Button>
          </div>
          {profile.activities.length > 0 ? (
            <div className="activity-list">
              {profile.activities.map((item) => (
                <div className="activity-item" key={item.title}>
                  <div className="activity-icon"><CheckCircleIcon /></div>
                  <div className="activity-main">
                    <div className="activity-title-row">
                      <strong>{item.title}</strong>
                      <span>{item.progress}%</span>
                    </div>
                    <div className="activity-meta">{item.meta}</div>
                    <Progress percentage={item.progress} theme="line" size="small" status={item.progress === 100 ? 'success' : 'active'} />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-profile-activity">
              <strong>还没有学习记录</strong>
              <span>先通过学习对话形成画像，再创建第一条学习路径。</span>
              <Button variant="outline" onClick={() => onSelectSection('conversation')}>打开学习对话</Button>
            </div>
          )}
        </Card>

        <Card className="panel-card learning-actions-panel" bordered={false}>
          <div className="panel-heading compact">
            <div>
              <span className="eyebrow">PROFILE TOOLS</span>
              <h2>当前画像工具</h2>
            </div>
          </div>
          <div className="learning-quick-actions">
            <LearningAction icon={<ChatIcon />} label="继续学习对话" detail="画像随对话持续更新" onClick={() => onSelectSection('conversation')} />
            <LearningAction icon={<ChartIcon />} label="继续学习路径" detail="查看当前画像的任务" onClick={() => onSelectSection('paths')} />
            <LearningAction icon={<SearchIcon />} label="检索学习资源" detail="仅检索关联知识库" onClick={() => onSelectSection('resources')} />
            <LearningAction icon={<BookOpenIcon />} label="询问学习辅导" detail="携带当前画像上下文" onClick={() => onSelectSection('tutor')} />
          </div>
        </Card>
      </section>
    </div>
  )
}

type StatCardProps = {
  icon: ReactNode
  label: string
  value: string
  hint: string
  tone: 'blue' | 'teal' | 'green' | 'orange'
}

function StatCard({ icon, label, value, hint, tone }: StatCardProps) {
  return (
    <Card className="stat-card" bordered={false}>
      <div className={`stat-icon ${tone}`}>{icon}</div>
      <div className="stat-label">{label}</div>
      <strong className="stat-value">{value}</strong>
      <span className="stat-hint">{hint}</span>
    </Card>
  )
}

type LearningActionProps = {
  icon: ReactElement
  label: string
  detail: string
  onClick: () => void
}

function LearningAction({ icon, label, detail, onClick }: LearningActionProps) {
  return (
    <button className="learning-action" type="button" onClick={onClick}>
      <span className="learning-action-icon">{icon}</span>
      <span><strong>{label}</strong><small>{detail}</small></span>
      <ArrowRightIcon />
    </button>
  )
}

type LearningPlaceholderProps = {
  profileName: string
  icon: ReactNode
  eyebrow: string
  title: string
  description: string
  actionLabel: string
}

function LearningPlaceholder({ profileName, icon, eyebrow, title, description, actionLabel }: LearningPlaceholderProps) {
  return (
    <section className="learning-placeholder">
      <Tag theme="primary" variant="light">{profileName}</Tag>
      <div className="placeholder-icon">{icon}</div>
      <span className="eyebrow">{eyebrow}</span>
      <h2>{title}</h2>
      <p>{description}</p>
      <Button theme="primary" icon={<AddIcon />}>{actionLabel}</Button>
      <Tag className="coming-tag" theme="warning" variant="light">业务接口将在 back-local 中接入</Tag>
    </section>
  )
}
