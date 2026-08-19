import { lazy, Suspense, useEffect, useMemo, useState, type ReactElement } from 'react'
import { Button, Card, ConfigProvider, Layout, Menu, Progress, Tag } from 'tdesign-react'
import {
  BookOpenIcon,
  ChatIcon,
  CheckCircleIcon,
  MenuFoldIcon,
  MenuUnfoldIcon,
  MoonIcon,
  PaletteIcon,
  RocketIcon,
  ServerIcon,
  SettingIcon,
  FolderOpenIcon,
} from 'tdesign-icons-react'
import { ChatView } from './features/chat/ChatView'
import { LearningModuleView } from './features/learning/LearningModuleView'
import { ResourceLibraryView } from './features/resources/ResourceLibraryView'
import { ThemeEditorView } from './features/theme-editor/ThemeEditorView'
import { deleteThemeBackground, hydrateThemeBackground, saveThemeBackground } from './themes/themeBackgroundStore'
import { deleteThemeConfiguration, listCustomThemes, saveThemeConfiguration } from './api/themeApi'
import { applyTheme, getAvailableThemes, getStoredTheme, saveTheme } from './themes/themeManager'
import { defaultThemeId, themePresets } from './themes/themePresets'
import type { ThemeId, ThemePreset } from './themes/themeTypes'
import './App.css'

const ServiceConfigView = lazy(async () => {
  const module = await import('./features/service-config/ServiceConfigView')
  return { default: module.ServiceConfigView }
})

type ViewKey = 'chat' | 'learning' | 'resources' | 'services' | 'settings' | 'theme-editor'

type NavigationItem = {
  value: ViewKey
  label: string
  icon: ReactElement
}

const navigation: NavigationItem[] = [
  { value: 'chat', label: '通用聊天', icon: <ChatIcon /> },
  { value: 'learning', label: '学习任务', icon: <BookOpenIcon /> },
  { value: 'resources', label: '资源库', icon: <FolderOpenIcon /> },
  { value: 'services', label: '服务配置', icon: <ServerIcon /> },
  { value: 'settings', label: '偏好设置', icon: <SettingIcon /> },
  { value: 'theme-editor', label: '主题编辑', icon: <PaletteIcon /> },
]

