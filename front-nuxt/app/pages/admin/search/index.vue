<template>
  <AdminLayout>
    <div class="search-admin-page">
      <t-card :bordered="false" :shadow="false" class="filter-card">
        <t-space :size="16" align="center" wrap>
          <t-input
            v-model="filters.keyword"
            placeholder="搜索渠道编码/名称/BaseURL"
            :style="{ width: '280px' }"
            clearable
            @enter="reload(1)"
          />
          <t-select
            v-model="filters.status"
            placeholder="状态筛选"
            :style="{ width: '160px' }"
            clearable
          >
            <t-option v-for="s in statusOptions" :key="s.value" :value="s.value" :label="s.label" />
          </t-select>
          <t-button theme="primary" variant="outline" @click="reload(1)">
            <template #icon><icon-search /></template>
            查询
          </t-button>
          <t-button theme="default" variant="text" @click="resetFilters">
            <template #icon><icon-refresh /></template>
            重置
          </t-button>
          <t-space-item style="flex:1" />
          <t-button theme="primary" @click="openCreate">
            <template #icon><icon-add /></template>
            新增搜索引擎
          </t-button>
          <t-input
            v-model="testKeyword"
            placeholder="输入测试关键词"
            clearable
            :style="{ width: '220px' }"
            @enter="batchTest"
          />
          <t-button theme="warning" variant="outline" :disabled="!selectedIds.length" @click="batchTest">
            <template #icon><icon-play-circle-stroke /></template>
            批量测试（{{ selectedIds.length }}）
          </t-button>
          <t-button theme="default" variant="outline" @click="reload(currentPage)">
            <template #icon><icon-reload /></template>
          </t-button>
        </t-space>
      </t-card>

      <t-card :bordered="false" :shadow="false" style="margin-top: 16px;">
        <t-alert
          theme="info"
          message="交叉验证说明：建议至少启用 ≥2 个搜索引擎，主引擎 + 至少 1 个辅助引擎（AnySearch 主 + Doubao 备 + Tavily 备）。"
          style="margin-bottom: 16px;"
        />
        <t-table
          :data="list"
          :loading="loading"
          :columns="columns"
          :row-key="row => row.id ?? ''"
          :select-on-row-click="false"
          @select-change="onSelect"
          :pagination="{
            current: currentPage,
            pageSize: pageSize,
            total: total,
            showJumper: true,
            showPageSize: true,
            pageSizeOptions: [10, 20, 50, 100],
            onChange: onPageChange,
          }"
          stripe
          size="medium"
          bordered
        >
          <template #col-status="{ row }">
            <t-tag v-if="row.status === 'ENABLED'" theme="success" variant="light-outline">已启用</t-tag>
            <t-tag v-else-if="row.status === 'DISABLED_MANUAL'" theme="warning" variant="light-outline">手动停用</t-tag>
            <t-tag v-else theme="danger" variant="light-outline">{{ row.status }}</t-tag>
          </template>
          <template #col-lastHealth="{ row }">
            <template v-if="!row.lastHealthResult">-</template>
            <t-tag
              :theme="healthTheme(row.lastHealthResult)"
              variant="light-outline"
            >
              {{ row.lastHealthResult }}
            </t-tag>
            <div v-if="row.lastHealthAt" class="subtle">{{ formatTime(row.lastHealthAt) }}</div>
          </template>
          <template #col-keys="{ row }">
            <t-tag theme="primary" variant="light-outline">启用 {{ row.enabledKeyCount }}</t-tag>
            <span class="subtle" style="margin-left: 6px;">总 {{ row.keyCount }}</span>
          </template>
          <template #col-operation="{ row }">
            <t-space :size="8">
              <t-link theme="primary" size="small" @click.stop="openEdit(row)">编辑</t-link>
              <t-link
                :theme="row.status === 'ENABLED' ? 'warning' : 'success'"
                size="small"
                @click.stop="toggleEngine(row, row.status !== 'ENABLED')"
              >
                {{ row.status === 'ENABLED' ? '停用' : '启用' }}
              </t-link>
              <t-link theme="primary" size="small" @click.stop="testEngine(row)">
                <template #prefix-icon><icon-play-circle-stroke /></template>
                单测
              </t-link>
              <t-link theme="danger" size="small" @click.stop="deleteEngine(row)">删除</t-link>
            </t-space>
          </template>
        </t-table>
      </t-card>

      <!-- 新增/编辑弹窗 -->
      <t-dialog
        v-model:visible="editVisible"
        :header="editForm.id ? '编辑搜索引擎' : '新增搜索引擎'"
        width="820px"
        :confirm-on-enter="false"
        :on-confirm="onSubmitEngine"
        :confirm-btn="{ loading: saving }"
      >
        <t-form
          ref="editFormRef"
          :data="editForm"
          :rules="engineRules"
          label-align="right"
          label-width="120px"
        >
          <t-form-item label="渠道编码" name="serviceCode">
            <t-input v-model="editForm.serviceCode" placeholder="如 ANYSEARCH / DOUBAO / TAVILY" :disabled="!!editForm.id" />
          </t-form-item>
          <t-form-item label="渠道名称" name="serviceName">
            <t-input v-model="editForm.serviceName" placeholder="如 AnySearch 搜索" />
          </t-form-item>
          <t-form-item label="协议" name="protocol">
            <t-select v-model="editForm.protocol" placeholder="选一个适配协议">
              <t-option v-for="p in protocolOptions" :key="p.value" :value="p.value" :label="`${p.value} — ${p.label}`" />
            </t-select>
          </t-form-item>
          <t-form-item label="API Key">
            <t-input
              v-model="editForm.apiKeyPlain"
              type="password"
              placeholder="AnySearch / Tavily / 豆包 API_KEY；留空不覆盖"
              show-visible
            />
            <div class="subtle key-hint">保存后由后端加密写入 t_model_key，页面不会回显明文。</div>
          </t-form-item>
          <t-row :gutter="16">
            <t-col :span="14">
              <t-form-item label="BaseURL" name="baseUrl">
                <t-input v-model="editForm.baseUrl" placeholder="https://api.anysearch.com/v1" />
              </t-form-item>
            </t-col>
            <t-col :span="10">
              <t-form-item label="状态" name="status">
                <t-radio-group v-model="editForm.status">
                  <t-radio value="ENABLED">启用</t-radio>
                  <t-radio value="DISABLED_MANUAL">停用</t-radio>
                </t-radio-group>
              </t-form-item>
            </t-col>
          </t-row>
          <t-row :gutter="16">
            <t-col :span="8">
              <t-form-item label="优先级" name="priority">
                <t-select v-model="editForm.priority">
                  <t-option value="P0" label="P0（主）" />
                  <t-option value="P1" label="P1（备）" />
                  <t-option value="P2" label="P2（补充）" />
                </t-select>
              </t-form-item>
            </t-col>
            <t-col :span="8">
              <t-form-item label="权重" name="weight">
                <t-input-number v-model="editForm.weight" :min="1" :max="10000" />
              </t-form-item>
            </t-col>
            <t-col :span="8">
              <t-form-item label="Key 策略" name="keyStrategy">
                <t-select v-model="editForm.keyStrategy">
                  <t-option value="POLLING" label="POLLING（轮询）" />
                  <t-option value="RANDOM" label="RANDOM（随机）" />
                </t-select>
              </t-form-item>
            </t-col>
          </t-row>
          <t-row :gutter="16">
            <t-col :span="8">
              <t-form-item label="超时(ms)" name="timeoutMs">
                <t-input-number v-model="editForm.timeoutMs" :min="1000" :max="600000" :step="1000" />
              </t-form-item>
            </t-col>
            <t-col :span="8">
              <t-form-item label="最大重试" name="maxRetries">
                <t-input-number v-model="editForm.maxRetries" :min="0" :max="10" />
              </t-form-item>
            </t-col>
            <t-col :span="8">
              <t-form-item label="自动禁用">
                <t-switch v-model="editForm.autoBan" size="large" />
                <span class="subtle" style="margin-left: 8px;">连续失败≥3自动禁用</span>
              </t-form-item>
            </t-col>
          </t-row>
          <t-row :gutter="16">
            <t-col :span="12">
              <t-form-item label="AccessKey">
                <t-input
                  v-model="editForm.ak"
                  type="password"
                  placeholder="留空=不覆盖当前值；Tavily 不需要可置空"
                  show-visible
                />
              </t-form-item>
            </t-col>
            <t-col :span="12">
              <t-form-item label="SecretKey">
                <t-input
                  v-model="editForm.sk"
                  type="password"
                  placeholder="留空=不覆盖当前值；Doubao V4 签名需填写"
                  show-visible
                />
              </t-form-item>
            </t-col>
          </t-row>
          <t-form-item label="备注">
            <t-textarea v-model="editForm._note" :maxlength="200" :autosize="{ minRows: 2, maxRows: 4 }" />
          </t-form-item>
        </t-form>
      </t-dialog>

      <!-- 单测结果弹窗 -->
      <t-dialog
        v-model:visible="testResultVisible"
        header="引擎测试结果"
        width="640px"
        :footer="false"
      >
        <template v-if="testResult">
          <t-descriptions :column="2" layout="horizontal" bordered size="medium" style="margin-top: 4px;">
            <t-descriptions-item label="引擎编码">{{ testResult.serviceCode || '-' }}</t-descriptions-item>
            <t-descriptions-item label="引擎名称">{{ testResult.serviceName || '-' }}</t-descriptions-item>
            <t-descriptions-item label="检测结果">
              <t-tag :theme="healthTheme(testResult.result)" variant="light-outline">{{ testResult.result || '-' }}</t-tag>
            </t-descriptions-item>
            <t-descriptions-item label="延迟(ms)">{{ testResult.latencyMs ?? '-' }}</t-descriptions-item>
            <t-descriptions-item label="测试关键词">{{ testResult.query || '-' }}</t-descriptions-item>
            <t-descriptions-item label="命中结果数">{{ testResult.resultCount ?? '-' }}</t-descriptions-item>
            <t-descriptions-item label="检测时间" :span="2">{{ formatTime(testResult.testedAt) }}</t-descriptions-item>
            <t-descriptions-item v-if="testResult.results?.length" label="完整结果" :span="2">
              <div class="test-results">
                <article v-for="item in testResult.results" :key="`${item.rank}-${item.url || item.title}`" class="test-result-item">
                  <div class="test-result-title">
                    <span class="test-result-rank">{{ item.rank }}.</span>
                    <a v-if="safeResultUrl(item.url)" :href="safeResultUrl(item.url)" target="_blank" rel="noopener noreferrer">{{ item.title || item.url }}</a>
                    <span v-else>{{ item.title || '无标题结果' }}</span>
                  </div>
                  <div class="test-result-meta">
                    {{ item.source || '未知来源' }}<span v-if="item.publishedAt"> · {{ item.publishedAt }}</span><span v-if="item.author"> · {{ item.author }}</span>
                  </div>
                  <div v-if="item.snippet" class="test-result-text">
                    <span class="test-result-label">摘要</span>
                    <div class="result-markdown" v-html="renderResultMarkdown(item.snippet)" />
                  </div>
                  <div v-if="item.fullContent && item.fullContent !== item.snippet" class="test-result-full">
                    <span class="test-result-label">正文</span>
                    <div class="result-markdown" v-html="renderResultMarkdown(item.fullContent)" />
                  </div>
                </article>
              </div>
            </t-descriptions-item>
            <t-descriptions-item label="提示信息" :span="2">
              <div style="white-space: pre-wrap; word-break: break-all;">{{ testResult.message || '-' }}</div>
            </t-descriptions-item>
          </t-descriptions>
        </template>
      </t-dialog>
    </div>
  </AdminLayout>
