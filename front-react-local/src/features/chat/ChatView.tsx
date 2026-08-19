import { useMemo, useState, type KeyboardEvent } from 'react'
import { Button, Switch, Tag, Textarea } from 'tdesign-react'
import {
  AddIcon,
  AttachIcon,
  ChatBubbleIcon,
  CheckCircleIcon,
  DeleteIcon,
  InternetIcon,
  MoreIcon,
  SendIcon,
} from 'tdesign-icons-react'
import './chat.css'

type ChatMessage = {
  id: string
  role: 'assistant' | 'user'
  content: string
  time: string
}

type Conversation = {
  id: string
  title: string
  summary: string
  updatedAt: string
  messages: ChatMessage[]
}

const initialConversations: Conversation[] = [
  {
    id: 'local-stack',
    title: '本地技术栈梳理',
    summary: 'SQLite、Zvec 与 DiskCache 的职责边界',
    updatedAt: '刚刚',
    messages: [
      {
        id: 'welcome-1',
        role: 'assistant',
        content: '你好，我是本地通用助手。这里处理日常问答、写作、分析和开放式任务；需要学习规划时，可以切换到“学习任务”模块。',
        time: '10:24',
      },
      {
        id: 'question-1',
        role: 'user',
        content: '帮我整理一下 SQLite、Zvec 和 DiskCache 在本地版中的职责边界。',
        time: '10:25',
      },
      {
        id: 'answer-1',
        role: 'assistant',
        content: '可以按数据寿命划分：SQLite 保存需要事务和长期维护的业务数据；Zvec 保存可检索的向量索引；DiskCache 保存能够重新计算的临时结果。文件原文则直接落在本地文件目录。',
        time: '10:25',
      },
    ],
  },
  {
    id: 'release-notes',
    title: '整理版本说明',
    summary: '把提交记录改写成简洁的发布说明',
    updatedAt: '昨天',
    messages: [],
  },
  {
    id: 'search-comparison',
    title: '搜索服务对比',
    summary: '比较 AnySearch、Tavily 与 Exa 的适用场景',
    updatedAt: '周一',
    messages: [],
  },
]

const starterPrompts = [
  '总结一份本地文档',
  '帮我拆解一个开发任务',
  '比较几种技术方案',
]

function createId(prefix: string) {
  return `${prefix}-${Date.now()}-${Math.random().toString(16).slice(2)}`
}

