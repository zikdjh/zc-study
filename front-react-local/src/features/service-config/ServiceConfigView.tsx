import { useMemo, useState } from 'react'
import { Button, Card, Input, Switch, Tag } from 'tdesign-react'
import {
  AddIcon,
  ApiIcon,
  CheckCircleIcon,
  CloudIcon,
  CodeIcon,
  DataBaseIcon,
  DeleteIcon,
  EditIcon,
  ImageIcon,
  KeyIcon,
  LinkIcon,
  SearchIcon,
  VideoIcon,
} from 'tdesign-icons-react'
import {
  modelAdapters,
  modelCategories,
  searchProviders,
  type ModelAdapterDefinition,
  type ModelCategory,
  type SearchProviderDefinition,
} from './catalog'
import './serviceConfig.css'

type ConfigSection = 'models' | 'search'

type ModelDraft = {
  baseUrl: string
  modelId: string
  apiKey: string
  keyConfigured: boolean
  enabled: boolean
}

type SearchKey = {
  id: string
  label: string
  masked: string
  enabled: boolean
}

type SearchProviderState = SearchProviderDefinition & {
  enabled: boolean
  keys: SearchKey[]
}

const categoryIcons = {
  LLM: <CloudIcon />,
  IMAGE: <ImageIcon />,
  VIDEO: <VideoIcon />,
  EMBEDDING: <DataBaseIcon />,
}

function initialModelDraft(adapter: ModelAdapterDefinition): ModelDraft {
  return {
    baseUrl: adapter.defaultBaseUrl,
    modelId: '',
    apiKey: '',
    keyConfigured: false,
    enabled: false,
  }
}

