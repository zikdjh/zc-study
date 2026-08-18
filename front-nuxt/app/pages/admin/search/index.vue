<template>
  <AdminLayout>
    <div class="search-admin-page">
      <header class="page-header">
        <div>
          <h1>网络搜索配置</h1>
          <p>固定供应商目录 · API Key 可按供应商配置多条并独立启停</p>
        </div>
        <div class="test-toolbar">
          <t-input v-model="testKeyword" placeholder="输入关键词测试真实搜索结果" clearable @enter="testAllEnabled" />
          <t-button theme="primary" :loading="testingAll" :disabled="!testKeyword.trim()" @click="testAllEnabled">
            <template #icon><icon-play-circle-stroke /></template>
            测试已启用供应商
          </t-button>
          <t-button variant="outline" :loading="loading" @click="loadProviders">
            <template #icon><icon-refresh /></template>
            刷新
          </t-button>
        </div>
      </header>

      <t-alert theme="info" class="catalog-note">
        供应商端点和协议由系统固定管理。API Key 只在提交时发送，后端加密保存；页面只显示脱敏值。
      </t-alert>

      <section class="provider-grid">
        <article v-for="provider in providers" :key="provider.id" class="provider-card">
          <div class="provider-card__header">
            <div>
              <h2>{{ provider.serviceName }}</h2>
              <span class="provider-code">{{ provider.protocol }}</span>
            </div>
            <t-switch :value="provider.status === 'ENABLED'" :loading="provider.busy" @change="toggleProvider(provider, $event)" />
          </div>
          <div class="provider-meta">
            <span>优先级 {{ provider.priority }}</span>
            <span>权重 {{ provider.weight }}</span>
            <t-tag :theme="healthTheme(provider.lastHealthResult)" variant="light-outline">{{ provider.lastHealthResult || '未测试' }}</t-tag>
          </div>

          <div class="key-section">
            <div v-if="provider.protocol !== 'SEARXNG'" class="section-title">
              <strong>API Key</strong>
              <span class="subtle">{{ provider.keys.length }} 条 · {{ enabledKeyCount(provider) }} 条启用</span>
              <t-button size="small" variant="outline" @click="openAddKey(provider)">
                <template #icon><icon-add /></template>
                添加 Key
              </t-button>
            </div>
            <div v-if="provider.protocol === 'SEARXNG'" class="keyless-note">本地服务，无需 API Key</div>
            <div v-else-if="provider.keys.length" class="key-list">
              <div v-for="key in provider.keys" :key="key.id" class="key-row">
                <div class="key-info">
                  <span class="key-label">{{ key.keyLabel || '未命名 Key' }}</span>
                  <code>{{ key.apiKeyMasked || '••••••••' }}</code>
                  <span v-if="key.failCount" class="subtle">失败 {{ key.failCount }} 次</span>
                </div>
                <div class="key-actions">
                  <t-switch size="small" :value="key.keyStatus === 'ENABLED'" :loading="key.busy" @change="toggleKey(provider, key, $event)" />
                  <t-button size="small" variant="text" theme="danger" :disabled="key.busy" @click="removeKey(provider, key)">
                    <template #icon><icon-delete /></template>
                  </t-button>
                </div>
              </div>
            </div>
            <div v-else class="empty-keys">尚未配置 API Key</div>
          </div>

          <div class="provider-actions">
            <t-button variant="outline" size="small" :loading="provider.testing" :disabled="!testKeyword.trim()" @click="testProvider(provider)">
              <template #icon><icon-play-circle-stroke /></template>
              测试此供应商
            </t-button>
            <span v-if="provider.lastHealthAt" class="subtle">{{ formatTime(provider.lastHealthAt) }}</span>
          </div>
        </article>
      </section>

      <t-dialog v-model:visible="addKeyVisible" header="添加 API Key" width="460px" :confirm-btn="{ loading: savingKey }" :on-confirm="saveKey">
        <t-form :data="keyForm" :rules="keyRules" ref="keyFormRef" label-align="top">
          <t-form-item label="供应商">
            <t-input :value="activeProvider?.serviceName || ''" disabled />
          </t-form-item>
          <t-form-item label="Key 名称" name="keyLabel">
            <t-input v-model="keyForm.keyLabel" placeholder="例如：生产主 Key" maxlength="64" />
          </t-form-item>
          <t-form-item label="API Key" name="apiKeyPlain">
            <t-input v-model="keyForm.apiKeyPlain" type="password" show-visible placeholder="粘贴 API Key" />
          </t-form-item>
        </t-form>
      </t-dialog>

      <t-dialog v-model:visible="testResultVisible" header="搜索测试结果" width="min(900px, 94vw)" :footer="false">
        <template v-if="testResult">
          <t-descriptions :column="2" bordered>
            <t-descriptions-item label="供应商">{{ testResult.serviceName || testResult.serviceCode }}</t-descriptions-item>
            <t-descriptions-item label="状态"><t-tag :theme="healthTheme(testResult.result)">{{ testResult.result }}</t-tag></t-descriptions-item>
            <t-descriptions-item label="关键词">{{ testResult.query }}</t-descriptions-item>
            <t-descriptions-item label="结果数 / 延迟">{{ testResult.resultCount ?? 0 }} / {{ testResult.latencyMs ?? '-' }} ms</t-descriptions-item>
          </t-descriptions>
          <div v-if="testResult.results?.length" class="test-results">
            <article v-for="item in testResult.results" :key="`${item.rank}-${item.url || item.title}`" class="result-item">
              <div class="result-title">
                <span>{{ item.rank }}.</span>
                <a v-if="safeResultUrl(item.url)" :href="safeResultUrl(item.url)" target="_blank" rel="noopener noreferrer">{{ item.title || item.url }}</a>
                <span v-else>{{ item.title || '无标题结果' }}</span>
              </div>
              <div class="result-meta">{{ item.source || '未知来源' }}<span v-if="item.publishedAt"> · {{ item.publishedAt }}</span></div>
              <div v-if="item.snippet" class="result-markdown" v-html="renderMarkdown(item.snippet)" />
              <details v-if="item.fullContent && item.fullContent !== item.snippet"><summary>展开正文</summary><div class="result-markdown" v-html="renderMarkdown(item.fullContent)" /></details>
            </article>
          </div>
          <t-alert v-else :theme="testResult.result === 'SUCCESS' ? 'success' : 'error'" :message="testResult.message || '没有返回结果'" />
        </template>
      </t-dialog>
    </div>
  </AdminLayout>
