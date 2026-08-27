import { lazy, Suspense, useEffect, useMemo, useRef, useState, type KeyboardEvent } from 'react'
import { Button, Input, MessagePlugin, Textarea } from 'tdesign-react'
import {
  AddIcon,
  AttachIcon,
  ChatBubbleIcon,
  CheckCircleIcon,
  ChevronDownIcon,
  CodeIcon,
  CopyIcon,
  DeleteIcon,
  DownloadIcon,
  FileIcon,
  ImageIcon,
  InternetIcon,
  LinkIcon,
  SearchIcon,
  SaveIcon,
  SendIcon,
  StopCircleIcon,
  VideoIcon,
  ToolsIcon,
} from 'tdesign-icons-react'
import {
  cancelChatRun,
  confirmChatRun,
  createChatConversation,
  deleteChatConversation,
  getApiErrorMessage,
  listChatConversations,
  listChatMessages,
  startChatRun,
  subscribeChatRun,
  updateChatConversation,
  type ChatContentPart,
  type ChatConversation,
  type ChatMessage,
} from '../../api/chatApi'
import { listModelConfigurations, type ModelConfiguration } from '../../api/modelConfigurationApi'
import { createRemoteResource, saveRemoteResourceLocally, type ResourceType } from '../../api/resourceApi'
import { listPlugins, type LocalPlugin } from '../../api/pluginApi'
import './chat.css'

const ChatMarkdown = lazy(() => import('@tdesign-react/chat').then((module) => ({ default: module.ChatMarkdown })))

const starterPrompts = [
  '总结一份本地文档',
  '帮我拆解一个开发任务',
  '比较几种技术方案',
]

function estimateTokens(text: string) {
  const cjkCount = (text.match(/[\u3400-\u9fff]/g) ?? []).length
  return cjkCount + Math.ceil((text.length - cjkCount) / 4)
}

function formatTokens(value: number) {
  if (value >= 1000000) return `${(value / 1000000).toFixed(value >= 10000000 ? 0 : 1)}M`
  if (value >= 1000) return `${(value / 1000).toFixed(value >= 100000 ? 0 : 1)}K`
  return String(value)
}

function protocolLabel(model: ModelConfiguration) {
  if (model.protocol === 'ANTHROPIC') return 'Anthropic'
  if (model.protocol === 'GEMINI') return 'Gemini'
  if (model.apiFormat === 'RESPONSES') return 'OpenAI Responses'
  return 'OpenAI Chat'
}

function protocolCode(model?: ModelConfiguration) {
  if (model?.protocol === 'ANTHROPIC') return 'A'
  if (model?.protocol === 'GEMINI') return 'G'
  return 'O'
}