</template>

<script setup lang="ts">
import type { FormInstanceFunctions } from 'tdesign-vue-next'
import { MessagePlugin, DialogPlugin } from 'tdesign-vue-next'
import { marked, Renderer } from 'marked'
import AdminLayout from '~/components/admin/AdminLayout.vue'
import { useHttp } from '~/composables/useHttp'

definePageMeta({ name: 'admin-search-engines', path: '/admin/search' })

const { adminApi } = useHttp()

// --------- 类型（内联） ---------
interface EngineRow {
  id?: number
  serviceCode?: string
  serviceName?: string
  protocol?: string
  baseUrl?: string
  serviceGroup?: string
  priority?: string
  weight?: number
  timeoutMs?: number
  maxRetries?: number
  keyStrategy?: string
  autoBan?: boolean
  status?: string
  affinityTtl?: number
  keyCount?: number
  enabledKeyCount?: number
  lastHealthResult?: string
  lastHealthAt?: string
  failCount?: number
  createdAt?: string
  updatedAt?: string
}
interface PageResult<T> { list: T[]; total: number; pageNum: number; pageSize: number }
interface ChannelTestResult {
  serviceCode?: string; serviceName?: string; result?: string
  latencyMs?: number; testedAt?: string; message?: string
  query?: string; resultCount?: number; sampleTitles?: string[]
  results?: SearchTestResultItem[]
}
interface SearchTestResultItem {
  rank?: number; title?: string; url?: string; source?: string
  snippet?: string; fullContent?: string; publishedAt?: string
  author?: string; score?: number
}
interface ModelKeySummary {
  id?: number
  keyLabel?: string
  keyStatus?: string
}