</template>

<script setup lang="ts">
import { marked, Renderer } from 'marked'
import { DialogPlugin, MessagePlugin } from 'tdesign-vue-next'
import type { FormInstanceFunctions } from 'tdesign-vue-next'
import AdminLayout from '~/components/admin/AdminLayout.vue'
import { useHttp } from '~/composables/useHttp'

definePageMeta({ name: 'admin-search-engines', path: '/admin/search' })
const { adminApi } = useHttp()

interface KeyRow { id: number; serviceId: number; keyLabel?: string; apiKeyMasked?: string; keyStatus?: string; failCount?: number; busy?: boolean }
interface Provider { id: number; serviceName: string; protocol: string; priority?: string; weight?: number; status?: string; lastHealthResult?: string; lastHealthAt?: string; keys: KeyRow[]; busy?: boolean; testing?: boolean }
interface TestItem { rank?: number; title?: string; url?: string; source?: string; snippet?: string; fullContent?: string; publishedAt?: string }
interface TestResult { serviceCode?: string; serviceName?: string; result?: string; latencyMs?: number; message?: string; query?: string; resultCount?: number; results?: TestItem[] }

const providers = ref<Provider[]>([])
const loading = ref(false)
const testingAll = ref(false)
const testKeyword = ref('')
const addKeyVisible = ref(false)
const savingKey = ref(false)
const activeProvider = ref<Provider | null>(null)
const keyFormRef = ref<FormInstanceFunctions>()
const keyForm = reactive({ keyLabel: '', apiKeyPlain: '' })
const keyRules = { apiKeyPlain: [{ required: true, message: 'API Key 不能为空', trigger: 'blur' }] }
const testResultVisible = ref(false)
const testResult = ref<TestResult | null>(null)

