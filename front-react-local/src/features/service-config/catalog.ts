export type ModelCategory = 'LLM' | 'IMAGE' | 'VIDEO' | 'EMBEDDING'
export type LlmProtocol = 'ANTHROPIC' | 'OPENAI' | 'GEMINI'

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
  description: string
}

export type SearchProviderDefinition = {
  code: string
  name: string
  endpoint: string
  priority: 'P0' | 'P1' | 'P2'
  keyless?: boolean
}

export const modelCategories: Array<{ id: ModelCategory; label: string; description: string }> = [
  { id: 'LLM', label: '大语言模型', description: 'A / O / G 三类协议' },
  { id: 'IMAGE', label: '图像生成', description: '接口与实现类适配' },
  { id: 'VIDEO', label: '视频生成', description: '接口与实现类适配' },
  { id: 'EMBEDDING', label: '向量模型', description: 'Embedding 接口适配' },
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
  {
    id: 'image-adapter',
    category: 'IMAGE',
    name: '图像生成 Adapter',
    shortCode: 'IMG',
    contract: 'ImageGenerationPort',
    implementation: 'ImageProviderAdapter',
    endpoint: '由实现类定义',
    defaultBaseUrl: '',
    description: '每个供应商实现独立 Adapter，统一返回图像文件与元数据。',
  },
  {
    id: 'video-adapter',
    category: 'VIDEO',
    name: '视频生成 Adapter',
    shortCode: 'VID',
    contract: 'VideoGenerationPort',
    implementation: 'VideoProviderAdapter',
    endpoint: '由实现类定义',
    defaultBaseUrl: '',
    description: '实现类负责异步任务提交、轮询、下载和失败状态映射。',
  },
  {
    id: 'embedding-adapter',
    category: 'EMBEDDING',
    name: '向量模型 Adapter',
    shortCode: 'VEC',
    contract: 'EmbeddingPort',
    implementation: 'EmbeddingProviderAdapter',
    endpoint: '由实现类定义',
    defaultBaseUrl: '',
    description: '实现类统一处理批量文本、维度校验，并向 Zvec 写入向量。',
  },
]

export const searchProviders: SearchProviderDefinition[] = [
  { code: 'ANYSEARCH', name: 'AnySearch', endpoint: 'https://api.anysearch.com', priority: 'P0' },
  { code: 'TAVILY', name: 'Tavily', endpoint: 'https://api.tavily.com', priority: 'P1' },
  { code: 'EXA', name: 'Exa', endpoint: 'https://api.exa.ai', priority: 'P1' },
  { code: 'QUERIT', name: 'Querit', endpoint: 'https://api.querit.ai', priority: 'P2' },
  { code: 'FIRECRAWL', name: 'Firecrawl', endpoint: 'https://api.firecrawl.dev', priority: 'P2' },
  { code: 'DOUBAO', name: '豆包搜索', endpoint: 'https://open.feedcoopapi.com', priority: 'P1' },
  { code: 'SEARXNG', name: '本地 SearXNG', endpoint: 'http://localhost:8180', priority: 'P1', keyless: true },
]
