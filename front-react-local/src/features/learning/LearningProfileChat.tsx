import { useMemo, type KeyboardEvent } from 'react'
import { Button, Tag, Textarea } from 'tdesign-react'
import {
  CheckCircleIcon,
  RefreshIcon,
  SendIcon,
  UserListIcon,
} from 'tdesign-icons-react'
import {
  createLearningProfileSession,
  type LearningProfileSession,
  type ProfileDimension,
  type ProfileDraft,
} from './profileSession'

type ProfileDimensionDefinition = {
  key: ProfileDimension
  label: string
  emptyText: string
  patterns: RegExp[]
}

const profileDimensions: ProfileDimensionDefinition[] = [
  {
    key: 'goal',
    label: '目标与动机',
    emptyText: '从对话中识别想达成的结果',
    patterns: [/想|希望|目标|计划|准备|打算/, /掌握|完成|提升|转型|学习|实现|做出/],
  },
  {
    key: 'foundation',
    label: '知识与经验',
    emptyText: '识别已有知识、经验和起点',
    patterns: [/从零|刚开始|入门|基础|不会|不熟/, /了解|熟悉|掌握|接触|做过|经验|用过|学过/],
  },
  {
    key: 'preference',
    label: '学习方式',
    emptyText: '识别更有效的内容与练习方式',
    patterns: [/喜欢|偏好|适合|习惯/, /项目驱动|原理|示例|练习|问答|视频|文档|边做边学|先.*再/],
  },
  {
    key: 'rhythm',
    label: '时间与节奏',
    emptyText: '识别可用时间、频率和期限',
    patterns: [/每天|每周|周末|工作日|晚上|白天/, /小时|分钟|个月|期限|时间|节奏|月底|年底|之前/],
  },
  {
    key: 'challenge',
    label: '难点与障碍',
    emptyText: '识别当前困惑、薄弱点与阻碍',
    patterns: [/困难|难点|困惑|问题|薄弱|卡住|不懂|不清楚|跟不上|没时间/],
  },
]

const conversationStarters = [
  '我最近想系统学一项新技能',
  '我说说之前做过的项目吧',
  '最近有个知识点一直没弄明白',
]

function createId() {
  return `profile-${Date.now()}-${Math.random().toString(16).slice(2)}`
}

function analyzeProfileMessage(content: string) {
  return profileDimensions
    .filter((dimension) => dimension.patterns.some((pattern) => pattern.test(content)))
    .map((dimension) => dimension.key)
}

function extractDimensionEvidence(content: string, key: ProfileDimension) {
  const definition = profileDimensions.find((dimension) => dimension.key === key)
  if (!definition) return content

  const clauses = content
    .split(/[，。；,;\n]/)
    .map((clause) => clause.trim())
    .filter(Boolean)
  const matched = clauses.filter((clause) => definition.patterns.some((pattern) => pattern.test(clause)))
  return (matched.length > 0 ? matched.slice(0, 2).join('；') : content).slice(0, 120)
}

function mergeProfile(profile: ProfileDraft, content: string, detected: ProfileDimension[]) {
  const next = { ...profile }
  detected.forEach((key) => {
    const existing = profile[key]
    const evidence = extractDimensionEvidence(content, key)
    next[key] = existing.includes(evidence) ? existing : [...existing, evidence].slice(-3)
  })
  return next
}

function buildAssistantReply(detected: ProfileDimension[], profile: ProfileDraft) {
  if (detected.length === 0) {
    return '我先把这段内容放在当前学习上下文里。你可以继续讲具体经历、正在做的事情或最近的困惑，我会从后续对话中逐渐理解，不需要刻意填写画像。'
  }

  const labels = detected.map((key) => profileDimensions.find((dimension) => dimension.key === key)?.label).filter(Boolean)
  const missing = profileDimensions.filter((dimension) => profile[dimension.key].length === 0)
  const acknowledgement = `我从这段话里捕捉到了关于“${labels.join('、')}”的信息，画像草稿已经随对话更新。`

  if (detected.includes('challenge')) {
    return `${acknowledgement} 如果你愿意，可以接着说说已经尝试过哪些方法；这有助于我避免重复给出无效建议。`
  }

  if (detected.includes('goal') && profile.foundation.length === 0) {
    return `${acknowledgement} 后面聊到相关经历或当前掌握程度时，我也会把它们纳入判断，不必现在专门回答。`
  }

  if (missing.length > 0) {
    return `${acknowledgement} 我们可以继续从你最关心的地方聊起，其他信息会在需要时自然补充。`
  }

  return `${acknowledgement} 这份画像会继续变化，不会因为已经识别到这些内容就停止更新。`
}

type LearningProfileChatProps = {
  profileName: string
  session: LearningProfileSession
  onSessionChange: (session: LearningProfileSession) => void
  onSendMessage?: (content: string) => Promise<LearningProfileSession | undefined>
}