// --------- 数据 ---------
const loading = ref(false)
const saving = ref(false)
const filters = reactive<{ keyword: string; status: string | undefined }>({
  keyword: '',
  status: undefined,
})
const list = ref<EngineRow[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(10)
const selectedIds = ref<(string | number)[]>([])
const testKeyword = ref('')

const statusOptions = [
  { value: 'ENABLED', label: '已启用' },
  { value: 'DISABLED_MANUAL', label: '手动停用' },
  { value: 'DISABLED_AUTO', label: '自动禁用' },
]
const protocolOptions = [
  { value: 'ANYSEARCH', label: 'AnySearch（通用适配）' },
  { value: 'DOUBAO', label: 'Doubao（豆包/火山）' },
  { value: 'TAVILY', label: 'Tavily（通用）' },
]

// --------- 列 ---------
import type { PrimaryTableCol } from 'tdesign-vue-next'
const columns: PrimaryTableCol<EngineRow>[] = [
  { colKey: 'row-select', type: 'multiple', width: 48 },
  { colKey: 'id', title: 'ID', width: 64 },
  { colKey: 'serviceCode', title: '编码', width: 110, ellipsis: true },
  { colKey: 'serviceName', title: '名称', width: 160, ellipsis: true },
  { colKey: 'protocol', title: '协议', width: 100 },
  { colKey: 'priority', title: '优先级', width: 90 },
  { colKey: 'weight', title: '权重', width: 72 },
  { colKey: 'keys', title: 'API Key', width: 140, cell: 'col-keys' },
  { colKey: 'status', title: '状态', width: 110, cell: 'col-status' },
  { colKey: 'lastHealth', title: '最近健康', width: 150, cell: 'col-lastHealth' },
  { colKey: 'failCount', title: '连续失败', width: 90 },
  { colKey: 'operation', title: '操作', width: 260, fixed: 'right', cell: 'col-operation' },
]

// --------- 列表加载 ---------
async function reload(page?: number) {
  if (typeof page === 'number') currentPage.value = page
  loading.value = true
  try {
    const data = await adminApi.get<PageResult<EngineRow>>('/search/engines', {
      pageNum: currentPage.value,
      pageSize: pageSize.value,
      keyword: filters.keyword || undefined,
      status: filters.status,
    })
    list.value = data?.list ?? []
    total.value = data?.total ?? data?.totalElements ?? data?.list?.length ?? 0
  } catch (e: unknown) {
    MessagePlugin.error(`加载失败：${(e as Error).message}`)
    list.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}
function onPageChange(info: { current: number; pageSize: number }) {
  currentPage.value = info.current
  pageSize.value = info.pageSize
  reload()
}
function resetFilters() {
  filters.keyword = ''
  filters.status = undefined
  reload(1)
}
function onSelect(rows: EngineRow[]) {
  selectedIds.value = rows.map(r => r.id!).filter(v => v != null)
}

// --------- 新增/编辑 ---------
const editVisible = ref(false)
const editFormRef = ref<FormInstanceFunctions>()
type EditableEngine = EngineRow & { apiKeyPlain?: string; ak?: string; sk?: string; _note?: string }
const defaultEditForm = (): EditableEngine => ({
  id: undefined,
  serviceCode: '',
  serviceName: '',
  protocol: 'ANYSEARCH',
  baseUrl: '',
  priority: 'P1',
  weight: 100,
  timeoutMs: 15000,
  maxRetries: 2,
  keyStrategy: 'POLLING',
  autoBan: true,
  status: 'ENABLED',
  apiKeyPlain: '',
  ak: '',
  sk: '',
  _note: '',
})
const editForm = reactive<EditableEngine>(defaultEditForm())

const engineRules = {
  serviceCode: [
    { required: true, message: '渠道编码必填', trigger: 'blur' },
    { pattern: /^[A-Z0-9_]{2,32}$/, message: '仅支持大写字母/数字/下划线，2-32位', trigger: 'blur' },
  ],
  serviceName: [{ required: true, message: '渠道名称必填', trigger: 'blur', max: 64 }],
  protocol: [{ required: true, message: '请选择协议', trigger: 'change' }],
  baseUrl: [
    { required: true, message: 'BaseURL 必填', trigger: 'blur' },
    { pattern: /^https?:\/\/.+/i, message: '必须以 http(s):// 开头', trigger: 'blur' },
  ],
  weight: [{ type: 'number', min: 1, max: 10000, message: '权重 1-10000', trigger: 'blur' }],
  timeoutMs: [{ type: 'number', min: 1000, message: '超时至少 1000ms', trigger: 'blur' }],
}

function openCreate() {
  Object.assign(editForm, defaultEditForm())
  editVisible.value = true
}
function openEdit(row: EngineRow) {
  Object.assign(editForm, defaultEditForm(), {
    ...row,
    apiKeyPlain: '',
    ak: '', // 密文不清回来，空值表示不覆盖
    sk: '',
    _note: '',
  })
  editVisible.value = true
}
async function onSubmitEngine() {
  const result = await editFormRef.value?.validate?.()
  if (result !== true) {
    MessagePlugin.warning('请先修正表单错误')
    return
  }
  saving.value = true
  try {
    const payload = { ...editForm, extraConfig: undefined }
    if (editForm._note && editForm._note.trim()) {
      payload.extraConfig = { _note: editForm._note.trim() }
    }
    const saved = await adminApi.post<EngineRow>('/search/engines', payload)
    const serviceId = saved?.id ?? editForm.id
    if (serviceId && editForm.apiKeyPlain?.trim()) {
      const keys = await adminApi.get<ModelKeySummary[]>(
        '/search/engines/' + serviceId + '/keys',
      )
      const currentKey = keys?.[0]
      await adminApi.post('/search/keys', {
        id: currentKey?.id,
        serviceId,
        keyLabel: currentKey?.keyLabel || 'primary',
        apiKeyPlain: editForm.apiKeyPlain.trim(),
        keyStatus: currentKey?.keyStatus || 'ENABLED',
      })
    }
    MessagePlugin.success(editForm.id ? '更新成功' : '新增成功')
    editVisible.value = false
    reload(currentPage.value)
  } catch (e: unknown) {
    MessagePlugin.error(`保存失败：${(e as Error).message}`)
  } finally {
    saving.value = false
  }
}

// --------- 启用/停用/删除 ---------
async function toggleEngine(row: EngineRow, enabled: boolean) {
  try {
    const op = enabled ? 'enable' : 'disable'
    await adminApi.post(`/search/engines/${row.id}/${op}`)
    MessagePlugin.success(enabled ? '已启用' : '已停用')
    reload(currentPage.value)
  } catch (e: unknown) {
    MessagePlugin.error(`切换失败：${(e as Error).message}`)
  }
}
async function deleteEngine(row: EngineRow) {
  const confirmDlg = DialogPlugin.confirm({
    header: '确认删除',
    body: `确认删除搜索引擎「${row.serviceCode} / ${row.serviceName}」及其全部 API Key？此操作不可恢复。`,
    confirmBtn: { theme: 'danger', content: '删除' },
    cancelBtn: { content: '取消' },
  })
  confirmDlg.then(async ({ e }) => {
    try {
      await adminApi.delete<string>(`/search/engines/${row.id}`)
      MessagePlugin.success('已删除')
      reload(currentPage.value)
    } catch (err: unknown) {
      MessagePlugin.error(`删除失败：${(err as Error).message}`)
    }
  }).catch(() => {})
}

// --------- 单测 ---------
const testResultVisible = ref(false)
const testResult = ref<ChannelTestResult | null>(null)
async function testEngine(row: EngineRow) {
  const query = testKeyword.value.trim()
  if (!query) {
    MessagePlugin.warning('请输入测试关键词')
    return
  }
  try {
    MessagePlugin.loading({ content: `正在测试 ${row.serviceCode}...`, duration: 0 })
    const r = await adminApi.post<ChannelTestResult>(
      `/search/engines/${row.id}/test?query=${encodeURIComponent(query)}`,
    )
    testResult.value = r
    testResultVisible.value = true
  } catch (e: unknown) {
    MessagePlugin.error(`测试失败：${(e as Error).message}`)
  } finally {
    MessagePlugin.closeAll()
    reload(currentPage.value)
  }
}
async function batchTest() {
  if (!selectedIds.value.length) return
  const query = testKeyword.value.trim()
  if (!query) {
    MessagePlugin.warning('请输入测试关键词')
    return
  }
  try {
    const r = await adminApi.post<{ taskId?: string; totalCount?: number; estimatedSeconds?: number }>(
      `/search/engines/test/batch?concurrency=${encodeURIComponent(3)}&query=${encodeURIComponent(query)}`,
      selectedIds.value as number[],
    )
    MessagePlugin.success(
      `批量测试已提交：taskId=${r?.taskId ?? 'unknown'}，共 ${r?.totalCount ?? selectedIds.value.length} 个引擎`
      + `，预计 ${r?.estimatedSeconds ?? 0}s 后可在「健康看板」查看进度`,
    )
  } catch (e: unknown) {
    MessagePlugin.error(`提交失败：${(e as Error).message}`)
  }
}

// --------- 辅助 ---------
function healthTheme(code?: string): 'success' | 'warning' | 'error' | 'default' {
  if (!code) return 'default'
  const up = code.toUpperCase()
  if (up.includes('SUCCESS') || up.includes('OK')) return 'success'
  if (up.includes('QUOTA') || up.includes('TIMEOUT') || up.includes('BAN')) return 'warning'
  if (up.includes('FAIL')) return 'error'
  return 'default'
}
function formatTime(raw?: string | number): string {
  if (!raw) return ''
  try {
    const d = new Date(raw)
    if (Number.isNaN(d.getTime())) return String(raw)
    const pad = (n: number) => n.toString().padStart(2, '0')
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
  } catch {
    return String(raw)
  }
}
function cleanResultText(raw?: string): string {
  if (!raw) return ''
  return raw
    .replace(/\\r\\n/g, '\n')
    .replace(/\\n/g, '\n')
    .replace(/<br\s*\/?>/gi, '\n')
    .replace(/<\/(p|div|li|h[1-6])>/gi, '\n')
    .replace(/<[^>]*>/g, '')
    .replace(/&nbsp;/gi, ' ')
    .replace(/&amp;/gi, '&')
    .replace(/&lt;/gi, '<')
    .replace(/&gt;/gi, '>')
    .replace(/&quot;/gi, '"')
    .replace(/&#39;/gi, "'")
    .replace(/[ \t]+/g, ' ')
    .replace(/\n{3,}/g, '\n\n')
    .trim()
}
const markdownRenderer = new Renderer()
markdownRenderer.html = () => ''
markdownRenderer.image = ({ text }) => escapeHtml(text)
markdownRenderer.link = function ({ href, title, tokens }) {
  const label = this.parser.parseInline(tokens)
  const safeHref = safeResultUrl(href)
  if (!safeHref) return label
  const titleAttr = title ? ` title="${escapeHtml(title)}"` : ''
  return `<a href="${escapeHtml(safeHref)}" target="_blank" rel="noopener noreferrer"${titleAttr}>${label}</a>`
}

function renderResultMarkdown(raw?: string): string {
  const source = cleanResultText(raw)
  if (!source) return ''
  return marked.parse(source, {
    renderer: markdownRenderer,
    gfm: true,
    breaks: true,
  }) as string
}

function safeResultUrl(raw?: string): string | null {
  if (!raw) return null
  try {
    const url = new URL(raw)
    return url.protocol === 'http:' || url.protocol === 'https:' ? url.toString() : null
  } catch {
    return null
  }
}

function escapeHtml(raw: string): string {
  return raw.replace(/[&<>"']/g, char => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;',
  })[char] ?? char)
}

// --------- 初始化 ---------
onMounted(() => reload(1))
</script>

<style scoped lang="css">
.search-admin-page .filter-card {
  padding: 16px 20px;
}
.subtle { color: var(--td-text-color-placeholder); font-size: 12px; }
.key-hint { margin-top: 4px; line-height: 1.5; }
.test-results {
  max-height: min(52vh, 520px);
  overflow-y: auto;
  padding-right: 8px;
}
.test-result-item {
  padding: 12px 0;
  border-bottom: 1px solid var(--td-border-level-1-color);
}
.test-result-item:first-child { padding-top: 0; }
.test-result-item:last-child { border-bottom: 0; }
.test-result-title { display: flex; gap: 6px; align-items: flex-start; font-weight: 600; line-height: 1.5; }
.test-result-title a { color: var(--td-brand-color); word-break: break-word; }
.test-result-rank { color: var(--td-text-color-placeholder); flex: 0 0 auto; }
.test-result-meta { margin-top: 4px; color: var(--td-text-color-placeholder); font-size: 12px; word-break: break-word; }
.test-result-text, .test-result-full { margin-top: 8px; white-space: pre-wrap; word-break: break-word; line-height: 1.65; }
.test-result-full { color: var(--td-text-color-secondary); }
.test-result-label { display: block; margin-bottom: 2px; color: var(--td-text-color-placeholder); font-size: 12px; }
.result-markdown :deep(p) { margin: 0 0 8px; }
.result-markdown :deep(p:last-child) { margin-bottom: 0; }
.result-markdown :deep(h1), .result-markdown :deep(h2), .result-markdown :deep(h3) { margin: 10px 0 6px; font-size: 14px; }
.result-markdown :deep(ul), .result-markdown :deep(ol) { margin: 6px 0; padding-left: 20px; }
.result-markdown :deep(blockquote) { margin: 8px 0; padding-left: 10px; border-left: 3px solid var(--td-brand-color); color: var(--td-text-color-secondary); }
.result-markdown :deep(pre) { overflow-x: auto; padding: 8px; background: var(--td-bg-color-secondarycontainer); border-radius: 4px; }
.result-markdown :deep(code) { font-family: var(--td-font-family-mono); }
.result-markdown :deep(a) { color: var(--td-brand-color); word-break: break-word; }
</style>
