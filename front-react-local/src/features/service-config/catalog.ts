export type ModelCategory = 'LLM' | 'EMBEDDING' | 'RERANKER' | 'OCR'
export type LlmProtocol = 'ANTHROPIC' | 'OPENAI' | 'GEMINI'
export type OpenAiApiFormat = 'RESPONSES' | 'CHAT_COMPLETIONS'

export type ModelAdapterDefinition = {
  id: string
  category: ModelCategory
  name: string
  shortCode: string
  protocol?: LlmProtocol
  contract: string
  implementation: string
  endpoint: string
  defaultBaseUrl: string
  defaultModelId?: string
  defaultMaxDimension?: number
  description: string
}

export type SearchProviderDefinition = {
  code: string
  name: string
  endpoint: string
  priority: 'P0' | 'P1' | 'P2'
  keyless?: boolean
  serviceType?: string
  serviceKind?: 'query' | 'image'
}

export const modelCategories: Array<{ id: ModelCategory; label: string; description: string }> = [
  { id: 'LLM', label: '大语言模型', description: 'A / O / G 三类协议' },
]

export const modelAdapters: ModelAdapterDefinition[] = [
  {
    id: 'anthropic-messages',
    category: 'LLM',
    name: 'Anthropic Protocol',
    shortCode: 'A',
    protocol: 'ANTHROPIC',
    contract: 'LlmProtocolAdapter',
    implementation: 'AnthropicProtocolAdapter',
    endpoint: 'Messages API',
    defaultBaseUrl: 'https://api.anthropic.com',
    description: '适配 Anthropic Messages、system 指令和流式事件。',
  },
  {
    id: 'openai-compatible',
    category: 'LLM',
    name: 'OpenAI Protocol',
    shortCode: 'O',
    protocol: 'OPENAI',
    contract: 'LlmProtocolAdapter',
    implementation: 'OpenAIProtocolAdapter',
    endpoint: 'Responses / Chat Completions',
    defaultBaseUrl: 'https://api.openai.com/v1',
    description: '适配 OpenAI 原生及兼容服务的工具调用和流式输出。',
  },
  {
    id: 'gemini-generate-content',
    category: 'LLM',
    name: 'Gemini Protocol',
    shortCode: 'G',
    protocol: 'GEMINI',
    contract: 'LlmProtocolAdapter',
    implementation: 'GeminiProtocolAdapter',
    endpoint: 'generateContent',
    defaultBaseUrl: 'https://generativelanguage.googleapis.com',
    description: '适配 Gemini contents、parts、安全配置和流式响应。',
  },
]

export const searchProviders: SearchProviderDefinition[] = [
  { code: 'ANYSEARCH', name: 'AnySearch', endpoint: 'https://api.anysearch.com/v1/search', priority: 'P0' },
  { code: 'TAVILY', name: 'Tavily', endpoint: 'https://api.tavily.com', priority: 'P1' },
  { code: 'EXA', name: 'Exa', endpoint: 'https://api.exa.ai', priority: 'P1' },
  { code: 'QUERIT', name: 'Querit', endpoint: 'https://api.querit.ai/v1/search', priority: 'P2' },
  { code: 'FIRECRAWL', name: 'Firecrawl', endpoint: 'https://api.firecrawl.dev', priority: 'P2' },
  { code: 'DOUBAO', name: '豆包搜索', endpoint: 'https://open.feedcoopapi.com/search_api/global_search', priority: 'P1' },
  { code: 'BAIDU_AI_SEARCH', name: '百度 · 智能搜索生成', endpoint: 'https://qianfan.baidubce.com/v2/ai_search/chat/completions', priority: 'P1', serviceType: 'AI_SEARCH', serviceKind: 'query' },
  { code: 'BAIDU_AI_SEARCH_FAST', name: '百度 · 智能搜索生成（高性能版）', endpoint: 'https://qianfan.baidubce.com/v2/ai_search/web_summary', priority: 'P1', serviceType: 'AI_SEARCH_FAST', serviceKind: 'query' },
  { code: 'BAIDU_WEB_SEARCH', name: '百度 · 百度搜索', endpoint: 'https://qianfan.baidubce.com/v2/ai_search/web_search', priority: 'P1', serviceType: 'WEB_SEARCH', serviceKind: 'query' },
  { code: 'BAIDU_IMAGE_SIMILAR', name: '百度 · 相似图搜索', endpoint: 'https://qianfan.baidubce.com/v2/tools/image_similar_info', priority: 'P1', serviceType: 'IMAGE_SIMILAR', serviceKind: 'image' },
  { code: 'SEARXNG', name: '本地 SearXNG', endpoint: 'http://localhost:8180', priority: 'P1', keyless: true },
]
