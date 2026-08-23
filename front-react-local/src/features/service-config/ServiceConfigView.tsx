import { useEffect, useMemo, useState, type ReactNode } from 'react'
import { Button, Card, Input, InputNumber, Select, Switch, Tag } from 'tdesign-react'
import {
  AddIcon,
  CheckCircleIcon,
  ChevronDownIcon,
  ChevronUpIcon,
  CloseIcon,
  CloudIcon,
  DeleteIcon,
  EditIcon,
  ImageIcon,
  KeyIcon,
  LinkIcon,
  SearchIcon,
  SettingIcon,
  TextIcon,
  VideoIcon,
} from 'tdesign-icons-react'
import {
  modelAdapters,
  modelCategories,
  searchProviders,
  type ModelAdapterDefinition,
  type ModelCategory,
  type OpenAiApiFormat,
  type SearchProviderDefinition,
} from './catalog'
import {
  deleteModelConfiguration,
  listModelConfigurations,
  saveModelConfiguration,
  testModelConfiguration,
  type ModelConfiguration,
} from '../../api/modelConfigurationApi'
import {
  addSearchProviderKey,
  getSearchConfiguration,
  getSiliconFlowSetting,
  removeSearchProviderKey,
  saveSiliconFlowSetting,
  setSearchProviderEnabled,
  setSearchProviderKeyEnabled,
  testSearchProvider,
  type SearchTestResponse,
} from '../../api/systemSettingsApi'
import './serviceConfig.css'