function App() {
  const [activeView, setActiveView] = useState<ViewKey>('chat')
  const [collapsed, setCollapsed] = useState(() => window.innerWidth <= 1100)
  const [themes, setThemes] = useState<ThemePreset[]>(() => getAvailableThemes())
  const [themeId, setThemeId] = useState<ThemeId>(defaultThemeId)

  const currentTheme = themes.find((theme) => theme.id === themeId) ?? themePresets[defaultThemeId]
  const activeItem = useMemo(
    () => navigation.find((item) => item.value === activeView) ?? navigation[0],
    [activeView],
  )

  useEffect(() => {
    let active = true
    const loadThemes = async () => {
      const storedTheme = getStoredTheme()
      let customThemes: ThemePreset[] = []
      try {
        customThemes = await listCustomThemes()
      } catch {
        customThemes = []
      }
      const availableThemes = await Promise.all([...getAvailableThemes(), ...customThemes].map(hydrateThemeBackground))
      if (!active) return
      setThemes(availableThemes)
      const selectedTheme = availableThemes.find((theme) => theme.id === storedTheme) ?? themePresets[defaultThemeId]
      setThemeId(selectedTheme.id)
      saveTheme(selectedTheme.id)
      applyTheme(selectedTheme)
    }
    void loadThemes()
    return () => { active = false }
  }, [])

  useEffect(() => {
    const compactLayout = window.matchMedia('(max-width: 1100px)')
    const syncSidebar = (event: MediaQueryListEvent | MediaQueryList) => setCollapsed(event.matches)

    syncSidebar(compactLayout)
    compactLayout.addEventListener('change', syncSidebar)
    return () => compactLayout.removeEventListener('change', syncSidebar)
  }, [])

  async function selectTheme(nextThemeId: ThemeId) {
    const configuredTheme = themes.find((theme) => theme.id === nextThemeId) ?? themePresets[defaultThemeId]
    const nextTheme = await hydrateThemeBackground(configuredTheme)
    setThemes((current) => current.map((theme) => theme.id === nextTheme.id ? nextTheme : theme))
    setThemeId(nextThemeId)
    applyTheme(nextTheme)
    saveTheme(nextThemeId)
  }

  async function saveEditedTheme(theme: ThemePreset, backgroundFile: File | null | undefined) {
    let imageKey = theme.background?.imageKey ?? null
    let runtimeImage = theme.background?.image ?? null

    if (backgroundFile instanceof File) {
      await saveThemeBackground(theme.id, backgroundFile)
      imageKey = theme.id
      runtimeImage = URL.createObjectURL(backgroundFile)
    } else if (backgroundFile === null) {
      await deleteThemeBackground(theme.id)
      imageKey = null
      runtimeImage = null
    }

    const storedTheme: ThemePreset = {
      ...theme,
      background: theme.background ? { ...theme.background, image: null, imageKey } : undefined,
    }
    const runtimeTheme: ThemePreset = {
      ...storedTheme,
      background: storedTheme.background ? { ...storedTheme.background, image: runtimeImage } : undefined,
    }

    await saveThemeConfiguration(storedTheme)
    const customThemes = await listCustomThemes()
    const availableThemes = await Promise.all([...getAvailableThemes(), ...customThemes].map(hydrateThemeBackground))
    setThemes(availableThemes)
    setThemeId(runtimeTheme.id)
    applyTheme(runtimeTheme)
    saveTheme(runtimeTheme.id)
  }

  async function deleteEditedTheme(themeIdToDelete: ThemeId) {
    await deleteThemeConfiguration(themeIdToDelete)
    await deleteThemeBackground(themeIdToDelete)
    const customThemes = await listCustomThemes()
    const availableThemes = await Promise.all([...getAvailableThemes(), ...customThemes].map(hydrateThemeBackground))
    const fallback = availableThemes.find((theme) => theme.id === themeId) ?? themePresets[defaultThemeId]
    setThemes(availableThemes)
    setThemeId(fallback.id)
    applyTheme(fallback)
    saveTheme(fallback.id)
    setActiveView('settings')
  }

  return (
    <ConfigProvider globalConfig={{ classPrefix: 't' }}>
      <div className={`app-shell ${collapsed ? 'is-collapsed' : ''}`}>
        <Layout className="app-layout">
          <Layout.Aside className="app-sidebar">
            <div className="brand-lockup">
              <div className="brand-mark" aria-hidden="true"><RocketIcon /></div>
              <div className="brand-copy">
                <strong>Agent Lab</strong>
                <span>Local workspace</span>
              </div>
            </div>

            <div className="sidebar-caption">本地智能工作区</div>
            <Menu
              className="sidebar-menu"
              theme="dark"
              value={activeView}
              collapsed={collapsed}
              width={['232px', '72px']}
              onChange={(value) => setActiveView(String(value) as ViewKey)}
            >
              {navigation.map((item) => (
                <Menu.MenuItem key={item.value} value={item.value} icon={item.icon}>
                  {item.label}
                </Menu.MenuItem>
              ))}
            </Menu>

            <div className="sidebar-footer">
              <div className="storage-indicator">
                <div className="storage-row">
                  <span>本地空间</span>
                  <span>42%</span>
                </div>
                <Progress percentage={42} size="small" theme="line" />
                <small>SQLite · Zvec · 文件存储</small>
              </div>
            </div>
          </Layout.Aside>

          <Layout className="workspace-layout">
            <Layout.Header className="workspace-header">
              <div className="header-leading">
                <Button
                  className="collapse-trigger"
                  shape="square"
                  variant="text"
                  aria-label={collapsed ? '展开导航' : '收起导航'}
                  icon={collapsed ? <MenuUnfoldIcon /> : <MenuFoldIcon />}
                  onClick={() => setCollapsed((value) => !value)}
                />
                <div className="breadcrumb-copy">
                  <span>Local 智能工作区</span>
                  <strong>{activeItem.label}</strong>
                </div>
              </div>
              <div className="header-actions">
                <Tag className="mode-tag" theme="primary" variant="light" icon={<MoonIcon />}>
                  本地模式
                </Tag>
                <Button
                  shape="square"
                  variant="text"
                  aria-label="切换到偏好设置"
                  icon={<PaletteIcon />}
                  onClick={() => setActiveView('settings')}
                />
              </div>
            </Layout.Header>

            <Layout.Content className="workspace-content">
              <main className={`content-frame ${activeView === 'chat' ? 'chat-content-frame' : ''}`}>
                {activeView === 'chat' && <ChatView />}
                {activeView === 'learning' && <LearningModuleView />}
                {activeView === 'resources' && <ResourceLibraryView />}
                {activeView === 'services' && (
                  <Suspense fallback={<div className="view-loading">正在加载服务配置...</div>}>
                    <ServiceConfigView />
                  </Suspense>
                )}
                {activeView === 'settings' && (
                  <SettingsView themes={themes} themeId={themeId} currentTheme={currentTheme} onSelectTheme={selectTheme} onOpenEditor={() => setActiveView('theme-editor')} />
                )}
                {activeView === 'theme-editor' && (
                  <ThemeEditorView baseTheme={currentTheme} onSave={saveEditedTheme} onCancel={() => setActiveView('settings')} onDelete={deleteEditedTheme} />
                )}
              </main>
            </Layout.Content>
          </Layout>
        </Layout>
      </div>
    </ConfigProvider>
  )
}