export function ServiceConfigView() {
  const [section, setSection] = useState<ConfigSection>('models')
  const [category, setCategory] = useState<ModelCategory>('LLM')
  const [editingAdapterId, setEditingAdapterId] = useState<string>('anthropic-messages')
  const [modelDrafts, setModelDrafts] = useState<Record<string, ModelDraft>>(() =>
    Object.fromEntries(modelAdapters.map((adapter) => [adapter.id, initialModelDraft(adapter)])),
  )
  const [providers, setProviders] = useState<SearchProviderState[]>(() =>
    searchProviders.map((provider) => ({ ...provider, enabled: provider.code === 'SEARXNG', keys: [] })),
  )
  const [editingProvider, setEditingProvider] = useState<string>()
  const [keyLabel, setKeyLabel] = useState('')
  const [keyValue, setKeyValue] = useState('')
  const [testKeyword, setTestKeyword] = useState('')
  const [testNotice, setTestNotice] = useState('')
  const [modelNotice, setModelNotice] = useState('')

  const visibleAdapters = useMemo(
    () => modelAdapters.filter((adapter) => adapter.category === category),
    [category],
  )
  const editingAdapter = modelAdapters.find((adapter) => adapter.id === editingAdapterId)
  const editingDraft = editingAdapter ? modelDrafts[editingAdapter.id] : undefined

  function updateModelDraft(adapterId: string, patch: Partial<ModelDraft>) {
    setModelDrafts((current) => ({
      ...current,
      [adapterId]: { ...current[adapterId], ...patch },
    }))
  }

  function selectCategory(nextCategory: ModelCategory) {
    setCategory(nextCategory)
    const first = modelAdapters.find((adapter) => adapter.category === nextCategory)
    if (first) setEditingAdapterId(first.id)
  }

  function toggleProvider(code: string, enabled: boolean) {
    setProviders((current) => current.map((provider) => (
      provider.code === code ? { ...provider, enabled } : provider
    )))
  }

  function openKeyEditor(providerCode: string) {
    setKeyLabel('')
    setKeyValue('')
    setEditingProvider((current) => current === providerCode ? undefined : providerCode)
  }

  function saveModelConfig(adapter: ModelAdapterDefinition) {
    const draft = modelDrafts[adapter.id]
    if (!draft.baseUrl.trim() || !draft.modelId.trim()) return
    updateModelDraft(adapter.id, {
      apiKey: '',
      keyConfigured: draft.keyConfigured || Boolean(draft.apiKey.trim()),
      enabled: true,
    })
    setModelNotice(`${adapter.name} 已加入当前配置草稿；明文 API Key 已从页面状态清除。`)
  }

  function addKey(providerCode: string) {
    const apiKey = keyValue.trim()
    if (!apiKey) return
    const suffix = apiKey.slice(-4)
    const nextKey: SearchKey = {
      id: `${providerCode}-${Date.now()}`,
      label: keyLabel.trim() || 'API Key',
      masked: `••••••••${suffix}`,
      enabled: true,
    }
    setProviders((current) => current.map((provider) => (
      provider.code === providerCode
        ? { ...provider, keys: [...provider.keys, nextKey], enabled: true }
        : provider
    )))
    setKeyLabel('')
    setKeyValue('')
    setEditingProvider(undefined)
  }

  function removeKey(providerCode: string, keyId: string) {
    setProviders((current) => current.map((provider) => (
      provider.code === providerCode
        ? { ...provider, keys: provider.keys.filter((key) => key.id !== keyId) }
        : provider
    )))
  }

  function toggleKey(providerCode: string, keyId: string, enabled: boolean) {
    setProviders((current) => current.map((provider) => (
      provider.code === providerCode
        ? { ...provider, keys: provider.keys.map((key) => key.id === keyId ? { ...key, enabled } : key) }
        : provider
    )))
  }

  function requestSearchTest() {
    if (!testKeyword.trim()) return
    setTestNotice('已准备真实关键词测试；接入 FastAPI 搜索配置接口后执行，不使用端口探测代替搜索结果。')
  }

  return (
    <section className="service-config-view">
      <div className="page-intro compact-intro config-page-intro">
        <div>
          <span className="eyebrow">SERVICE CONFIGURATION</span>
          <h1>模型与搜索配置</h1>
          <p>模型按能力与适配层管理；搜索配置复用 Web 版固定供应商、多 Key 和真实关键词测试规则。</p>
        </div>
        <Tag theme="success" variant="light" icon={<CheckCircleIcon />}>本地密钥不写入浏览器存储</Tag>
      </div>

      <div className="config-section-tabs" role="tablist" aria-label="服务配置类型">
        <button className={section === 'models' ? 'is-active' : ''} type="button" onClick={() => setSection('models')}>
          <ApiIcon />
          <span><strong>模型配置</strong><small>协议与 Adapter</small></span>
        </button>
        <button className={section === 'search' ? 'is-active' : ''} type="button" onClick={() => setSection('search')}>
          <SearchIcon />
          <span><strong>搜索引擎</strong><small>Web 版供应商目录</small></span>
        </button>
      </div>

      {section === 'models' ? (
        <div className="model-config-layout">
          <aside className="model-category-list" aria-label="模型分类">
            {modelCategories.map((item) => (
              <button className={category === item.id ? 'is-active' : ''} key={item.id} type="button" onClick={() => selectCategory(item.id)}>
                <span className="category-icon">{categoryIcons[item.id]}</span>
                <span><strong>{item.label}</strong><small>{item.description}</small></span>
              </button>
            ))}
          </aside>

          <div className="model-config-main">
            <Card className="panel-card adapter-summary" bordered={false}>
              <div>
                <span className="eyebrow">ADAPTER BOUNDARY</span>
                <h2>{modelCategories.find((item) => item.id === category)?.label}</h2>
              </div>
              <div className="adapter-rule">
                <CodeIcon />
                <span>{category === 'LLM' ? '协议适配器统一工具调用、流式事件与错误格式' : '供应商必须先实现接口并在后端注册，界面只配置已注册实现'}</span>
              </div>
            </Card>

            <div className="adapter-card-grid">
              {visibleAdapters.map((adapter) => {
                const draft = modelDrafts[adapter.id]
                return (
                  <button className={`adapter-card ${editingAdapterId === adapter.id ? 'is-selected' : ''}`} key={adapter.id} type="button" onClick={() => setEditingAdapterId(adapter.id)}>
                    <span className="adapter-code">{adapter.shortCode}</span>
                    <span className="adapter-card-copy">
                      <span className="adapter-title-row">
                        <strong>{adapter.name}</strong>
                        <Tag size="small" theme={draft.enabled ? 'success' : 'default'} variant="light">{draft.enabled ? '已启用' : '未配置'}</Tag>
                      </span>
                      <small>{adapter.description}</small>
                      <span className="adapter-meta">{adapter.implementation}</span>
                    </span>
                    <EditIcon />
                  </button>
                )
              })}
            </div>

            {editingAdapter && editingDraft && (
              <Card className="panel-card model-editor" bordered={false}>
                <div className="panel-heading compact">
                  <div>
                    <span className="eyebrow">INSTANCE SETTINGS</span>
                    <h2>{editingAdapter.name}</h2>
                  </div>
                  <Switch value={editingDraft.enabled} onChange={(value) => updateModelDraft(editingAdapter.id, { enabled: Boolean(value) })} />
                </div>
                <div className="adapter-contract-row">
                  <span><small>接口</small><code>{editingAdapter.contract}</code></span>
                  <span><small>实现类</small><code>{editingAdapter.implementation}</code></span>
                  <span><small>协议端点</small><code>{editingAdapter.endpoint}</code></span>
                </div>
                <div className="config-form-grid">
                  <label>
                    <span>接口地址</span>
                    <Input value={editingDraft.baseUrl} placeholder="由实现类提供接口地址" prefixIcon={<LinkIcon />} onChange={(value) => updateModelDraft(editingAdapter.id, { baseUrl: value })} />
                  </label>
                  <label>
                    <span>模型 ID</span>
                    <Input value={editingDraft.modelId} placeholder="例如模型名称或部署 ID" onChange={(value) => updateModelDraft(editingAdapter.id, { modelId: value })} />
                  </label>
                  <label className="full-span">
                    <span>API Key</span>
                    <Input type="password" value={editingDraft.apiKey} placeholder={editingDraft.keyConfigured ? '已配置密钥，输入新值可替换' : '仅在提交时发送到后端'} prefixIcon={<KeyIcon />} onChange={(value) => updateModelDraft(editingAdapter.id, { apiKey: value })} />
                  </label>
                </div>
                <div className="editor-footer">
                  <span>保存接口接入后端后启用；当前页面不会持久化明文密钥。</span>
                  <Button theme="primary" disabled={!editingDraft.modelId.trim() || !editingDraft.baseUrl.trim()} onClick={() => saveModelConfig(editingAdapter)}>保存模型配置</Button>
                </div>
                {modelNotice && <div className="config-notice"><CheckCircleIcon />{modelNotice}</div>}
              </Card>
            )}
          </div>
        </div>
      ) : (
        <div className="search-config-section">
          <Card className="panel-card search-toolbar-card" bordered={false}>
            <div className="search-toolbar-copy">
              <span className="eyebrow">REAL SEARCH TEST</span>
              <h2>搜索引擎配置</h2>
              <p>供应商、协议和接口地址由系统固定管理，每个供应商允许配置多条 API Key。</p>
            </div>
            <div className="search-test-controls">
              <Input value={testKeyword} clearable placeholder="输入关键词获取真实搜索结果" prefixIcon={<SearchIcon />} onChange={setTestKeyword} onEnter={requestSearchTest} />
              <Button theme="primary" disabled={!testKeyword.trim()} onClick={requestSearchTest}>测试已启用供应商</Button>
            </div>
            {testNotice && <div className="config-notice"><CheckCircleIcon />{testNotice}</div>}
          </Card>

          <div className="search-provider-grid">
            {providers.map((provider) => (
              <Card className="panel-card search-provider-card" bordered={false} key={provider.code}>
                <div className="provider-heading">
                  <div>
                    <span className="provider-code">{provider.code}</span>
                    <h3>{provider.name}</h3>
                  </div>
                  <Switch value={provider.enabled} onChange={(value) => toggleProvider(provider.code, Boolean(value))} />
                </div>
                <div className="provider-endpoint"><LinkIcon /><span>{provider.endpoint}</span></div>
                <div className="provider-meta-row">
                  <Tag size="small" variant="light">优先级 {provider.priority}</Tag>
                  <span>{provider.keyless ? '无需 API Key' : `${provider.keys.filter((key) => key.enabled).length} / ${provider.keys.length} 条 Key 启用`}</span>
                </div>

                {!provider.keyless && (
                  <div className="provider-key-section">
                    <div className="key-section-heading">
                      <strong>API Key</strong>
                      <Button size="small" variant="text" icon={<AddIcon />} onClick={() => openKeyEditor(provider.code)}>添加</Button>
                    </div>
                    {editingProvider === provider.code && (
                      <div className="key-editor">
                        <Input value={keyLabel} placeholder="Key 名称" onChange={setKeyLabel} />
                        <Input type="password" value={keyValue} placeholder="粘贴 API Key" onChange={setKeyValue} />
                        <Button theme="primary" size="small" disabled={!keyValue.trim()} onClick={() => addKey(provider.code)}>加入配置</Button>
                      </div>
                    )}
                    {provider.keys.length ? (
                      <div className="configured-key-list">
                        {provider.keys.map((key) => (
                          <div className="configured-key-row" key={key.id}>
                            <span><strong>{key.label}</strong><code>{key.masked}</code></span>
                            <span>
                              <Switch size="small" value={key.enabled} onChange={(value) => toggleKey(provider.code, key.id, Boolean(value))} />
                              <Button shape="square" size="small" variant="text" theme="danger" aria-label={`删除 ${key.label}`} icon={<DeleteIcon />} onClick={() => removeKey(provider.code, key.id)} />
                            </span>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="empty-key-state">尚未配置 API Key</div>
                    )}
                  </div>
                )}
              </Card>
            ))}
          </div>
        </div>
      )}
    </section>
  )
}