type ModelDraft = {
  configurationId?: string
  name: string
  baseUrl: string
  modelId: string
  apiFormat?: OpenAiApiFormat
  contextWindow?: number
  compressionContextWindow?: number
  maxDimension?: number
  supportsImages: boolean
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

type SearchProviderDisplay = SearchProviderState & {
  isGroup?: boolean
  isGroupChild?: boolean
}

type ServiceCategory = ModelCategory | 'SEARCH' | 'OTHER'
type ProviderFilter = 'ALL' | 'ENABLED' | 'KEYLESS'
type SearchProviderTestState = {
  status: 'testing' | 'success' | 'error'
  message: string
  httpStatus?: number
  total?: number
  durationMs?: number
}
type ModelTestFeedback = {
  status: 'testing' | 'success' | 'error'
  message: string
}

const batchSearchProviderCodes = new Set(['ANYSEARCH', 'TAVILY', 'EXA', 'QUERIT', 'FIRECRAWL', 'BAIDU_AI_SEARCH', 'BAIDU_AI_SEARCH_FAST', 'BAIDU_WEB_SEARCH'])
const baiduVariantCodes = new Set(['BAIDU_AI_SEARCH', 'BAIDU_AI_SEARCH_FAST', 'BAIDU_WEB_SEARCH', 'BAIDU_IMAGE_SIMILAR'])

const categoryIcons: Partial<Record<ModelCategory, ReactNode>> = {
  LLM: <CloudIcon />,
}

function isConfigurableAdapter(adapter: ModelAdapterDefinition) {
  return adapter.category === 'LLM' || Boolean(adapter.defaultBaseUrl && adapter.defaultModelId)
}

function initialModelDraft(adapter: ModelAdapterDefinition): ModelDraft {
  return {
    name: '',
    baseUrl: adapter.defaultBaseUrl,
    modelId: adapter.defaultModelId ?? '',
    apiFormat: adapter.protocol === 'OPENAI' ? 'CHAT_COMPLETIONS' : undefined,
    contextWindow: adapter.category === 'LLM' ? 128000 : undefined,
    compressionContextWindow: adapter.category === 'LLM' ? 96000 : undefined,
    maxDimension: adapter.category === 'EMBEDDING' ? adapter.defaultMaxDimension : undefined,
    supportsImages: false,
    apiKey: '',
    keyConfigured: false,
    enabled: true,
  }
}

export function ServiceConfigView() {
  const [category, setCategory] = useState<ServiceCategory>('LLM')
  const [editingAdapterId, setEditingAdapterId] = useState<string>('anthropic-messages')
  const [modelDrafts, setModelDrafts] = useState<Record<string, ModelDraft>>(() =>
    Object.fromEntries(modelAdapters.map((adapter) => [adapter.id, initialModelDraft(adapter)])),
  )
  const [modelConfigurations, setModelConfigurations] = useState<ModelConfiguration[]>([])
  const [providers, setProviders] = useState<SearchProviderState[]>(() =>
    searchProviders.map((provider) => ({ ...provider, enabled: provider.code === 'SEARXNG', keys: [] })),
  )
  const [expandedProviders, setExpandedProviders] = useState<Record<string, boolean>>({})
  const [editingProvider, setEditingProvider] = useState<string>()
  const [keyLabel, setKeyLabel] = useState('')
  const [keyValue, setKeyValue] = useState('')
  const [testKeyword, setTestKeyword] = useState('')
  const [searchTestImageBase64, setSearchTestImageBase64] = useState('')
  const [searchTestImageName, setSearchTestImageName] = useState('')
  const [searchTestProvider, setSearchTestProvider] = useState('')
  const [providerQuery, setProviderQuery] = useState('')
  const [providerFilter, setProviderFilter] = useState<ProviderFilter>('ALL')
  const [searchConfigNotice, setSearchConfigNotice] = useState('')
  const [searchConfigLoading, setSearchConfigLoading] = useState(true)
  const [testDialogOpen, setTestDialogOpen] = useState(false)
  const [testNotice, setTestNotice] = useState('')
  const [testNoticeTone, setTestNoticeTone] = useState<'success' | 'error' | 'loading'>('success')
  const [searchTestProviderCode, setSearchTestProviderCode] = useState('')
  const [searchTestLoading, setSearchTestLoading] = useState(false)
  const [searchTestResult, setSearchTestResult] = useState<SearchTestResponse>()
  const [searchProviderTests, setSearchProviderTests] = useState<Record<string, SearchProviderTestState>>({})
  const [batchSearchTesting, setBatchSearchTesting] = useState(false)
  const [, setModelNotice] = useState('')
  const [testingModelId, setTestingModelId] = useState<string>()
  const [modelTestFeedback, setModelTestFeedback] = useState<Record<string, ModelTestFeedback>>({})
  const [modelEditorOpen, setModelEditorOpen] = useState(false)
  const [siliconFlowApiKey, setSiliconFlowApiKey] = useState('')
  const [siliconFlowKeyConfigured, setSiliconFlowKeyConfigured] = useState(false)
  const [siliconFlowKeyMasked, setSiliconFlowKeyMasked] = useState<string>()
  const [otherConfigNotice, setOtherConfigNotice] = useState('')
  const [savingOtherConfig, setSavingOtherConfig] = useState(false)

  const visibleAdapters = useMemo(
    () => category === 'SEARCH' || category === 'OTHER'
      ? []
      : category === 'LLM'
        ? modelAdapters.filter((adapter) => adapter.id === 'openai-compatible')
        : modelAdapters.filter((adapter) => adapter.category === category && isConfigurableAdapter(adapter)),
    [category],
  )
  const editingAdapter = modelAdapters.find((adapter) => adapter.id === editingAdapterId)
  const editingDraft = editingAdapter ? modelDrafts[editingAdapter.id] : undefined
  const editingCustomizable = editingAdapter?.category === 'LLM'
  const editingLlmInterface = editingAdapter?.category === 'LLM'
    ? editingAdapter.protocol === 'OPENAI'
      ? `${editingAdapter.id}:${editingDraft?.apiFormat ?? 'CHAT_COMPLETIONS'}`
      : editingAdapter.id
    : undefined
  const filteredProviders = useMemo(() => {
    const query = providerQuery.trim().toLowerCase()
    return providers.filter((provider) => {
      const matchesFilter = providerFilter === 'ALL'
        || (providerFilter === 'ENABLED' && provider.enabled)
        || (providerFilter === 'KEYLESS' && provider.keyless)
      const matchesQuery = !query
        || provider.name.toLowerCase().includes(query)
        || provider.code.toLowerCase().includes(query)
        || provider.endpoint.toLowerCase().includes(query)
      return matchesFilter && matchesQuery
    })
  }, [providerFilter, providerQuery, providers])
  const visibleProviders = useMemo<SearchProviderDisplay[]>(() => {
    const baiduChildren = filteredProviders
      .filter((provider) => baiduVariantCodes.has(provider.code))
      .map((provider) => ({ ...provider, isGroupChild: true }))
    const regularProviders = filteredProviders.filter((provider) => !baiduVariantCodes.has(provider.code))
    if (!baiduChildren.length) return regularProviders
    const firstBaiduIndex = filteredProviders.findIndex((provider) => baiduVariantCodes.has(provider.code))
    const groupKeys = baiduChildren.reduce<SearchKey[]>((keys, provider) => {
      for (const key of provider.keys) {
        if (!keys.some((item) => item.id === key.id)) keys.push(key)
      }
      return keys
    }, [])
    const group: SearchProviderDisplay = {
      code: 'BAIDU_GROUP',
      name: '百度搜索',
      endpoint: 'https://qianfan.baidubce.com',
      priority: 'P1',
      enabled: baiduChildren.some((provider) => provider.enabled),
      keys: groupKeys,
      isGroup: true,
    }
    const insertAt = Math.min(firstBaiduIndex, regularProviders.length)
    return [
      ...regularProviders.slice(0, insertAt),
      group,
      ...(expandedProviders.BAIDU_GROUP ? baiduChildren : []),
      ...regularProviders.slice(insertAt),
    ]
  }, [expandedProviders.BAIDU_GROUP, filteredProviders])
  const batchTestProviders = useMemo(
    () => providers.filter((provider) => (
      batchSearchProviderCodes.has(provider.code)
      && provider.enabled
      && provider.keys.some((key) => key.enabled)
    )),
    [providers],
  )

  useEffect(() => {
    getSearchConfiguration()
      .then((configurations) => {
        setProviders((current) => current.map((provider) => {
          const saved = configurations.find((item) => item.code === provider.code)
          return saved ? { ...provider, enabled: saved.enabled, keys: saved.keys } : provider
        }))
      })
      .catch(() => setSearchConfigNotice('无法加载搜索配置，请确认 Local 后端正在运行。'))
      .finally(() => setSearchConfigLoading(false))
  }, [])

  useEffect(() => {
    listModelConfigurations()
      .then((models) => {
        setModelConfigurations(models)
        setModelNotice('')
      })
      .catch(() => setModelNotice('无法加载模型配置，请确认 Local 后端正在运行。'))
  }, [])

  useEffect(() => {
    getSiliconFlowSetting()
      .then((setting) => {
        setSiliconFlowKeyConfigured(setting.keyConfigured)
        setSiliconFlowKeyMasked(setting.apiKeyMasked ?? undefined)
      })
      .catch(() => setOtherConfigNotice('无法加载其它配置，请确认 Local 后端正在运行。'))
  }, [])

  function updateModelDraft(adapterId: string, patch: Partial<ModelDraft>) {
    setModelDrafts((current) => ({
      ...current,
      [adapterId]: { ...current[adapterId], ...patch },
    }))
  }

  function selectCategory(nextCategory: ServiceCategory) {
    setCategory(nextCategory)
    if (nextCategory === 'SEARCH' || nextCategory === 'OTHER') return
    const first = nextCategory === 'LLM'
      ? modelAdapters.find((adapter) => adapter.id === 'openai-compatible')
      : modelAdapters.find((adapter) => adapter.category === nextCategory && isConfigurableAdapter(adapter))
    setEditingAdapterId(first?.id ?? '')
    setModelEditorOpen(false)
  }

  async function saveOtherConfig() {
    if (!siliconFlowApiKey.trim() && !siliconFlowKeyConfigured) {
      setOtherConfigNotice('请输入硅基流动 API 密钥。')
      return
    }
    setSavingOtherConfig(true)
    setOtherConfigNotice('')
    try {
      const setting = await saveSiliconFlowSetting(siliconFlowApiKey)
      setSiliconFlowApiKey('')
      setSiliconFlowKeyConfigured(setting.keyConfigured)
      setSiliconFlowKeyMasked(setting.apiKeyMasked ?? undefined)
      setOtherConfigNotice('硅基流动 API 密钥已保存。')
    } catch {
      setOtherConfigNotice('保存失败，请确认 Local 后端正在运行。')
    } finally {
      setSavingOtherConfig(false)
    }
  }

  function resetModelDraft(adapter: ModelAdapterDefinition) {
    setModelDrafts((current) => ({ ...current, [adapter.id]: initialModelDraft(adapter) }))
  }

  function openModelEditor(adapterId: string) {
    const adapter = modelAdapters.find((item) => item.id === adapterId)
    if (!adapter) return
    setEditingAdapterId(adapter.id)
    // Every add entry point starts from a clean draft; editModelConfig is the only edit path.
    resetModelDraft(adapter)
    setModelEditorOpen(true)
    setModelNotice('')
  }

  function chooseLlmInterface(selection: string) {
    if (editingDraft?.configurationId) return
    const [adapterId, selectedFormat] = selection.split(':')
    const adapter = modelAdapters.find((item) => item.id === adapterId && item.category === 'LLM')
    if (!adapter) return
    const current = editingDraft
    setModelDrafts((drafts) => ({
      ...drafts,
      [adapter.id]: {
        ...initialModelDraft(adapter),
        name: current?.name ?? '',
        baseUrl: current?.baseUrl || adapter.defaultBaseUrl,
        modelId: current?.modelId || '',
        apiKey: current?.apiKey || '',
        apiFormat: adapter.protocol === 'OPENAI'
          ? selectedFormat as OpenAiApiFormat || current?.apiFormat || 'CHAT_COMPLETIONS'
          : undefined,
        contextWindow: current?.contextWindow,
        compressionContextWindow: current?.compressionContextWindow,
        supportsImages: current?.supportsImages ?? false,
      },
    }))
    setEditingAdapterId(adapter.id)
  }

  async function toggleProvider(code: string, enabled: boolean) {
    try {
      const saved = await setSearchProviderEnabled(code, enabled)
      setProviders((current) => current.map((provider) => (
        provider.code === code ? { ...provider, enabled: saved.enabled, keys: saved.keys } : provider
      )))
      setSearchConfigNotice('')
    } catch {
      setSearchConfigNotice('搜索服务状态保存失败，请确认 Local 后端正在运行。')
    }
  }

  function openKeyEditor(providerCode: string) {
    setKeyLabel('')
    setKeyValue('')
    setEditingProvider(providerCode)
    setExpandedProviders((current) => ({ ...current, [providerCode]: true }))
  }

  function toggleProviderExpansion(providerCode: string) {
    setExpandedProviders((current) => ({
      ...current,
      [providerCode]: !current[providerCode],
    }))
  }

  async function saveModelConfig(adapter: ModelAdapterDefinition) {
    const draft = modelDrafts[adapter.id]
    if (!draft.baseUrl.trim() || !draft.modelId.trim()) return
    if (adapter.category === 'LLM' && (
      !draft.contextWindow
      || !draft.compressionContextWindow
      || draft.compressionContextWindow >= draft.contextWindow
    )) {
      setModelNotice('自动压缩阈值必须小于模型的上下文窗口。')
      return
    }
    if (adapter.category === 'EMBEDDING' && !draft.maxDimension) {
      setModelNotice('向量模型必须配置支持的最高维度。')
      return
    }
    if (!draft.configurationId && !draft.apiKey.trim()) {
      setModelNotice('新增模型必须填写该模型自己的 API Key。')
      return
    }
    try {
      const saved = await saveModelConfiguration({
        name: draft.name.trim() || draft.modelId.trim(),
        category: adapter.category,
        adapterId: adapter.id,
        protocol: adapter.protocol,
        apiFormat: adapter.protocol === 'OPENAI' ? draft.apiFormat : undefined,
        contextWindow: adapter.category === 'LLM' ? draft.contextWindow : undefined,
        compressionContextWindow: adapter.category === 'LLM' ? draft.compressionContextWindow : undefined,
        maxDimension: adapter.category === 'EMBEDDING' ? draft.maxDimension : undefined,
        supportsImages: adapter.category === 'LLM' ? draft.supportsImages : false,
        baseUrl: draft.baseUrl.trim(),
        modelId: draft.modelId.trim(),
        apiKey: draft.apiKey.trim() || undefined,
        enabled: draft.enabled,
      }, draft.configurationId)
      setModelConfigurations((current) => draft.configurationId
        ? current.map((model) => model.id === saved.id ? saved : model)
        : [saved, ...current])
      resetModelDraft(adapter)
      setModelEditorOpen(false)
      setModelNotice(`${saved.name} 已保存；该 API Key 只绑定当前模型。`)
    } catch {
      setModelNotice('模型保存失败，请检查必填项和 Local 后端连接。')
    }
  }

  async function toggleBaiduGroup(enabled: boolean) {
    try {
      await Promise.all([...baiduVariantCodes].map((code) => setSearchProviderEnabled(code, enabled)))
      setProviders((current) => current.map((provider) => (
        baiduVariantCodes.has(provider.code) ? { ...provider, enabled } : provider
      )))
      setSearchConfigNotice('')
    } catch {
      setSearchConfigNotice('百度搜索总开关保存失败，请确认 Local 后端正在运行。')
    }
  }

  function editModelConfig(model: ModelConfiguration) {
    const adapter = modelAdapters.find((item) => item.id === model.adapterId)
    if (!adapter) return
    setCategory(model.category)
    setEditingAdapterId(model.adapterId)
    setModelEditorOpen(true)
    setModelDrafts((current) => ({
      ...current,
      [model.adapterId]: {
        configurationId: model.id,
        name: model.name,
        baseUrl: model.baseUrl,
        modelId: model.modelId,
        apiFormat: model.protocol === 'OPENAI' ? model.apiFormat ?? 'CHAT_COMPLETIONS' : undefined,
        contextWindow: model.category === 'LLM' ? model.contextWindow ?? 128000 : undefined,
        compressionContextWindow: model.category === 'LLM' ? model.compressionContextWindow ?? 96000 : undefined,
        maxDimension: model.category === 'EMBEDDING' ? model.maxDimension ?? adapter.defaultMaxDimension : undefined,
        supportsImages: model.category === 'LLM' ? model.supportsImages : false,
        apiKey: '',
        keyConfigured: model.keyConfigured,
        enabled: model.enabled,
      },
    }))
  }

  async function removeModelConfig(configurationId: string) {
    try {
      await deleteModelConfiguration(configurationId)
      setModelConfigurations((current) => current.filter((model) => model.id !== configurationId))
      setModelTestFeedback((current) => {
        const next = { ...current }
        delete next[configurationId]
        return next
      })
      if (editingDraft?.configurationId === configurationId && editingAdapter) resetModelDraft(editingAdapter)
      setModelNotice('模型配置已删除。')
    } catch {
      setModelNotice('模型删除失败。')
    }
  }

  async function toggleModelConfig(model: ModelConfiguration, enabled: boolean) {
    try {
      const saved = await saveModelConfiguration({
        name: model.name,
        category: model.category,
        adapterId: model.adapterId,
        protocol: model.protocol ?? undefined,
        apiFormat: model.protocol === 'OPENAI' ? model.apiFormat ?? 'CHAT_COMPLETIONS' : undefined,
        contextWindow: model.category === 'LLM' ? model.contextWindow ?? 128000 : undefined,
        compressionContextWindow: model.category === 'LLM' ? model.compressionContextWindow ?? 96000 : undefined,
        maxDimension: model.category === 'EMBEDDING' ? model.maxDimension ?? 1024 : undefined,
        supportsImages: model.category === 'LLM' ? model.supportsImages : false,
        baseUrl: model.baseUrl,
        modelId: model.modelId,
        enabled,
      }, model.id)
      setModelConfigurations((current) => current.map((item) => item.id === saved.id ? saved : item))
    } catch {
      setModelNotice('模型启用状态更新失败。')
    }
  }

  async function testConfiguredModel(model: ModelConfiguration) {
    setTestingModelId(model.id)
    setModelTestFeedback((current) => ({
      ...current,
      [model.id]: { status: 'testing', message: '正在发送测试消息“hi”…' },
    }))
    try {
      const result = await testModelConfiguration(model.id)
      const statusText = result.status ? `HTTP ${result.status}` : '未返回状态码'
      setModelTestFeedback((current) => ({
        ...current,
        [model.id]: result.ok
          ? {
              status: 'success',
              message: `${statusText} · ${result.preview || result.message}`,
            }
          : {
              status: 'error',
              message: `${statusText} · ${result.message}${result.detail ? ` · ${result.detail}` : ''}`,
            },
      }))
    } catch {
      setModelTestFeedback((current) => ({
        ...current,
        [model.id]: {
          status: 'error',
          message: '请求测试接口失败，请确认 Local 后端正在运行。',
        },
      }))
    } finally {
      setTestingModelId(undefined)
    }
  }

  async function addKey(providerCode: string) {
    const apiKey = keyValue.trim()
    if (!apiKey) return
    try {
      const saved = await addSearchProviderKey(providerCode, keyLabel.trim() || 'API Key', apiKey)
      setProviders((current) => current.map((provider) => (
        provider.code === providerCode ? { ...provider, enabled: saved.enabled, keys: saved.keys } : provider
      )))
      setKeyLabel('')
      setKeyValue('')
      setEditingProvider(undefined)
      setSearchConfigNotice('')
    } catch {
      setSearchConfigNotice('搜索 API Key 保存失败，请确认 Local 后端正在运行。')
    }
  }

  async function removeKey(providerCode: string, keyId: string) {
    try {
      const saved = await removeSearchProviderKey(providerCode, keyId)
      setProviders((current) => current.map((provider) => (
        provider.code === providerCode ? { ...provider, enabled: saved.enabled, keys: saved.keys } : provider
      )))
      setSearchConfigNotice('')
    } catch {
      setSearchConfigNotice('搜索 API Key 删除失败，请确认 Local 后端正在运行。')
    }
  }

  async function toggleKey(providerCode: string, keyId: string, enabled: boolean) {
    try {
      const saved = await setSearchProviderKeyEnabled(providerCode, keyId, enabled)
      setProviders((current) => current.map((provider) => (
        provider.code === providerCode ? { ...provider, enabled: saved.enabled, keys: saved.keys } : provider
      )))
      setSearchConfigNotice('')
    } catch {
      setSearchConfigNotice('搜索 API Key 状态保存失败，请确认 Local 后端正在运行。')
    }
  }

  async function requestSearchTest() {
    const provider = providers.find((item) => item.code === searchTestProviderCode)
    const query = testKeyword.trim() || (provider?.serviceKind === 'image' ? '相似图片搜索' : '')
    if (!query || !searchTestProviderCode || searchTestLoading) return
    if (provider?.serviceKind === 'image' && !searchTestImageBase64) {
      setTestNoticeTone('error')
      setTestNotice('请先选择一张 JPG 或 PNG 图片。')
      return
    }
    setSearchTestLoading(true)
    setSearchProviderTests((current) => ({
      ...current,
      [searchTestProviderCode]: { status: 'testing', message: '测试中' },
    }))
    setTestNoticeTone('loading')
    setTestNotice('正在调用搜索服务…')
    setSearchTestResult(undefined)
    try {
      const result = await testSearchProvider(
        searchTestProviderCode,
        query,
        provider?.serviceType,
        searchTestImageBase64 || undefined,
      )
      setSearchTestResult(result)
      setTestNoticeTone(result.ok ? 'success' : 'error')
      setTestNotice(`${result.ok ? '测试成功' : '测试失败'} · HTTP ${result.status} · ${result.total} 条结果 · ${result.durationMs} ms`)
      setSearchProviderTests((current) => ({
        ...current,
        [searchTestProviderCode]: {
          status: result.ok ? 'success' : 'error',
          message: result.ok ? '可用' : '失败',
          httpStatus: result.status,
          total: result.total,
          durationMs: result.durationMs,
        },
      }))
    } catch (error) {
      const responseData = (error as { response?: { data?: { detail?: string; message?: string } } }).response?.data
      const message = responseData?.detail || responseData?.message || (error instanceof Error ? error.message : '搜索服务调用失败')
      setTestNoticeTone('error')
      setTestNotice(`测试失败 · ${message}`)
      const statusMatch = message.match(/HTTP\s+(\d{3})/i)
      setSearchProviderTests((current) => ({
        ...current,
        [searchTestProviderCode]: {
          status: 'error',
          message,
          httpStatus: statusMatch ? Number(statusMatch[1]) : undefined,
        },
      }))
    } finally {
      setSearchTestLoading(false)
    }
  }

  async function testConfiguredSearchProviders() {
    if (!batchTestProviders.length || batchSearchTesting) return
    setBatchSearchTesting(true)
    setSearchProviderTests((current) => Object.fromEntries([
      ...Object.entries(current),
      ...batchTestProviders.map((provider) => [provider.code, { status: 'testing', message: '测试中' } as SearchProviderTestState]),
    ]))
    const query = testKeyword.trim() || '2026人工智能趋势'
    await Promise.all(batchTestProviders.map(async (provider) => {
      try {
        const result = await testSearchProvider(provider.code, query, provider.serviceType)
        setSearchProviderTests((current) => ({
          ...current,
          [provider.code]: {
            status: result.ok && result.total > 0 ? 'success' : 'error',
            message: result.ok && result.total > 0 ? '可用' : '无结果',
            httpStatus: result.status,
            total: result.total,
            durationMs: result.durationMs,
          },
        }))
      } catch (error) {
        const responseData = (error as { response?: { data?: { detail?: string; message?: string } } }).response?.data
        const message = responseData?.detail || responseData?.message || (error instanceof Error ? error.message : '搜索服务调用失败')
        const statusMatch = message.match(/HTTP\s+(\d{3})/i)
        setSearchProviderTests((current) => ({
          ...current,
          [provider.code]: { status: 'error', message, httpStatus: statusMatch ? Number(statusMatch[1]) : undefined },
        }))
      }
    }))
    setBatchSearchTesting(false)
  }

  function openSearchTest(providerCode: string, providerName: string) {
    setSearchTestProviderCode(providerCode)
    setSearchTestProvider(providerName)
    setTestKeyword('')
    setSearchTestImageBase64('')
    setSearchTestImageName('')
    setTestNotice('')
    setTestNoticeTone('success')
    setSearchTestResult(undefined)
    setTestDialogOpen(true)
  }

  function providerLogoText(provider: SearchProviderState) {
    if (provider.code === 'SEARXNG') return 'SX'
    if (provider.code === 'DOUBAO') return '豆'
    if (provider.code.startsWith('BAIDU_')) return '百'
    return provider.name.slice(0, 1).toUpperCase()
  }

  function readSearchImage(file?: File) {
    if (!file) return
    if (!['image/jpeg', 'image/png'].includes(file.type)) {
      setTestNoticeTone('error')
      setTestNotice('相似图搜索仅支持 JPG 或 PNG 图片。')
      return
    }
    if (file.size > 4 * 1024 * 1024) {
      setTestNoticeTone('error')
      setTestNotice('相似图搜索图片不能超过 4 MB。')
      return
    }
    const reader = new FileReader()
    reader.onload = () => {
      setSearchTestImageBase64(String(reader.result ?? ''))
      setSearchTestImageName(file.name)
      setTestNotice('图片已准备，可以开始测试。')
      setTestNoticeTone('success')
    }
    reader.readAsDataURL(file)
  }

  return (
    <section className="service-config-view">
      <div className="page-intro compact-intro config-page-intro">
        <div>
          <span className="eyebrow">SERVICE CONFIGURATION</span>
          <h1>模型与搜索配置</h1>
          <p>在同一工作区管理模型能力、OCR 工具与联网搜索，配置按服务职责自然分区。</p>
        </div>
        <Tag theme="success" variant="light" icon={<CheckCircleIcon />}>本地密钥不写入浏览器存储</Tag>
      </div>

      <div className="service-config-summary" aria-label="服务配置概览">
        <div><strong>{modelConfigurations.filter((model) => model.enabled).length}</strong><span>可用模型</span></div>
        <div><strong>{providers.filter((provider) => provider.enabled).length}</strong><span>已启用搜索</span></div>
        <div><strong>{providers.reduce((total, provider) => total + provider.keys.filter((key) => key.enabled).length, 0)}</strong><span>搜索 Key</span></div>
        <p>从左侧选择模型能力或网络搜索，右侧只展示当前服务的配置与测试。</p>
      </div>

      <div className="service-config-unified">
        <div className="model-config-layout">
          <aside className="model-category-list" aria-label="模型分类">
            {modelCategories.map((item) => (
              <button className={category === item.id ? 'is-active' : ''} key={item.id} type="button" onClick={() => selectCategory(item.id)}>
                <span className="category-icon">{categoryIcons[item.id] ?? <SettingIcon />}</span>
                <span><strong>{item.label}</strong><small>{item.description}</small></span>
              </button>
            ))}
            <div className="category-divider" />
            <button className={`category-search-entry ${category === 'OTHER' ? 'is-active' : ''}`} type="button" onClick={() => selectCategory('OTHER')}>
              <span className="category-icon"><SettingIcon /></span>
              <span><strong>其它配置</strong><small>系统级服务密钥</small></span>
            </button>
            <button className={`category-search-entry ${category === 'SEARCH' ? 'is-active' : ''}`} type="button" onClick={() => selectCategory('SEARCH')}>
              <span className="category-icon"><SearchIcon /></span>
              <span><strong>网络搜索</strong><small>供应商与 API Key</small></span>
            </button>
          </aside>

          {category === 'SEARCH' ? (
            <div className="model-config-main">
              <div className="search-config-section">
                <Card className="panel-card search-toolbar-card" bordered={false}>
                  <div className="search-toolbar-copy">
                    <span className="eyebrow">REAL SEARCH TEST</span>
                    <h2>网络搜索配置</h2>
                  </div>
                  <div className="search-test-launcher">
                    <Input
                      className="batch-test-keyword"
                      value={testKeyword}
                      clearable
                      placeholder="测试关键词（默认：2026 人工智能趋势）"
                      prefixIcon={<SearchIcon />}
                      onChange={setTestKeyword}
                    />
                    <span>
                      可测试 {batchTestProviders.length} 个已配置服务
                      <small>排除豆包搜索与本地 SearXNG</small>
                    </span>
                    <Button theme="primary" loading={batchSearchTesting} disabled={batchSearchTesting || !batchTestProviders.length} icon={<SearchIcon />} onClick={() => void testConfiguredSearchProviders()}>批量测试</Button>
                  </div>
                </Card>
                {searchConfigNotice && <div className="config-notice"><CheckCircleIcon />{searchConfigNotice}</div>}

                <div className="search-provider-list">
                  <div className="search-directory-bar">
                    <div className="search-directory-title">
                      <strong>服务目录</strong>
                      <span>{visibleProviders.length} / {providers.length} 个服务商</span>
                    </div>
                    <div className="provider-filter-segment" role="group" aria-label="搜索服务筛选">
                      <button className={providerFilter === 'ALL' ? 'is-active' : ''} type="button" onClick={() => setProviderFilter('ALL')}>全部</button>
                      <button className={providerFilter === 'ENABLED' ? 'is-active' : ''} type="button" onClick={() => setProviderFilter('ENABLED')}>已启用</button>
                      <button className={providerFilter === 'KEYLESS' ? 'is-active' : ''} type="button" onClick={() => setProviderFilter('KEYLESS')}>本地</button>
                    </div>
                    <Input className="provider-search-input" value={providerQuery} clearable placeholder="筛选服务商" prefixIcon={<SearchIcon />} onChange={setProviderQuery} />
                  </div>
                  <div className="search-provider-list-header" aria-hidden="true">
                    <span>搜索服务商</span><span>连接状态与密钥</span><span>操作</span>
                  </div>
                  {visibleProviders.map((provider) => provider.isGroup ? (
                    <div className={`search-provider-row search-provider-group-row ${provider.enabled ? 'is-enabled' : ''}`} key={provider.code}>
                      <div className="provider-main">
                        <span className="provider-logo provider-logo-baidu" aria-label="百度搜索 Logo">百</span>
                        <div className="provider-name-copy">
                          <div className="provider-name-line">
                            <h3>{provider.name}</h3>
                            <span className="provider-endpoint"><LinkIcon /><span>{provider.endpoint}</span></span>
                          </div>
                          <small className="provider-hierarchy-note">4 种搜索服务 · 各自维护多个 API Key</small>
                        </div>
                      </div>
                      <div className="provider-meta-row">
                        <span className={`provider-status ${provider.enabled ? 'is-online' : ''}`}>
                          <i aria-hidden="true" />
                          {provider.enabled ? '已启用' : '已停用'}
                        </span>
                        <Tag size="small" variant="light">优先级 P1</Tag>
                        <span>{provider.keys.filter((key) => key.enabled).length} / {provider.keys.length} 条 Key</span>
                      </div>
                      <div className="provider-actions">
                        <Button
                          className="provider-expand-button"
                          shape="square"
                          size="small"
                          variant="text"
                          aria-label={expandedProviders.BAIDU_GROUP ? '收起百度搜索服务' : '展开百度搜索服务'}
                          icon={expandedProviders.BAIDU_GROUP ? <ChevronUpIcon /> : <ChevronDownIcon />}
                          onClick={() => toggleProviderExpansion('BAIDU_GROUP')}
                        />
                        <Switch disabled={searchConfigLoading} value={provider.enabled} onChange={(value) => void toggleBaiduGroup(Boolean(value))} />
                      </div>
                    </div>
                  ) : (
                    <div className={`search-provider-row ${provider.isGroupChild ? 'search-provider-child-row' : ''} ${provider.enabled ? 'is-enabled' : ''}`} key={provider.code}>
                      <div className="provider-main">
                        <span className={`provider-logo provider-logo-${provider.code.toLowerCase()}`} aria-label={`${provider.name} Logo`}>
                          {providerLogoText(provider)}
                        </span>
                        <div className="provider-name-copy">
                          <div className="provider-name-line">
                            <h3>{provider.name}</h3>
                            <span className="provider-endpoint"><LinkIcon /><span>{provider.endpoint}</span></span>
                          </div>
                        </div>
                      </div>
                      <div className="provider-meta-row">
                        <span className={`provider-status ${provider.enabled ? 'is-online' : ''}`}>
                          <i aria-hidden="true" />
                          {provider.enabled ? '已启用' : '已停用'}
                        </span>
                        <Tag size="small" variant="light">优先级 {provider.priority}</Tag>
                        <span>{provider.keyless ? '无需 API Key' : `${provider.keys.filter((key) => key.enabled).length} / ${provider.keys.length} 条 Key`}</span>
                        {searchProviderTests[provider.code] && (
                          <span className={`provider-test-state is-${searchProviderTests[provider.code].status}`} title={searchProviderTests[provider.code].message}>
                            <i aria-hidden="true" />
                            {searchProviderTests[provider.code].status === 'testing'
                              ? '测试中…'
                              : searchProviderTests[provider.code].status === 'success'
                                ? `可用 · HTTP ${searchProviderTests[provider.code].httpStatus ?? '-'} · ${searchProviderTests[provider.code].total ?? 0} 条 · ${searchProviderTests[provider.code].durationMs ?? 0} ms`
                                : `失败${searchProviderTests[provider.code].httpStatus ? ` · HTTP ${searchProviderTests[provider.code].httpStatus}` : ''}`}
                          </span>
                        )}
                      </div>
                      <div className="provider-actions">
                        {!provider.keyless ? (
                          <Button
                            className="provider-expand-button"
                            shape="square"
                            size="small"
                            variant="text"
                            disabled={!provider.keys.length}
                            aria-label={expandedProviders[provider.code] ? `收起 ${provider.name} 的 API Key` : `展开 ${provider.name} 的 API Key`}
                            icon={expandedProviders[provider.code] ? <ChevronUpIcon /> : <ChevronDownIcon />}
                            onClick={() => toggleProviderExpansion(provider.code)}
                          />
                        ) : <span className="provider-expand-slot" aria-hidden="true" />}
                        {!provider.keyless && <Button size="small" variant="text" disabled={searchConfigLoading} icon={<AddIcon />} onClick={() => openKeyEditor(provider.code)}>添加 Key</Button>}
                        <Switch disabled={searchConfigLoading} value={provider.enabled} onChange={(value) => void toggleProvider(provider.code, Boolean(value))} />
                      </div>

                      {!provider.keyless && (editingProvider === provider.code || expandedProviders[provider.code]) && (
                        <div className="provider-key-section">
                          {editingProvider === provider.code && (
                            <div className="key-editor">
                              <Input value={keyLabel} placeholder="Key 名称" onChange={setKeyLabel} />
                              <Input type="password" value={keyValue} placeholder="粘贴 API Key" onChange={setKeyValue} />
                              <Button theme="primary" size="small" loading={searchConfigLoading} disabled={!keyValue.trim()} onClick={() => void addKey(provider.code)}>加入配置</Button>
                            </div>
                          )}
                          {provider.keys.length ? (
                            <div className="configured-key-list">
                              {provider.keys.map((key) => (
                                <div className="configured-key-row" key={key.id}>
                                  <span><strong>{key.label}</strong><code>{key.masked}</code></span>
                                  <span>
                                    <Button size="small" variant="outline" icon={<SearchIcon />} onClick={() => openSearchTest(provider.code, provider.name)}>测试</Button>
                                    <Switch size="small" disabled={searchConfigLoading} value={key.enabled} onChange={(value) => void toggleKey(provider.code, key.id, Boolean(value))} />
                                    <Button shape="square" size="small" variant="text" theme="danger" disabled={searchConfigLoading} aria-label={`删除 ${key.label}`} icon={<DeleteIcon />} onClick={() => void removeKey(provider.code, key.id)} />
                                  </span>
                                </div>
                              ))}
                            </div>
                          ) : editingProvider === provider.code ? (
                            <div className="empty-key-state">尚未配置 API Key</div>
                          ) : null}
                        </div>
                      )}
                    </div>
                  ))}
                  {!visibleProviders.length && <div className="provider-empty-state">没有匹配的搜索服务商，请调整筛选条件。</div>}
                </div>
                {testDialogOpen && (
                  <div className="search-test-dialog-backdrop" role="presentation" onMouseDown={(event) => {
                    if (event.target === event.currentTarget) setTestDialogOpen(false)
                  }}>
                    <section className="search-test-dialog" role="dialog" aria-modal="true" aria-labelledby="search-test-dialog-title">
                      <div className="search-test-dialog-header">
                        <div>
                          <span className="eyebrow">PROVIDER AVAILABILITY</span>
                          <h3 id="search-test-dialog-title">{searchTestProvider || '搜索服务'}可用性测试</h3>
                        </div>
                        <Button shape="square" variant="text" aria-label="关闭测试窗口" icon={<CloseIcon />} onClick={() => setTestDialogOpen(false)} />
                      </div>
                      <p>输入关键词测试当前服务商的搜索能力，结果会显示在此窗口。</p>
                      {providers.find((provider) => provider.code === searchTestProviderCode)?.serviceKind === 'image' ? (
                        <label className="search-test-image-picker">
                          <span>相似图搜索图片</span>
                          <input type="file" accept="image/jpeg,image/png" onChange={(event) => readSearchImage(event.target.files?.[0])} />
                          {searchTestImageName && <small>{searchTestImageName}</small>}
                        </label>
                      ) : (
                        <Input value={testKeyword} clearable placeholder="例如：2026 年人工智能趋势" prefixIcon={<SearchIcon />} onChange={setTestKeyword} onEnter={requestSearchTest} />
                      )}
                      <div className="search-test-scope">
                        <span>测试范围</span>
                        <strong>{searchTestProvider || '当前服务商'}</strong>
                      </div>
                      {testNotice && (
                        <div className={`config-notice ${testNoticeTone === 'error' ? 'is-error' : testNoticeTone === 'loading' ? 'is-loading' : ''}`}>
                          {testNoticeTone === 'error' ? <CloseIcon /> : <CheckCircleIcon />}
                          {testNotice}
                        </div>
                      )}
                      {searchTestResult && (
                        <div className="search-test-results" aria-label="结构化搜索结果">
                          <div className="search-test-results-heading">
                            <strong>搜索结果</strong>
                            <span>{searchTestResult.total} 条</span>
                          </div>
                          {searchTestResult.results.length ? searchTestResult.results.map((result, index) => (
                            <article className={`search-test-result is-${result.resultKind}${result.resultKind !== 'article' && result.thumbnailUrl ? ' has-thumb' : ''}`} key={`${result.url ?? result.title}-${index}`}>
                              {result.resultKind !== 'article' && result.thumbnailUrl && (
                                <a className="search-test-result-thumb" href={result.sourceUrl || result.url || undefined} target="_blank" rel="noreferrer">
                                  <img src={result.thumbnailUrl} alt={result.title} loading="lazy" />
                                </a>
                              )}
                              <div className="search-test-result-copy">
                                <div className="search-test-result-kind">
                                  {result.resultKind === 'image' ? <ImageIcon /> : result.resultKind === 'video' ? <VideoIcon /> : <TextIcon />}
                                  <span>{result.resultKind === 'image' ? '图片' : result.resultKind === 'video' ? '视频' : '文章'}</span>
                                </div>
                                <a className="search-test-result-title" href={result.sourceUrl || result.url || undefined} target="_blank" rel="noreferrer">{result.title}</a>
                                {result.snippet && <p>{result.snippet}</p>}
                                <div className="search-test-result-meta">
                                  <span>{result.sourceName || '网络来源'}</span>
                                  {result.publishedAt && <span>{result.publishedAt}</span>}
                                  {(result.sourceUrl || result.url) && <a href={result.sourceUrl || result.url || undefined} target="_blank" rel="noreferrer"><LinkIcon />打开来源</a>}
                                </div>
                              </div>
                            </article>
                          )) : <div className="search-test-empty">服务响应成功，但没有返回可展示结果。</div>}
                        </div>
                      )}
                      <div className="search-test-dialog-actions">
                        <Button variant="text" onClick={() => setTestDialogOpen(false)}>取消</Button>
                        <Button theme="primary" loading={searchTestLoading} disabled={!testKeyword.trim() || searchTestLoading} onClick={() => void requestSearchTest()}>开始测试</Button>
                      </div>
                    </section>
                  </div>
                )}
              </div>
            </div>
          ) : category === 'OTHER' ? (
            <div className="model-config-main">
              <Card className="panel-card adapter-summary" bordered={false}>
                <div>
                  <span className="eyebrow">OTHER CONFIGURATION</span>
                  <h2>其它配置</h2>
                  <p className="model-category-description">系统级服务密钥由后端加密保存，固定模型不在此处单独配置。</p>
                </div>
              </Card>
              <Card className="panel-card other-config-card" bordered={false}>
                <div className="other-config-heading">
                  <div>
                    <span className="eyebrow">SILICONFLOW</span>
                    <h3>硅基流动 API 密钥</h3>
                  </div>
                  <Tag theme={siliconFlowKeyConfigured ? 'success' : 'default'} variant="light">
                    {siliconFlowKeyConfigured ? `已配置 ${siliconFlowKeyMasked ?? ''}` : '未配置'}
                  </Tag>
                </div>
                <div className="other-config-form">
                  <Input
                    type="password"
                    value={siliconFlowApiKey}
                    placeholder={siliconFlowKeyConfigured ? '已配置密钥，输入新值可替换' : '请输入硅基流动 API Key'}
                    prefixIcon={<KeyIcon />}
                    onChange={setSiliconFlowApiKey}
                  />
                  <Button theme="primary" loading={savingOtherConfig} onClick={() => void saveOtherConfig()}>保存密钥</Button>
                </div>
                {otherConfigNotice && <div className="config-notice"><CheckCircleIcon />{otherConfigNotice}</div>}
              </Card>
            </div>
          ) : (
          <div className="model-config-main">
            <Card className="panel-card adapter-summary" bordered={false}>
              <div className="adapter-summary-copy">
                <span className="eyebrow">MODEL SERVICES</span>
                <div className="adapter-summary-title-row">
                  <h2>模型服务</h2>
                  <Button theme="primary" disabled={!visibleAdapters.length} icon={<AddIcon />} onClick={() => visibleAdapters[0] && openModelEditor(visibleAdapters[0].id)}>
                    新增模型
                  </Button>
                </div>
              </div>
            </Card>

            {category !== 'LLM' && (
              <>
                <div className="adapter-card-grid model-service-list">
                  {visibleAdapters.map((adapter) => {
                    const configuredCount = modelConfigurations.filter((model) => model.adapterId === adapter.id).length
                    return (
                      <button className={`adapter-card model-service-row ${editingAdapterId === adapter.id ? 'is-selected' : ''}`} key={adapter.id} type="button" onClick={() => openModelEditor(adapter.id)}>
                        <span className="adapter-code">{adapter.shortCode}</span>
                        <span className="adapter-card-copy">
                          <span className="adapter-title-row">
                            <strong>{adapter.name}</strong>
                            <Tag size="small" theme={configuredCount > 0 ? 'success' : 'default'} variant="light">{configuredCount > 0 ? `${configuredCount} 个模型` : '未配置'}</Tag>
                          </span>
                        </span>
                        <AddIcon />
                      </button>
                    )
                  })}
                </div>
                {!visibleAdapters.length && (
                  <div className="adapter-empty-state">
                    当前分类还没有已实现并注册的模型，完成具体 Adapter 后会自动出现在这里。
                  </div>
                )}
              </>
            )}

            {visibleAdapters.map((adapter) => {
              const configuredModels = category === 'LLM'
                ? modelConfigurations.filter((model) => model.category === 'LLM')
                : modelConfigurations.filter((model) => model.adapterId === adapter.id)
              return (
                <section className="configured-models-panel" key={`${adapter.id}-configured`} aria-labelledby={`${adapter.id}-configured-title`}>
                  <div className="configured-models-heading">
                    <div>
                      <span className="eyebrow">CONFIGURED MODELS</span>
                      <h3 id={`${adapter.id}-configured-title`}>已配置模型列表</h3>
                    </div>
                    <span className="configured-models-count">{configuredModels.length} 个模型</span>
                  </div>
                  {configuredModels.length > 0 ? (
                    <div className="configured-model-list">
                      {configuredModels.map((model) => {
                        const feedback = modelTestFeedback[model.id]
                        return (
                        <div className="configured-model-row" key={model.id}>
                          <span className="model-instance-code">{adapter.shortCode}</span>
                          <span className="configured-model-copy">
                            <strong>{model.name}</strong>
                            <small>
                              {model.modelId}
                              {model.protocol === 'OPENAI' ? ` · ${model.apiFormat === 'RESPONSES' ? 'Responses API' : 'Chat Completions API'}` : ''}
                              {model.category === 'LLM' ? ` · ${model.contextWindow?.toLocaleString() ?? '-'} Token` : ''}
                              {model.category === 'EMBEDDING' ? ` · 最高 ${model.maxDimension?.toLocaleString() ?? '-'} 维` : ''}
                              {model.category === 'LLM' ? ` · ${model.supportsImages ? '支持图片' : '仅文本'}` : ''}
                            </small>
                            <code>{model.baseUrl}</code>
                          </span>
                          <Switch size="small" value={model.enabled} onChange={(value) => void toggleModelConfig(model, Boolean(value))} />
                          <Button size="small" variant="outline" loading={testingModelId === model.id} disabled={Boolean(testingModelId && testingModelId !== model.id)} onClick={() => void testConfiguredModel(model)}>
                            {testingModelId === model.id ? '测试中' : '测试'}
                          </Button>
                          <Button shape="square" size="small" variant="text" aria-label={`编辑 ${model.name}`} icon={<EditIcon />} onClick={() => editModelConfig(model)} />
                          <Button shape="square" size="small" variant="text" theme="danger" aria-label={`删除 ${model.name}`} icon={<DeleteIcon />} onClick={() => void removeModelConfig(model.id)} />
                          {feedback && (
                            <div className={`model-test-feedback is-${feedback.status}`} role="status" aria-live="polite">
                              <span className="model-test-feedback-icon">
                                {feedback.status === 'success' ? <CheckCircleIcon /> : feedback.status === 'error' ? <CloseIcon /> : <i />}
                              </span>
                              <span className="model-test-feedback-copy">
                                <strong>{feedback.status === 'success' ? '测试成功' : feedback.status === 'error' ? '测试失败' : '正在测试'}</strong>
                                <small>{feedback.message}</small>
                              </span>
                              {feedback.status !== 'testing' && (
                                <Button
                                  shape="square"
                                  size="small"
                                  variant="text"
                                  aria-label="关闭测试结果"
                                  icon={<CloseIcon />}
                                  onClick={() => setModelTestFeedback((current) => {
                                    const next = { ...current }
                                    delete next[model.id]
                                    return next
                                  })}
                                />
                              )}
                            </div>
                          )}
                        </div>
                        )
                      })}
                    </div>
                  ) : (
                    <div className="configured-model-empty">当前服务尚未配置模型，点击右上角“新增模型”开始配置。</div>
                  )}
                </section>
              )
            })}

            {modelEditorOpen && editingAdapter && editingDraft && (
              <div className="model-editor-backdrop" role="presentation" onMouseDown={(event) => {
                if (event.target === event.currentTarget) setModelEditorOpen(false)
              }}>
              <div className="model-editor-dialog" role="dialog" aria-modal="true" aria-labelledby="model-editor-title">
              <Card className="panel-card model-editor" bordered={false}>
                <div className="panel-heading compact">
                  <div>
                    <span className="eyebrow">{editingCustomizable ? 'CUSTOM MODEL' : 'FIXED MODEL'}</span>
                    <h2 id="model-editor-title">{editingCustomizable ? editingAdapter.name : `${editingAdapter.name} API Key`}</h2>
                  </div>
                  <span className="model-editor-header-actions">
                    <Switch value={editingDraft.enabled} onChange={(value) => updateModelDraft(editingAdapter.id, { enabled: Boolean(value) })} />
                    <Button shape="square" variant="text" aria-label="关闭模型配置" icon={<CloseIcon />} onClick={() => setModelEditorOpen(false)} />
                  </span>
                </div>
                <div className="config-form-grid">
                  {editingCustomizable ? (
                    <>
                      {editingAdapter.category === 'LLM' && !editingDraft.configurationId && (
                        <div className="llm-protocol-picker full-span">
                          <div className="model-form-section-label">
                            <strong>接口类型</strong>
                          </div>
                          <Select
                            value={editingLlmInterface}
                            options={[
                              { label: 'Anthropic · Messages API', value: 'anthropic-messages' },
                              { label: 'OpenAI · Responses API', value: 'openai-compatible:RESPONSES' },
                              { label: 'OpenAI · Chat Completions API', value: 'openai-compatible:CHAT_COMPLETIONS' },
                              { label: 'Gemini · generateContent', value: 'gemini-generate-content' },
                            ]}
                            onChange={(value) => chooseLlmInterface(String(value))}
                          />
                        </div>
                      )}
                      <div className="model-form-section-label full-span">
                        <strong>基础连接</strong>
                      </div>
                      <label>
                        <span>配置名称</span>
                        <Input value={editingDraft.name} placeholder="例如：日常对话模型" onChange={(value) => updateModelDraft(editingAdapter.id, { name: value })} />
                      </label>
                      <label>
                        <span>接口地址</span>
                        <Input value={editingDraft.baseUrl} placeholder="例如：https://api.example.com/v1" prefixIcon={<LinkIcon />} onChange={(value) => updateModelDraft(editingAdapter.id, { baseUrl: value })} />
                      </label>
                      <label>
                        <span>模型 ID</span>
                        <Input value={editingDraft.modelId} placeholder="例如模型名称或部署 ID" onChange={(value) => updateModelDraft(editingAdapter.id, { modelId: value })} />
                      </label>
                    </>
                  ) : (
                    <div className="fixed-model-summary full-span">
                      <div><span>已注册模型</span><strong>{editingAdapter.name}</strong></div>
                      <div><span>模型 ID</span><code>{editingDraft.modelId}</code></div>
                      <div><span>接口地址</span><code>{editingDraft.baseUrl}</code></div>
                      <small>该模型由系统适配和维护，用户只需填写对应 API Key。</small>
                    </div>
                  )}
                  <label className="full-span">
                    <span>API Key</span>
                    <Input type="password" value={editingDraft.apiKey} placeholder={editingDraft.keyConfigured ? '已配置密钥，输入新值可替换' : '仅在提交时发送到后端'} prefixIcon={<KeyIcon />} onChange={(value) => updateModelDraft(editingAdapter.id, { apiKey: value })} />
                  </label>
                  {editingCustomizable && <div className="model-form-section-label full-span model-form-section-label-advanced">
                    <strong>能力参数</strong>
                  </div>}
                  {editingCustomizable && (
                    <>
                      <label>
                        <span>上下文窗口（Token）</span>
                        <InputNumber
                          value={editingDraft.contextWindow}
                          min={1024}
                          max={10000000}
                          step={1024}
                          onChange={(value) => updateModelDraft(editingAdapter.id, { contextWindow: typeof value === 'number' ? value : undefined })}
                        />
                      </label>
                      <label>
                        <span>自动压缩阈值（Token）</span>
                        <InputNumber
                          value={editingDraft.compressionContextWindow}
                          min={1024}
                          max={Math.max(1024, (editingDraft.contextWindow ?? 128000) - 1)}
                          step={1024}
                          onChange={(value) => updateModelDraft(editingAdapter.id, { compressionContextWindow: typeof value === 'number' ? value : undefined })}
                        />
                      </label>
                    </>
                  )}
                  {editingCustomizable && (
                    <div className="image-capability-field">
                      <span className="image-capability-label">输入能力</span>
                      <div className="image-capability-options" role="group" aria-label="输入能力">
                        <button
                          className={`image-capability-option ${!editingDraft.supportsImages ? 'is-selected' : ''}`}
                          type="button"
                          aria-pressed={!editingDraft.supportsImages}
                          onClick={() => updateModelDraft(editingAdapter.id, { supportsImages: false })}
                        >
                          <TextIcon />
                          <span>
                            <strong>仅文本</strong>
                            <small>适合纯文字对话与工具调用</small>
                          </span>
                        </button>
                        <button
                          className={`image-capability-option ${editingDraft.supportsImages ? 'is-selected' : ''}`}
                          type="button"
                          aria-pressed={editingDraft.supportsImages}
                          onClick={() => updateModelDraft(editingAdapter.id, { supportsImages: true })}
                        >
                          <ImageIcon />
                          <span>
                            <strong>图片输入</strong>
                            <small>允许在消息中附加图片内容</small>
                          </span>
                        </button>
                      </div>
                    </div>
                  )}
                </div>
                <div className="editor-footer">
                  <span className="model-editor-actions">
                    {editingDraft.configurationId && <Button variant="text" onClick={() => resetModelDraft(editingAdapter)}>取消编辑</Button>}
                    <Button
                      theme="primary"
                      disabled={
                        !editingDraft.modelId.trim()
                        || !editingDraft.baseUrl.trim()
                        || (editingAdapter.category === 'LLM' && (
                          !editingDraft.contextWindow
                          || !editingDraft.compressionContextWindow
                          || editingDraft.compressionContextWindow >= editingDraft.contextWindow
                        ))
                        || (editingAdapter.category === 'EMBEDDING' && !editingDraft.maxDimension)
                      }
                      onClick={() => void saveModelConfig(editingAdapter)}
                    >{editingCustomizable ? (editingDraft.configurationId ? '更新模型' : '添加模型') : '保存 API Key'}</Button>
                  </span>
                </div>
              </Card>
              </div>
              </div>
            )}
          </div>
          )}
        </div>
      </div>
    </section>
  )
}