type SettingsViewProps = {
  themes: ThemePreset[]
  themeId: ThemeId
  currentTheme: ThemePreset
  onSelectTheme: (themeId: ThemeId) => void
  onOpenEditor: () => void
}

function SettingsView({ themes, themeId, currentTheme, onSelectTheme, onOpenEditor }: SettingsViewProps) {
  return (
    <section className="settings-view">
      <div className="page-intro compact-intro">
        <div>
          <span className="eyebrow">PREFERENCES</span>
          <h1>偏好设置</h1>
          <p>主题只影响本地界面呈现，不会改变业务数据和 API 契约。</p>
        </div>
      </div>
      <Card className="panel-card settings-card" bordered={false}>
        <div className="panel-heading">
          <div>
            <span className="eyebrow">APPEARANCE</span>
            <h2>界面主题</h2>
          </div>
          <Button variant="text" icon={<PaletteIcon />} onClick={onOpenEditor}>打开主题编辑器</Button>
        </div>
        <div className="theme-grid">
          {themes.map((theme) => (
            <button
              className={`theme-option ${theme.id === themeId ? 'is-selected' : ''}`}
              key={theme.id}
              type="button"
              onClick={() => onSelectTheme(theme.id)}
            >
              <span className="theme-swatch" style={{ background: theme.tokens.canvas }}>
                <span style={{ background: theme.tokens.brand }} />
                <span style={{ background: theme.tokens.sidebar }} />
                <span style={{ background: theme.tokens.surface }} />
              </span>
              <span className="theme-option-copy">
                <strong>{theme.label}</strong>
                <small>{theme.description}</small>
              </span>
              {theme.id === themeId && <CheckCircleIcon className="theme-check" />}
            </button>
          ))}
        </div>
        <div className="active-theme-note">
          <span className="status-dot online" />
          <span>当前使用 {currentTheme.label}</span>
        </div>
      </Card>
      <Card className="panel-card settings-card settings-note" bordered={false}>
        <div className="panel-heading compact">
          <div>
            <span className="eyebrow">LOCAL DATA</span>
            <h2>本地数据边界</h2>
          </div>
        </div>
        <div className="data-boundary-grid">
          <div><strong>SQLite</strong><span>主业务数据、会话与学习任务</span></div>
          <div><strong>Zvec</strong><span>画像、知识点与资源向量</span></div>
          <div><strong>DiskCache</strong><span>可重建的派生缓存</span></div>
          <div><strong>Local files</strong><span>资源文件与导入导出</span></div>
        </div>
      </Card>
    </section>
  )
}

export default App