function formatMessageTime(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

function formatConversationTime(value?: string | null) {
  if (!value) return ''
  const date = new Date(value)
  const now = new Date()
  if (date.toDateString() === now.toDateString()) {
    return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
  }
  return date.toLocaleDateString('zh-CN', { month: 'numeric', day: 'numeric' })
}

function prepareAssistantMarkdown(content: string) {
  return content
    .replace(/```(?:markdown|md)\s*\r?\n([\s\S]*?)\r?\n```/gi, (_, documentContent: string) => `\n\n${documentContent.trim()}\n\n`)
    .replace(/```(?:markdown|md)\s*\r?\n([\s\S]*)$/i, (_, documentContent: string) => `\n\n${documentContent.trimStart()}`)
}

function formatFileSize(size?: number | null) {
  if (!size) return ''
  if (size >= 1024 ** 3) return `${(size / 1024 ** 3).toFixed(1)} GB`
  if (size >= 1024 ** 2) return `${(size / 1024 ** 2).toFixed(1)} MB`
  if (size >= 1024) return `${(size / 1024).toFixed(1)} KB`
  return `${size} B`
}

function contentPartUrl(part: ChatContentPart, thumbnail = false) {
  const candidate = thumbnail ? part.thumbnailUrl : part.url
  if (candidate?.startsWith('/') || candidate?.startsWith('https://') || candidate?.startsWith('http://') || candidate?.startsWith('blob:')) {
    return candidate
  }
  if (part.type === 'image' && candidate?.startsWith('data:image/')) return candidate
  if (!thumbnail && part.attachmentId) {
    const baseUrl = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '')
    return `${baseUrl}/chat/attachments/${encodeURIComponent(part.attachmentId)}/content`
  }
  return ''
}

function fallbackMessageParts(message: ChatMessage): ChatContentPart[] {
  if (message.parts?.length) return message.parts
  return [{ type: 'text', content: message.content }]
}

function copyCode(content: string) {
  void navigator.clipboard.writeText(content)
    .then(() => MessagePlugin.success('代码已复制'))
    .catch(() => MessagePlugin.error('复制失败'))
}

function searchResultResourceType(kind: string): ResourceType {
  if (kind === 'image') return 'IMAGE'
  if (kind === 'video') return 'VIDEO'
  return 'ARTICLE'
}

type ToolStatus = {
  phase: 'running' | 'success' | 'error'
  title: string
  detail?: string
}

function StructuredMessageContent({ message }: { message: ChatMessage }) {
  const [resourceActions, setResourceActions] = useState<Record<string, 'saving' | 'downloading' | 'saved' | 'local'>>({})

  async function saveSearchResult(part: ChatContentPart, actionKey: string, download: boolean) {
    const kind = part.resultKind || 'article'
    const sourceUrl = part.sourceUrl || part.url || ''
    const mediaUrl = contentPartUrl(part)
    const resourceUrl = kind === 'image' || kind === 'video' ? mediaUrl || sourceUrl : sourceUrl || mediaUrl
    if (!sourceUrl && !mediaUrl) return
    setResourceActions((current) => ({ ...current, [actionKey]: download ? 'downloading' : 'saving' }))
    try {
      const resource = await createRemoteResource({
        title: part.title || part.content || '未命名网络资源',
        resourceType: searchResultResourceType(kind),
        sourceUrl: resourceUrl,
        summary: part.snippet || undefined,
        sourceSite: part.sourceName || undefined,
        publishedAt: part.publishedAt || undefined,
        previewUrl: contentPartUrl(part, true) || (kind === 'image' ? mediaUrl : undefined),
        tags: ['网络搜索'],
        metadata: mediaUrl && mediaUrl !== sourceUrl ? { downloadUrl: mediaUrl, originPageUrl: sourceUrl } : undefined,
      })
      if (download && resource.storageMode === 'REMOTE_REFERENCE') {
        await saveRemoteResourceLocally(resource.id)
      }
      const state = download || resource.storageMode === 'LOCAL_FILE' ? 'local' : 'saved'
      setResourceActions((current) => ({ ...current, [actionKey]: state }))
      MessagePlugin.success(state === 'local' ? '资源已下载到本地' : '资源引用已保存')
    } catch {
      setResourceActions((current) => {
        const next = { ...current }
        delete next[actionKey]
        return next
      })
      MessagePlugin.error(download ? '本地保存失败，来源可能不允许直接下载' : '保存资源引用失败')
    }
  }

  return (
    <div className="message-parts">
      {fallbackMessageParts(message).map((part, index) => {
        const key = `${part.type}-${part.attachmentId ?? index}`
        if (part.type === 'text') {
          if (message.role === 'ASSISTANT') {
            const markdown = prepareAssistantMarkdown(part.content)
            return (
              <div className="assistant-markdown" key={key}>
                <Suspense fallback={<p>{markdown}</p>}>
                  <ChatMarkdown content={markdown} />
                </Suspense>
              </div>
            )
          }
          return <p key={key}>{part.content}</p>
        }

        if (part.type === 'document') {
          return (
            <section className="message-document" key={key}>
              <header className="message-part-heading">
                <FileIcon />
                <span><strong>{part.title || 'Markdown 文档'}</strong><small>{part.format || 'markdown'}</small></span>
              </header>
              <div className="assistant-markdown">
                <Suspense fallback={<p>{part.content}</p>}>
                  <ChatMarkdown content={part.content} />
                </Suspense>
              </div>
            </section>
          )
        }

        if (part.type === 'search_result') {
          const kind = part.resultKind || 'article'
          const mediaSource = contentPartUrl(part)
          const sourceUrl = part.sourceUrl || part.url || ''
          const actionKey = sourceUrl || mediaSource || key
          const actionState = resourceActions[actionKey]
          return (
            <article className={`search-result-card is-${kind}`} key={key}>
              {kind === 'image' && mediaSource && (
                <a className="search-result-media" href={sourceUrl || mediaSource} target="_blank" rel="noreferrer" title="打开图片来源">
                  <img src={contentPartUrl(part, true) || mediaSource} alt={part.alt || part.title || '网络搜索图片'} loading="lazy" />
                </a>
              )}
              {kind === 'video' && mediaSource && (
                <a className="search-result-media search-result-video" href={sourceUrl || mediaSource} target="_blank" rel="noreferrer" title="打开视频来源">
                  {contentPartUrl(part, true) ? <img src={contentPartUrl(part, true)} alt={part.title || '网络视频封面'} loading="lazy" /> : <VideoIcon />}
                  <span><VideoIcon /> 视频结果</span>
                </a>
              )}
              <div className="search-result-copy">
                <div className="search-result-kind"><InternetIcon /><span>{kind === 'image' ? '图片结果' : kind === 'video' ? '视频结果' : '文章结果'}</span></div>
                <a className="search-result-title" href={sourceUrl || undefined} target="_blank" rel="noreferrer">
                  {part.title || part.content || '未命名搜索结果'}
                </a>
                {part.snippet && <p>{part.snippet}</p>}
                <div className="search-result-meta">
                  <span>{part.sourceName || '网络来源'}</span>
                  {part.publishedAt && <span>{part.publishedAt}</span>}
                  {sourceUrl && <a href={sourceUrl} target="_blank" rel="noreferrer"><LinkIcon />打开来源</a>}
                  {(sourceUrl || mediaSource) && <div className="search-result-resource-actions"><Button size="small" variant="text" disabled={Boolean(actionState)} loading={actionState === 'saving'} icon={<SaveIcon />} onClick={() => void saveSearchResult(part, actionKey, false)}>{actionState === 'saved' ? '已保存引用' : actionState === 'local' ? '已在本地' : '保存引用'}</Button><Button size="small" variant="text" disabled={actionState === 'saving' || actionState === 'downloading' || actionState === 'local'} loading={actionState === 'downloading'} icon={<DownloadIcon />} onClick={() => void saveSearchResult(part, actionKey, true)}>{actionState === 'local' ? '已下载' : '下载到本地'}</Button></div>}
                </div>
              </div>
            </article>
          )
        }

        if (part.type === 'code') {
          return (
            <section className="message-code" key={key}>
              <header className="message-part-heading">
                <CodeIcon />
                <span><strong>{part.title || part.language || '代码'}</strong><small>{part.language || 'text'}</small></span>
                <Button shape="square" size="small" variant="text" aria-label="复制代码" title="复制代码" icon={<CopyIcon />} onClick={() => copyCode(part.content)} />
              </header>
              <pre><code>{part.content}</code></pre>
            </section>
          )
        }

        if (part.type === 'image') {
          const source = contentPartUrl(part)
          return (
            <figure className="message-media image" key={key}>
              {source ? (
                <a href={source} target="_blank" rel="noreferrer" title="查看原图">
                  <img src={contentPartUrl(part, true) || source} alt={part.alt || part.title || 'AI 返回图片'} loading="lazy" />
                </a>
              ) : <div className="message-media-placeholder"><ImageIcon /><span>图片尚未关联本地文件</span></div>}
              {(part.title || part.sizeBytes) && <figcaption><strong>{part.title || '图片'}</strong><span>{formatFileSize(part.sizeBytes)}</span></figcaption>}
            </figure>
          )
        }

        if (part.type === 'video') {
          const source = contentPartUrl(part)
          return (
            <section className="message-media video" key={key}>
              {source ? (
                <video controls preload="metadata" poster={contentPartUrl(part, true) || undefined}>
                  <source src={source} type={part.mimeType || undefined} />
                </video>
              ) : <div className="message-media-placeholder"><VideoIcon /><span>视频尚未关联本地文件</span></div>}
              <div className="message-media-caption"><strong>{part.title || '视频'}</strong><span>{formatFileSize(part.sizeBytes)}</span></div>
            </section>
          )
        }

        const source = contentPartUrl(part)
        return (
          <a className="message-file" href={source || undefined} download={part.title || undefined} key={key} aria-disabled={!source}>
            <FileIcon />
            <span><strong>{part.title || '文件'}</strong><small>{part.mimeType || formatFileSize(part.sizeBytes) || '本地资源'}</small></span>
            <DownloadIcon />
          </a>
        )
      })}
    </div>
  )
}

export function ChatView() {
  const [conversations, setConversations] = useState<ChatConversation[]>([])
  const [activeId, setActiveId] = useState('')
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [draft, setDraft] = useState('')
  const [conversationQuery, setConversationQuery] = useState('')
  const [webSearch, setWebSearch] = useState(false)
  const [plugins, setPlugins] = useState<LocalPlugin[]>([])
  const [selectedSkillIds, setSelectedSkillIds] = useState<string[]>([])
  const [skillPickerOpen, setSkillPickerOpen] = useState(false)
  const [skillConfirmationOpen, setSkillConfirmationOpen] = useState(false)
  const [pendingConfirmationRunId, setPendingConfirmationRunId] = useState('')
  const [toolStatus, setToolStatus] = useState<ToolStatus | null>(null)
  const [models, setModels] = useState<ModelConfiguration[]>([])
  const [selectedModelId, setSelectedModelId] = useState('')
  const [modelPickerOpen, setModelPickerOpen] = useState(false)
  const [loading, setLoading] = useState(true)
  const [sending, setSending] = useState(false)
  const [activeRunId, setActiveRunId] = useState('')
  const [errorMessage, setErrorMessage] = useState('')
  const [serverContextTokens, setServerContextTokens] = useState<number | null>(null)
  const modelPickerRef = useRef<HTMLDivElement>(null)
  const skillPickerRef = useRef<HTMLDivElement>(null)
  const eventSourceRef = useRef<EventSource | null>(null)
  const messageScrollRef = useRef<HTMLDivElement>(null)

  const activeConversation = useMemo(
    () => conversations.find((conversation) => conversation.id === activeId),
    [activeId, conversations],
  )
  const availableModels = useMemo(
    () => models.filter((item) => item.category === 'LLM' && item.enabled && item.keyConfigured),
    [models],
  )
  const selectedModel = availableModels.find((item) => item.id === selectedModelId) ?? availableModels[0]
  const visibleConversations = useMemo(() => {
    const keyword = conversationQuery.trim().toLocaleLowerCase()
    if (!keyword) return conversations
    return conversations.filter((conversation) => `${conversation.title} ${conversation.summary ?? ''}`.toLocaleLowerCase().includes(keyword))
  }, [conversationQuery, conversations])
  const contextWindow = selectedModel?.contextWindow ?? 128000
  const compressionWindow = selectedModel?.compressionContextWindow ?? 96000
  const estimatedContextTokens = useMemo(
    () => 256 + messages.reduce((total, message) => total + estimateTokens(message.content) + 8, 0) + estimateTokens(draft),
    [draft, messages],
  )
  const contextTokens = serverContextTokens ?? estimatedContextTokens
  const contextUsage = Math.min(100, (contextTokens / contextWindow) * 100)
  const compressionPoint = Math.min(100, (compressionWindow / contextWindow) * 100)
  const compressionPending = contextTokens >= compressionWindow
  const availableSkills = useMemo(
    () => plugins.filter((plugin) => plugin.status === 'ENABLED').flatMap((plugin) => plugin.skills.map((skill) => ({ plugin, skill, ref: `${plugin.id}:${skill.id}` }))),
    [plugins],
  )
  const selectedSkills = useMemo(
    () => availableSkills.filter((item) => selectedSkillIds.includes(item.ref)),
    [availableSkills, selectedSkillIds],
  )
  useEffect(() => {
    Promise.all([listModelConfigurations(), listChatConversations(), listPlugins()])
      .then(([modelItems, conversationItems, pluginItems]) => {
        const enabled = modelItems.filter((item) => item.category === 'LLM' && item.enabled && item.keyConfigured)
        setModels(modelItems)
        setConversations(conversationItems)
        setPlugins(pluginItems)
        setActiveId(conversationItems[0]?.id ?? '')
        setSelectedModelId(conversationItems[0]?.modelConfigurationId && enabled.some((item) => item.id === conversationItems[0].modelConfigurationId)
          ? conversationItems[0].modelConfigurationId
          : enabled[0]?.id ?? '')
      })
      .catch((error) => setErrorMessage(getApiErrorMessage(error, '无法加载通用聊天数据')))
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    if (!activeId) {
      setMessages([])
      setToolStatus(null)
      return
    }
    if (sending) return
    setServerContextTokens(null)
    listChatMessages(activeId)
      .then(setMessages)
      .catch((error) => setErrorMessage(getApiErrorMessage(error, '无法加载会话消息')))
  }, [activeId, sending])

  useEffect(() => {
    const conversationModelId = activeConversation?.modelConfigurationId
    if (conversationModelId && availableModels.some((item) => item.id === conversationModelId)) {
      setSelectedModelId(conversationModelId)
    } else if (!selectedModelId || !availableModels.some((item) => item.id === selectedModelId)) {
      setSelectedModelId(availableModels[0]?.id ?? '')
    }
  }, [activeConversation?.modelConfigurationId, availableModels, selectedModelId])

  useEffect(() => {
    if (!modelPickerOpen) return
    function closeOnOutsideClick(event: MouseEvent) {
      if (!modelPickerRef.current?.contains(event.target as Node)) setModelPickerOpen(false)
      if (!skillPickerRef.current?.contains(event.target as Node)) setSkillPickerOpen(false)
    }
    function closeOnEscape(event: globalThis.KeyboardEvent) {
      if (event.key === 'Escape') setModelPickerOpen(false)
    }
    document.addEventListener('pointerdown', closeOnOutsideClick)
    document.addEventListener('keydown', closeOnEscape)
    return () => {
      document.removeEventListener('pointerdown', closeOnOutsideClick)
      document.removeEventListener('keydown', closeOnEscape)
    }
  }, [modelPickerOpen, skillPickerOpen])

  useEffect(() => {
    messageScrollRef.current?.scrollTo({ top: messageScrollRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages])

  useEffect(() => () => eventSourceRef.current?.close(), [])

  async function createConversation() {
    if (sending) return
    try {
      setErrorMessage('')
      const conversation = await createChatConversation({ modelConfigurationId: selectedModel?.id })
      setConversations((current) => [conversation, ...current])
      setActiveId(conversation.id)
      setMessages([])
      setDraft('')
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, '新建会话失败'))
    }
  }

  async function removeConversation(id: string) {
    if (sending && id === activeId) return
    try {
      await deleteChatConversation(id)
      setConversations((current) => {
        const next = current.filter((conversation) => conversation.id !== id)
        if (id === activeId) setActiveId(next[0]?.id ?? '')
        return next
      })
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, '删除会话失败'))
    }
  }

  async function selectModel(model: ModelConfiguration) {
    setSelectedModelId(model.id)
    setModelPickerOpen(false)
    if (!activeConversation) return
    try {
      const updated = await updateChatConversation(activeConversation.id, { modelConfigurationId: model.id })
      setConversations((current) => current.map((item) => item.id === updated.id ? updated : item))
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, '保存会话模型失败'))
    }
  }

  async function resolveConversation(): Promise<ChatConversation> {
    if (activeConversation) return activeConversation
    const conversation = await createChatConversation({ modelConfigurationId: selectedModel?.id })
    setConversations((current) => [conversation, ...current])
    setActiveId(conversation.id)
    return conversation
  }

  async function sendMessage(content = draft) {
    const text = content.trim()
    if (!text || sending) return
    if (!selectedModel) {
      setErrorMessage('请先在服务配置中添加并启用一个已配置 API Key 的大语言模型')
      return
    }
    try {
      setSending(true)
      setErrorMessage('')
      setDraft('')
      setServerContextTokens(null)
      setToolStatus(null)
      const conversation = await resolveConversation()
      const result = await startChatRun(conversation.id, {
        content: text,
        parts: [{ type: 'text', content: text }],
        modelConfigurationId: selectedModel.id,
        webSearchEnabled: webSearch,
        skillIds: selectedSkillIds,
        skillConfirmationAccepted: false,
      })
      const streamingId = `stream-${result.run.id}`
      const streamingMessage: ChatMessage = {
        id: streamingId,
        conversationId: conversation.id,
        sequence: result.userMessage.sequence + 1,
        role: 'ASSISTANT',
        content: '',
        parts: [{ type: 'text', content: '' }],
        status: result.confirmationRequired ? 'WAITING_CONFIRMATION' : 'STREAMING',
        metadata: { runId: result.run.id },
        createdAt: new Date().toISOString(),
      }
      setMessages((current) => [...current, result.userMessage, streamingMessage])
      setConversations((current) => current.map((item) => item.id === conversation.id ? {
        ...item,
        title: item.messageCount === 0 ? text.slice(0, 18) : item.title,
        summary: text.slice(0, 160),
        modelConfigurationId: selectedModel.id,
        messageCount: item.messageCount + 1,
        lastMessageAt: result.userMessage.createdAt,
        updatedAt: result.userMessage.createdAt,
      } : item))
      setActiveRunId(result.run.id)
      if (result.confirmationRequired) {
        setPendingConfirmationRunId(result.run.id)
        setSkillConfirmationOpen(true)
      }

      eventSourceRef.current?.close()
      eventSourceRef.current = subscribeChatRun(result.run.id, {
        onContext: (payload) => setServerContextTokens(payload.estimatedTokens),
        onConfirmationRequired: ({ runId }) => {
          setPendingConfirmationRunId(runId)
          setSkillConfirmationOpen(true)
        },
        onConfirmationAccepted: () => {
          setSkillConfirmationOpen(false)
          setPendingConfirmationRunId('')
          setMessages((current) => current.map((item) => item.id === streamingId ? { ...item, status: 'STREAMING' } : item))
        },
        onConfirmationRejected: ({ message }) => {
          setMessages((current) => current.map((item) => item.id === streamingId
            ? { ...item, content: message, parts: [{ type: 'text', content: message }], status: 'CANCELLED' }
            : item))
          finishStreaming()
        },
        onDelta: ({ delta }) => {
          setMessages((current) => current.map((message) => message.id === streamingId
            ? {
                ...message,
                content: message.content + delta,
                parts: [{ type: 'text', content: message.content + delta }],
              }
            : message))
        },
        onToolStarted: ({ toolName }) => {
          setToolStatus({
            phase: 'running',
            title: toolName === 'delegate_web_search' ? '正在委派网络搜索子代理' : toolName === 'web_search' ? '正在联网搜索' : '正在调用工具',
            detail: toolName === 'delegate_web_search' ? '模型将按任务复杂度选择 1–3 个子代理，每个随机调用 3 个搜索服务' : undefined,
          })
        },
        onToolCompleted: ({ status, metadata }) => {
          const succeeded = status.toLowerCase() === 'success'
          const provider = metadata?.successfulProviders?.join(' + ') || metadata?.provider
          const total = metadata?.total
          const intersectionTotal = metadata?.intersectionTotal
          const averageMatchScore = metadata?.averageMatchScore
          const successfulSubAgents = metadata?.successfulSubAgents
          const subAgentCount = metadata?.subAgentCount
          const apiCallCount = metadata?.apiCallCount
          const duration = metadata?.durationMs
          const details = [
            typeof successfulSubAgents === 'number' && typeof subAgentCount === 'number'
              ? `${successfulSubAgents}/${subAgentCount} 个子代理完成`
              : '',
            typeof apiCallCount === 'number' ? `${apiCallCount} 次搜索 API 调用` : '',
            provider,
            typeof intersectionTotal === 'number' ? `${intersectionTotal} 条多源交集` : '',
            typeof total === 'number' ? `${total} 条结果` : '',
            typeof averageMatchScore === 'number' ? `平均符合度 ${averageMatchScore}%` : '',
            typeof duration === 'number' ? `${duration} ms` : '',
          ].filter(Boolean).join(' · ')
          setToolStatus({
            phase: succeeded ? 'success' : 'error',
            title: succeeded ? '联网搜索完成' : '联网搜索失败',
            detail: details || metadata?.query,
          })
        },
        onCompleted: ({ message }) => {
          setMessages((current) => current.map((item) => item.id === streamingId ? message : item))
          setConversations((current) => current.map((item) => item.id === conversation.id ? {
            ...item,
            summary: message.content.slice(0, 160),
            messageCount: item.messageCount + 1,
            lastMessageAt: message.createdAt,
            updatedAt: message.createdAt,
          } : item))
          finishStreaming()
        },
        onFailed: ({ message }) => {
          setMessages((current) => current.map((item) => item.id === streamingId
            ? { ...item, content: message, parts: [{ type: 'text', content: message }], status: 'FAILED' }
            : item))
          setErrorMessage(message)
          finishStreaming()
        },
        onCancelled: () => {
          setMessages((current) => current.map((item) => item.id === streamingId
            ? {
                ...item,
                content: item.content || '已停止生成',
                parts: [{ type: 'text', content: item.content || '已停止生成' }],
                status: 'CANCELLED',
              }
            : item))
          finishStreaming()
        },
      })
    } catch (error) {
      setSending(false)
      setActiveRunId('')
      setDraft(text)
      setErrorMessage(getApiErrorMessage(error, '发送消息失败'))
    }
  }

  function toggleSkill(ref: string) {
    setSelectedSkillIds((current) => current.includes(ref) ? current.filter((item) => item !== ref) : [...current, ref])
  }

  async function confirmSkillSend() {
    if (!pendingConfirmationRunId) return
    try {
      await confirmChatRun(pendingConfirmationRunId, true)
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, '确认 Skill 执行失败'))
    }
  }

  async function rejectSkillSend() {
    if (!pendingConfirmationRunId) return
    try {
      await confirmChatRun(pendingConfirmationRunId, false)
      setSkillConfirmationOpen(false)
      setPendingConfirmationRunId('')
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, '取消 Skill 执行失败'))
    }
  }

  function finishStreaming() {
    eventSourceRef.current?.close()
    eventSourceRef.current = null
    setSending(false)
    setActiveRunId('')
  }

  async function stopRun() {
    if (!activeRunId) return
    try {
      await cancelChatRun(activeRunId)
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, '停止生成失败'))
    }
  }

  function handleComposerKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      void sendMessage()
    }
  }

  return (
    <section className="chat-view">
      <aside className="conversation-pane" aria-label="会话列表">
        <div className="conversation-pane-heading">
          <h2>会话</h2>
          <Button shape="square" variant="text" aria-label="新建会话" title="新建会话" icon={<AddIcon />} disabled={sending} onClick={() => void createConversation()} />
        </div>

        <div className="conversation-search">
          <Input
            size="small"
            clearable
            value={conversationQuery}
            placeholder="搜索会话"
            prefixIcon={<SearchIcon />}
            onChange={setConversationQuery}
          />
        </div>

        <div className="conversation-list">
          {loading && <span className="conversation-loading">正在读取本地会话...</span>}
          {!loading && visibleConversations.length === 0 && (
            <span className="conversation-loading">{conversationQuery ? '没有匹配的会话' : '还没有会话'}</span>
          )}
          {!loading && visibleConversations.map((conversation) => (
            <button
              className={`conversation-item ${conversation.id === activeId ? 'is-active' : ''}`}
              key={conversation.id}
              type="button"
              onClick={() => !sending && setActiveId(conversation.id)}
            >
              <span className="conversation-copy">
                <strong>{conversation.title}</strong>
                <small>{conversation.summary || '等待输入问题'}</small>
              </span>
              <span className="conversation-meta">{formatConversationTime(conversation.lastMessageAt || conversation.updatedAt)}</span>
            </button>
          ))}
        </div>

        <div className="conversation-footer">
          <span><CheckCircleIcon /> 已保存在本机</span>
          <strong>{conversations.length}</strong>
        </div>
      </aside>

      <div className="chat-workspace">
        <header className="chat-toolbar">
          <div className="chat-title">
            <strong>{activeConversation?.title ?? '新会话'}</strong>
            <span>{sending ? '正在生成回复' : '通用助手'}</span>
          </div>
          <div className="chat-toolbar-actions">
            <div className={`context-window ${compressionPending ? 'is-compression-pending' : ''}`} title={`当前估算 ${contextTokens.toLocaleString()} Token；达到 ${compressionWindow.toLocaleString()} Token 后触发自动压缩`}>
              <span className="context-window-label">{formatTokens(contextTokens)} / {formatTokens(contextWindow)}</span>
              <span className="context-window-track">
                <i style={{ width: `${contextUsage}%` }} />
                <b style={{ left: `${compressionPoint}%` }} />
              </span>
            </div>
            <Button
              shape="square"
              variant="text"
              aria-label="删除当前会话"
              icon={<DeleteIcon />}
              disabled={!activeConversation || sending}
              onClick={() => activeConversation && void removeConversation(activeConversation.id)}
            />
          </div>
        </header>

        <div className="message-scroll" ref={messageScrollRef}>
          {messages.length > 0 ? (
            <div className="message-list">
              {messages.map((message) => (
                <article className={`message-row ${message.role.toLowerCase()} ${message.status.toLowerCase()}`} key={message.id}>
                  {message.role === 'ASSISTANT' && <div className="assistant-mark">AI</div>}
                  <div className="message-content">
                    <div className="message-label">
                      <strong>{message.role === 'ASSISTANT' ? '本地助手' : '你'}</strong>
                      <span>{formatMessageTime(message.createdAt)}</span>
                      {message.status === 'STREAMING' && <span className="streaming-status">生成中</span>}
                      {message.status === 'WAITING_CONFIRMATION' && <span className="streaming-status">等待确认</span>}
                    </div>
                    {message.content || message.parts?.length ? (
                      <StructuredMessageContent message={message} />
                    ) : <p>{message.status === 'STREAMING' ? '正在思考...' : message.status === 'WAITING_CONFIRMATION' ? '等待确认后继续执行...' : ''}</p>}
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <div className="empty-chat">
              <div className="empty-chat-mark"><ChatBubbleIcon /></div>
              <span className="eyebrow">GENERAL ASSISTANT</span>
              <h1>有什么想一起处理的？</h1>
              <p>日常问答、内容创作、资料分析和开放式任务都可以从这里开始。</p>
              <div className="starter-prompts">
                {starterPrompts.map((prompt) => (
                  <button key={prompt} type="button" disabled={sending} onClick={() => void sendMessage(prompt)}>{prompt}</button>
                ))}
              </div>
            </div>
          )}
        </div>

        <footer className="composer-shell">
          <div className="composer-frame">
            {errorMessage && <div className="chat-error" role="alert">{errorMessage}</div>}
            {toolStatus && (
              <div className={`chat-tool-status is-${toolStatus.phase}`} role="status">
                <span className="chat-tool-status-icon">
                  {toolStatus.phase === 'success' ? <CheckCircleIcon /> : toolStatus.phase === 'error' ? <StopCircleIcon /> : <InternetIcon />}
                </span>
                <span className="chat-tool-status-copy">
                  <strong>{toolStatus.title}</strong>
                  {toolStatus.detail && <small>{toolStatus.detail}</small>}
                </span>
              </div>
            )}
            <Textarea
              className="chat-composer"
              autosize={{ minRows: 2, maxRows: 6 }}
              value={draft}
              disabled={sending}
              placeholder="给本地助手发送消息"
              onChange={(value) => setDraft(value)}
              onKeydown={(_, context) => handleComposerKeyDown(context.e)}
            />
            <div className="composer-actions">
              <div className="composer-tools">
                <div className={`model-picker ${modelPickerOpen ? 'is-open' : ''}`} ref={modelPickerRef}>
                  <button
                    className="model-picker-trigger"
                    type="button"
                    aria-haspopup="listbox"
                    aria-expanded={modelPickerOpen}
                    disabled={availableModels.length === 0 || sending}
                    onClick={() => setModelPickerOpen((current) => !current)}
                  >
                    <span className="model-picker-mark">{protocolCode(selectedModel)}</span>
                    <span className="model-picker-current">
                      <strong>{selectedModel?.name ?? '选择模型'}</strong>
                    </span>
                    <ChevronDownIcon className="model-picker-chevron" />
                  </button>
                  {modelPickerOpen && (
                    <div className="model-picker-popover" role="listbox" aria-label="选择对话模型">
                      <div className="model-picker-heading">
                        <strong>选择对话模型</strong>
                        <span>{availableModels.length} 个可用</span>
                      </div>
                      <div className="model-picker-list">
                        {availableModels.map((model) => (
                          <button
                            className={`model-picker-option ${model.id === selectedModel?.id ? 'is-selected' : ''}`}
                            type="button"
                            role="option"
                            aria-selected={model.id === selectedModel?.id}
                            key={model.id}
                            onClick={() => void selectModel(model)}
                          >
                            <span className="model-picker-mark">{protocolCode(model)}</span>
                            <span className="model-picker-option-copy">
                              <span className="model-picker-option-title">
                                <strong>{model.name}</strong>
                                {model.id === selectedModel?.id && <CheckCircleIcon />}
                              </span>
                              <code>{model.modelId}</code>
                              <span className="model-picker-meta">
                                <small>{protocolLabel(model)}</small>
                                <small>{formatTokens(model.contextWindow ?? 128000)} 上下文</small>
                                {model.supportsImages && <small className="supports-images"><ImageIcon /> 图片</small>}
                              </span>
                            </span>
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
                <div className={`skill-picker ${skillPickerOpen ? 'is-open' : ''}`} ref={skillPickerRef}>
                  <button
                    className={`skill-picker-trigger ${selectedSkillIds.length ? 'is-active' : ''}`}
                    type="button"
                    aria-haspopup="listbox"
                    aria-expanded={skillPickerOpen}
                    disabled={sending}
                    onClick={() => setSkillPickerOpen((current) => !current)}
                    title="选择 Skill"
                  >
                    <ToolsIcon />
                    <span>{selectedSkillIds.length ? `Skill ${selectedSkillIds.length}` : 'Skill'}</span>
                    <ChevronDownIcon />
                  </button>
                  {skillPickerOpen && (
                    <div className="skill-picker-popover" role="listbox" aria-label="选择 Skill">
                      <div className="skill-picker-heading"><strong>本次对话 Skill</strong><span>{availableSkills.length} 个可用</span></div>
                      {availableSkills.length === 0 ? <p className="skill-picker-empty">暂无已启用 Skill</p> : (
                        <div className="skill-picker-list">
                          {availableSkills.map(({ plugin, skill, ref }) => (
                            <label className="skill-picker-option" key={ref}>
                              <input type="checkbox" checked={selectedSkillIds.includes(ref)} onChange={() => toggleSkill(ref)} />
                              <span className="skill-picker-option-copy"><strong>{skill.name}</strong><small>{plugin.name} · {skill.tools.length ? skill.tools.join(', ') : '无工具'}</small></span>
                              {skill.confirmation !== 'never' && <span className="skill-picker-risk">需确认</span>}
                            </label>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
                <Button shape="square" variant="text" aria-label="添加附件" icon={<AttachIcon />} disabled title="附件工具将在后续阶段接入" />
                <Button
                  className={`web-search-toggle ${webSearch ? 'is-active' : ''}`}
                  shape="square"
                  variant="text"
                  aria-label={webSearch ? '禁止模型联网搜索' : '允许模型联网搜索'}
                  aria-pressed={webSearch}
                  icon={<InternetIcon />}
                  disabled={sending}
                  title={webSearch ? '模型可自行判断是否联网搜索' : '允许模型自行判断是否联网搜索'}
                  onClick={() => setWebSearch((current) => !current)}
                />
              </div>
              {sending ? (
                <Button shape="circle" theme="danger" variant="outline" aria-label="停止生成" icon={<StopCircleIcon />} onClick={() => void stopRun()} />
              ) : (
                <Button shape="circle" theme="primary" aria-label="发送消息" icon={<SendIcon />} disabled={!draft.trim() || !selectedModel} onClick={() => void sendMessage()} />
              )}
            </div>
          </div>
          <p className="composer-hint">Enter 发送，Shift + Enter 换行</p>
        </footer>
      </div>
      {skillConfirmationOpen && (
        <div className="skill-confirm-backdrop" role="presentation" onMouseDown={() => void rejectSkillSend()}>
          <section className="skill-confirm-dialog" role="dialog" aria-modal="true" aria-labelledby="skill-confirm-title" onMouseDown={(event) => event.stopPropagation()}>
            <div className="skill-confirm-icon"><ToolsIcon /></div>
            <h2 id="skill-confirm-title">确认启用 Skill</h2>
            <p>所选 Skill 可能访问网络或修改本地资源。仅在本次发送中按声明的工具白名单执行。</p>
            <div className="skill-confirm-list">{selectedSkills.map(({ plugin, skill }) => <span key={`${plugin.id}:${skill.id}`}>{plugin.name} / {skill.name}</span>)}</div>
            <div className="skill-confirm-actions"><Button variant="text" onClick={() => void rejectSkillSend()}>取消</Button><Button theme="primary" onClick={() => void confirmSkillSend()}>继续执行</Button></div>
          </section>
        </div>
      )}
    </section>
  )
}