export function LearningProfileChat({ profileName, session, onSessionChange, onSendMessage }: LearningProfileChatProps) {
  const { messages, profile, draft } = session

  const signalCount = useMemo(
    () => Object.values(profile).filter((signals) => signals.length > 0).length,
    [profile],
  )
  const evidenceCount = useMemo(
    () => Object.values(profile).reduce((total, signals) => total + signals.length, 0),
    [profile],
  )

  async function sendMessage(content = draft) {
    const text = content.trim()
    if (!text) return

    if (onSendMessage) {
      const nextSession = await onSendMessage(text)
      if (nextSession) onSessionChange(nextSession)
      return
    }

    const detected = analyzeProfileMessage(text)
    const nextProfile = mergeProfile(profile, text, detected)
    const reply = buildAssistantReply(detected, nextProfile)

    onSessionChange({
      profile: nextProfile,
      messages: [
        ...messages,
        { id: createId(), role: 'user', content: text },
        { id: createId(), role: 'assistant', content: reply },
      ],
      draft: '',
    })
  }

  function resetProfile() {
    onSessionChange(createLearningProfileSession(profileName))
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      sendMessage()
    }
  }

  return (
    <section className="profile-chat-layout">
      <div className="profile-conversation">
        <header className="profile-chat-header">
          <div>
            <span className="eyebrow">PROFILE CONVERSATION</span>
            <h2>学习画像对话</h2>
            <p>自由对话，画像随聊天内容持续生成和修正。</p>
          </div>
          {!onSendMessage && <Button variant="outline" icon={<RefreshIcon />} onClick={resetProfile}>重新开始</Button>}
        </header>

        <div className="profile-message-scroll">
          <div className="profile-message-list">
            {messages.map((message) => (
              <article className={`profile-message ${message.role}`} key={message.id}>
                {message.role === 'assistant' && <span className="profile-agent-mark"><UserListIcon /></span>}
                <div>
                  <strong>{message.role === 'assistant' ? '画像助手' : '你'}</strong>
                  <p>{message.content}</p>
                </div>
              </article>
            ))}
          </div>
        </div>

        <footer className="profile-composer-shell">
          {messages.length === 1 && (
            <div className="profile-suggestions" aria-label="对话建议">
              {conversationStarters.map((suggestion) => (
                <button key={suggestion} type="button" onClick={() => void sendMessage(suggestion)}>{suggestion}</button>
              ))}
            </div>
          )}
          <Textarea
            className="profile-composer"
            autosize={{ minRows: 2, maxRows: 5 }}
            value={draft}
            placeholder="自然聊聊学习目标、经历、困惑或最近的计划"
            onChange={(value) => onSessionChange({ ...session, draft: value })}
            onKeydown={(_, context) => handleKeyDown(context.e)}
          />
          <div className="profile-composer-actions">
            <span>画像根据整段对话持续更新，不要求按固定格式回答</span>
            <Button theme="primary" icon={<SendIcon />} disabled={!draft.trim()} onClick={() => void sendMessage()}>发送</Button>
          </div>
        </footer>
      </div>

      <aside className="profile-summary" aria-label="实时学习画像">
        <div className="profile-summary-heading">
          <div>
            <span className="eyebrow">LIVE PROFILE</span>
            <h2>实时画像</h2>
          </div>
          <Tag theme="primary" variant="light">持续生成</Tag>
        </div>
        <div className="profile-signal-overview">
          <div><strong>{signalCount}</strong><span>已识别维度</span></div>
          <div><strong>{evidenceCount}</strong><span>对话信号</span></div>
        </div>

        <div className="profile-dimensions">
          {profileDimensions.map((dimension) => {
            const signals = profile[dimension.key]
            const hasSignals = signals.length > 0
            return (
              <div className={`profile-dimension ${hasSignals ? 'is-complete' : ''}`} key={dimension.key}>
                <span className="profile-dimension-status">
                  {hasSignals ? <CheckCircleIcon /> : <span />}
                </span>
                <div>
                  <strong>{dimension.label}</strong>
                  {hasSignals ? (
                    <div className="profile-evidence-list">
                      {signals.map((signal) => <p key={signal}>{signal}</p>)}
                    </div>
                  ) : (
                    <p>{dimension.emptyText}</p>
                  )}
                </div>
              </div>
            )
          })}
        </div>

        <div className="profile-boundary-note">
          <strong>生成方式</strong>
          <p>当前界面用轻量规则演示实时抽取。接入 FastAPI 与 AgentScope 后，将由画像智能体结合完整会话进行语义归纳、冲突修正和置信度判断，再写入本地 SQLite。</p>
        </div>
      </aside>
    </section>
  )
}