async function loadProviders() {
  loading.value = true
  try {
    const rows = await adminApi.get<any[]>('/search/engines/all')
    providers.value = await Promise.all((rows || []).map(async (row) => ({
      ...row, keys: await loadKeys(row.id), busy: false, testing: false,
    })))
  } catch (error: unknown) {
    MessagePlugin.error(`加载供应商失败：${(error as Error).message}`)
  } finally { loading.value = false }
}
async function loadKeys(serviceId: number): Promise<KeyRow[]> {
  return (await adminApi.get<KeyRow[]>(`/search/engines/${serviceId}/keys`)) || []
}
function enabledKeyCount(provider: Provider) { return provider.keys.filter(key => key.keyStatus === 'ENABLED').length }
async function toggleProvider(provider: Provider, enabled: boolean) {
  provider.busy = true
  try { await adminApi.post(`/search/engines/${provider.id}/${enabled ? 'enable' : 'disable'}`); provider.status = enabled ? 'ENABLED' : 'DISABLED_MANUAL' }
  catch (error: unknown) { MessagePlugin.error(`更新供应商状态失败：${(error as Error).message}`) }
  finally { provider.busy = false }
}
function openAddKey(provider: Provider) { activeProvider.value = provider; keyForm.keyLabel = ''; keyForm.apiKeyPlain = ''; addKeyVisible.value = true }
async function saveKey() {
  const valid = await keyFormRef.value?.validate?.()
  if (valid !== true || !activeProvider.value) return
  savingKey.value = true
  try {
    await adminApi.post('/search/keys', { serviceId: activeProvider.value.id, keyLabel: keyForm.keyLabel.trim() || 'API Key', apiKeyPlain: keyForm.apiKeyPlain.trim(), keyStatus: 'ENABLED' })
    activeProvider.value.keys = await loadKeys(activeProvider.value.id); addKeyVisible.value = false; MessagePlugin.success('API Key 已添加')
  } catch (error: unknown) { MessagePlugin.error(`保存 API Key 失败：${(error as Error).message}`) }
  finally { savingKey.value = false }
}
async function toggleKey(provider: Provider, key: KeyRow, enabled: boolean) {
  key.busy = true
  try { await adminApi.post(`/search/keys/${key.id}/${enabled ? 'enable' : 'disable'}`); key.keyStatus = enabled ? 'ENABLED' : 'DISABLED_MANUAL' }
  catch (error: unknown) { MessagePlugin.error(`更新 API Key 失败：${(error as Error).message}`) }
  finally { key.busy = false }
}
function removeKey(provider: Provider, key: KeyRow) {
  const dialog = DialogPlugin.confirm({ header: '删除 API Key', body: `确认删除「${key.keyLabel || '未命名 Key'}」？`, confirmBtn: { theme: 'danger', content: '删除' } })
  dialog.then(async () => { try { await adminApi.delete(`/search/keys/${key.id}`); provider.keys = await loadKeys(provider.id); MessagePlugin.success('API Key 已删除') } catch (error: unknown) { MessagePlugin.error(`删除 API Key 失败：${(error as Error).message}`) } }).catch(() => {})
}
async function testProvider(provider: Provider) {
  const query = testKeyword.value.trim(); if (!query) return MessagePlugin.warning('请输入测试关键词')
  provider.testing = true
  try { testResult.value = await adminApi.post<TestResult>(`/search/engines/${provider.id}/test?query=${encodeURIComponent(query)}`); testResultVisible.value = true }
  catch (error: unknown) { MessagePlugin.error(`搜索测试失败：${(error as Error).message}`) }
  finally { provider.testing = false; await loadProviders() }
}
async function testAllEnabled() {
  const enabled = providers.value.filter(provider => provider.status === 'ENABLED'); if (!enabled.length) return MessagePlugin.warning('没有已启用的供应商')
  testingAll.value = true
  try { for (const provider of enabled) await testProvider(provider) } finally { testingAll.value = false }
}
function healthTheme(code?: string): 'success' | 'warning' | 'error' | 'default' { const value = (code || '').toUpperCase(); if (value.includes('SUCCESS')) return 'success'; if (value.includes('TIMEOUT') || value.includes('QUOTA')) return 'warning'; if (value.includes('FAIL')) return 'error'; return 'default' }
function formatTime(value?: string) { return value ? new Date(value).toLocaleString() : '' }
function safeResultUrl(raw?: string) { try { const url = new URL(raw || ''); return ['http:', 'https:'].includes(url.protocol) ? url.toString() : null } catch { return null } }
const renderer = new Renderer(); renderer.html = () => ''; renderer.image = ({ text }) => escapeHtml(text)
function renderMarkdown(raw?: string) { return raw ? marked.parse(raw.replace(/<[^>]*>/g, ''), { renderer, gfm: true, breaks: true }) as string : '' }
function escapeHtml(raw: string) { return raw.replace(/[&<>"']/g, char => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[char] || char)) }
onMounted(loadProviders)
</script>

<style scoped>
.search-admin-page { width: 100%; max-width: 1500px; margin: 0 auto; }
.page-header { display: flex; gap: 20px; align-items: flex-end; justify-content: space-between; margin-bottom: 16px; }
h1 { margin: 0; font-size: 24px; color: var(--td-text-color-primary); }
.page-header p { margin: 6px 0 0; color: var(--td-text-color-secondary); font-size: 13px; }
.test-toolbar { display: flex; gap: 10px; align-items: center; }
.test-toolbar :deep(.t-input) { width: min(360px, 32vw); }
.catalog-note { margin-bottom: 16px; }
.provider-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
.provider-card { min-width: 0; padding: 18px; border: 1px solid var(--td-border-level-1-color); border-radius: 8px; background: var(--td-bg-color-container); }
.provider-card__header, .section-title, .provider-meta, .provider-actions, .key-row { display: flex; align-items: center; }
.provider-card__header { justify-content: space-between; gap: 12px; }
.provider-card h2 { margin: 0; font-size: 18px; }
.provider-code { display: inline-block; margin-top: 4px; color: var(--td-text-color-placeholder); font: 12px var(--td-font-family-mono); }
.provider-meta { gap: 10px; flex-wrap: wrap; margin: 14px 0; color: var(--td-text-color-secondary); font-size: 12px; }
.key-section { border-top: 1px solid var(--td-border-level-1-color); padding-top: 14px; }
.section-title { justify-content: space-between; gap: 8px; margin-bottom: 10px; }
.section-title strong { margin-right: auto; }
.key-list { display: grid; gap: 8px; }
.key-row { justify-content: space-between; gap: 10px; padding: 9px 10px; border: 1px solid var(--td-border-level-1-color); border-radius: 4px; }
.key-info { min-width: 0; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.key-label { font-weight: 600; }
code { max-width: 150px; overflow: hidden; text-overflow: ellipsis; color: var(--td-text-color-secondary); }
.key-actions { display: flex; align-items: center; gap: 5px; flex: 0 0 auto; }
.empty-keys { padding: 18px 0; text-align: center; color: var(--td-text-color-placeholder); font-size: 13px; }
.keyless-note { padding: 18px 0; color: var(--td-text-color-secondary); font-size: 13px; }
.provider-actions { justify-content: space-between; margin-top: 16px; }
.subtle { color: var(--td-text-color-placeholder); font-size: 12px; }
.test-results { max-height: 62vh; overflow: auto; margin-top: 16px; }
.result-item { padding: 14px 0; border-bottom: 1px solid var(--td-border-level-1-color); }
.result-title { display: flex; gap: 8px; font-weight: 600; line-height: 1.5; }
.result-title a { color: var(--td-brand-color); word-break: break-word; }
.result-meta { margin: 5px 0 8px; color: var(--td-text-color-placeholder); font-size: 12px; }
.result-markdown { line-height: 1.65; word-break: break-word; }
.result-markdown :deep(p) { margin: 0 0 8px; }
.result-markdown :deep(pre) { overflow: auto; padding: 8px; background: var(--td-bg-color-secondarycontainer); }
details summary { cursor: pointer; margin: 8px 0; color: var(--td-brand-color); font-size: 12px; }
@media (max-width: 1100px) { .provider-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } .page-header { align-items: stretch; flex-direction: column; } .test-toolbar :deep(.t-input) { width: 100%; } }
@media (max-width: 680px) { .provider-grid { grid-template-columns: 1fr; } .test-toolbar { flex-wrap: wrap; } .test-toolbar > * { flex: 1 1 100%; } .test-toolbar :deep(.t-input) { width: 100%; } .provider-card { padding: 14px; } }
</style>