export function ChatView() {
  const [conversations, setConversations] = useState(initialConversations)
  const [activeId, setActiveId] = useState(initialConversations[0].id)
  const [draft, setDraft] = useState('')
  const [webSearch, setWebSearch] = useState(false)
  const [model, setModel] = useState('默认大语言模型')

  const activeConversation = useMemo(
    () => conversations.find((conversation) => conversation.id === activeId) ?? conversations[0],
    [activeId, conversations],
  )

  function createConversation() {
    const conversation: Conversation = {
      id: createId('conversation'),
      title: '新会话',
      summary: '等待输入问题',
      updatedAt: '刚刚',
      messages: [],
    }
    setConversations((current) => [conversation, ...current])
    setActiveId(conversation.id)
    setDraft('')
  }

  function deleteConversation(id: string) {
    setConversations((current) => {
      const next = current.filter((conversation) => conversation.id !== id)
      if (id === activeId) setActiveId(next[0]?.id ?? '')
      return next
    })
  }

  function sendMessage(content = draft) {
    const text = content.trim()
    if (!text) return

    if (!activeConversation) {
      const message: ChatMessage = {
        id: createId('message'),
        role: 'user',
        content: text,
        time: new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' }),
      }
      const conversation: Conversation = {
        id: createId('conversation'),
        title: text.slice(0, 18),
        summary: text,
        updatedAt: '刚刚',
        messages: [message],
      }
      setConversations([conversation])
      setActiveId(conversation.id)
      setDraft('')
      return
    }

    const message: ChatMessage = {
      id: createId('message'),
      role: 'user',
      content: text,
      time: new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' }),
    }

    setConversations((current) => current.map((conversation) => (
      conversation.id === activeConversation.id
        ? {
            ...conversation,
            title: conversation.messages.length === 0 ? text.slice(0, 18) : conversation.title,
            summary: text,
            updatedAt: '刚刚',
            messages: [...conversation.messages, message],
          }
        : conversation
    )))
    setDraft('')
  }

  function handleComposerKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      sendMessage()
    }
  }

  return (
    <section className="chat-view">
      <aside className="conversation-pane" aria-label="会话列表">
        <div className="conversation-pane-heading">
          <div>
            <span className="eyebrow">CONVERSATIONS</span>
            <h2>通用聊天</h2>
          </div>
          <Button shape="square" theme="primary" aria-label="新建会话" icon={<AddIcon />} onClick={createConversation} />
        </div>

        <div className="conversation-list">
          {conversations.map((conversation) => (
            <button
              className={`conversation-item ${conversation.id === activeId ? 'is-active' : ''}`}
              key={conversation.id}
              type="button"
              onClick={() => setActiveId(conversation.id)}
            >
              <span className="conversation-icon"><ChatBubbleIcon /></span>
              <span className="conversation-copy">
                <strong>{conversation.title}</strong>
                <small>{conversation.summary}</small>
              </span>
              <span className="conversation-meta">{conversation.updatedAt}</span>
            </button>
          ))}
        </div>

        <div className="conversation-footer">
          <span><CheckCircleIcon /> 会话保存在本机</span>
          <strong>{conversations.length} 个会话</strong>
        </div>
      </aside>

      <div className="chat-workspace">
        <header className="chat-toolbar">
          <div className="chat-title">
            <strong>{activeConversation?.title ?? '新会话'}</strong>
            <span>独立于学习任务的通用助手</span>
          </div>
          <div className="chat-toolbar-actions">
            <label className="model-picker">
              <span>模型</span>
              <select value={model} onChange={(event) => setModel(event.target.value)}>
                <option>默认大语言模型</option>
                <option>OpenAI 协议模型</option>
                <option>Anthropic 协议模型</option>
                <option>Gemini 协议模型</option>
              </select>
            </label>
            <Button
              shape="square"
              variant="text"
              aria-label="删除当前会话"
              icon={<DeleteIcon />}
              disabled={!activeConversation}
              onClick={() => activeConversation && deleteConversation(activeConversation.id)}
            />
            <Button shape="square" variant="text" aria-label="更多会话操作" icon={<MoreIcon />} />
          </div>
        </header>

        <div className="message-scroll">
          {activeConversation && activeConversation.messages.length > 0 ? (
            <div className="message-list">
              {activeConversation.messages.map((message) => (
                <article className={`message-row ${message.role}`} key={message.id}>
                  {message.role === 'assistant' && <div className="assistant-mark">AI</div>}
                  <div className="message-content">
                    <div className="message-label">
                      <strong>{message.role === 'assistant' ? '本地助手' : '你'}</strong>
                      <span>{message.time}</span>
                    </div>
                    <p>{message.content}</p>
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
                  <button key={prompt} type="button" onClick={() => sendMessage(prompt)}>{prompt}</button>
                ))}
              </div>
            </div>
          )}
        </div>

        <footer className="composer-shell">
          <Textarea
            className="chat-composer"
            autosize={{ minRows: 2, maxRows: 6 }}
            value={draft}
            placeholder="输入消息，Enter 发送，Shift + Enter 换行"
            onChange={(value) => setDraft(value)}
            onKeydown={(_, context) => handleComposerKeyDown(context.e)}
          />
          <div className="composer-actions">
            <div className="composer-tools">
              <Button shape="square" variant="text" aria-label="添加附件" icon={<AttachIcon />} />
              <label className="search-toggle">
                <InternetIcon />
                <span>联网搜索</span>
                <Switch size="small" value={webSearch} onChange={setWebSearch} />
              </label>
              {webSearch && <Tag theme="primary" variant="light">搜索已启用</Tag>}
            </div>
            <Button theme="primary" icon={<SendIcon />} disabled={!draft.trim()} onClick={() => sendMessage()}>发送</Button>
          </div>
        </footer>
      </div>
    </section>
  )
}
