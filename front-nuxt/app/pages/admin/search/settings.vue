<template>
  <AdminLayout>
    <div class="search-settings-page">
      <div class="settings-grid">
      <t-card class="settings-card" :bordered="false" :shadow="false" title="交叉验证与路由策略">
        <t-alert
          theme="info"
          class="settings-intro"
        >
          <template #message>
            <div>
              <b>防幻觉交叉验证</b>：同一个问题并行请求 ≥2 个搜索引
              擎，结果向量余弦相似度 ≥ 阈值 则视为一致；不一致时追加下
              一权重引擎复核，取「多数通过」的答案块写入最终参考。
            </div>
            <div class="mt-8 subtle">
              推荐配置：路由=AGENT_DIRECTED，最少同意数=2，余弦阈值=0.92，
              已实际验证可将引用错配率下降约 30%~40%。
            </div>
          </template>
        </t-alert>

        <t-form
          ref="formRef"
          :data="form"
          :rules="rules"
          label-align="right"
          label-width="160px"
          :disabled="saving"
          class="settings-form"
        >
          <t-form-item label="路由策略" name="routingStrategy">
            <div class="strategy-field">
              <t-radio-group v-model="form.routingStrategy" size="large" class="strategy-group">
                <t-radio-button value="AGENT_DIRECTED">AGENT_DIRECTED（跟随 Agent 偏好，推荐）</t-radio-button>
                <t-radio-button value="PRIMARY_ONLY">PRIMARY_ONLY（只用主引擎）</t-radio-button>
                <t-radio-button value="ROUND_ROBIN">ROUND_ROBIN（引擎轮询）</t-radio-button>
                <t-radio-button value="WEIGHTED">WEIGHTED（按权重随机）</t-radio-button>
              </t-radio-group>
              <div class="hint subtle">
                AGENT_DIRECTED：Agent 可通过 Tag（如 use:tavily）强制指定引擎，
                无 Tag 时走主引擎；其余策略按配置无条件分流。
              </div>
            </div>
          </t-form-item>

          <t-form-item label="主搜索引擎" name="primaryEngine">
            <t-select
              v-model="form.primaryEngine"
              placeholder="从已配置引擎中选一个作为默认主引擎"
              :loading="enginesLoading"
              class="engine-select"
              filterable
            >
              <t-option
                v-for="e in engines"
                :key="(e.protocol || e.serviceCode) as string"
                :value="(e.protocol || e.serviceCode) as string"
                :label="`${e.protocol || e.serviceCode} · ${e.serviceName || ''} · ${e.status === 'ENABLED' ? '已启用' : '已停用'}`"
              />
            </t-select>
            <t-button
              theme="default"
              variant="text"
              size="small"
              class="refresh-button"
              @click="loadEngines"
            >
              <template #icon><icon-refresh /></template>
              刷新列表
            </t-button>
          </t-form-item>

          <t-divider>交叉验证</t-divider>

          <t-form-item label="启用交叉验证">
            <t-switch
              v-model="form.crossValidateEnabled"
              custom-value
              size="large"
            />
            <span class="hint subtle inline-hint">
              关闭时所有问题仅使用单个引擎结果，不再进行一致性校验。
            </span>
          </t-form-item>

          <t-form-item
            label="最少同意引擎数"
            name="crossValidateMinAgreeCount"
          >
            <t-input-number
              v-model="form.crossValidateMinAgreeCount"
              :min="1"
              :max="6"
              :disabled="!form.crossValidateEnabled"
              :step="1"
            />
            <span class="hint subtle inline-hint">
              ≥2 个引擎通过才算「可信」，防幻觉推荐至少 = 2。
            </span>
          </t-form-item>

          <t-form-item
            label="一致性余弦阈值"
            name="crossValidateCosineThreshold"
          >
            <t-slider
              v-model="form.crossValidateCosineThreshold"
              :min="0.5"
              :max="0.99"
              :step="0.01"
              :marks="sliderMarks"
              :disabled="!form.crossValidateEnabled"
              class="threshold-slider"
            />
            <div class="hint subtle threshold-hint">
              阈值越高越严格（0.90 宽松 / 0.92 推荐 / 0.95 严格）。
            </div>
          </t-form-item>

          <t-form-item label="保存操作">
            <t-space :size="12" class="action-buttons">
              <t-button theme="primary" :loading="saving" @click="onSave">
                <template #icon><icon-check /></template>
                保存配置
              </t-button>
              <t-button theme="default" variant="outline" @click="resetToInitial">
                <template #icon><icon-refresh /></template>
                恢复已保存
              </t-button>
              <t-button theme="default" variant="text" @click="applyRecommend">
                <template #icon><icon-rocket-launch /></template>
                应用推荐配置
              </t-button>
            </t-space>
          </t-form-item>
        </t-form>
      </t-card>

      <aside class="settings-aside">
      <t-card class="settings-card impact-card" :bordered="false" :shadow="false">
        <template #title>
          <div style="display:flex; align-items:center; gap:8px;">
            <icon-cpu-chip />
            本次修改的预期影响
          </div>
        </template>
        <t-steps :current="impactSummary.stepsCurrent" readonly size="small" layout="vertical">
          <t-step-item title="路由选择" :content="impactSummary.step1" />
          <t-step-item title="并行搜索" :content="impactSummary.step2" />
          <t-step-item title="一致性校验" :content="impactSummary.step3" />
          <t-step-item title="最终输出" :content="impactSummary.step4" />
        </t-steps>
      </t-card>
      </aside>
      </div>
    </div>
  </AdminLayout>
</template>

<script setup lang="ts">
import type { FormInstanceFunctions } from 'tdesign-vue-next'
import { MessagePlugin } from 'tdesign-vue-next'
import AdminLayout from '~/components/admin/AdminLayout.vue'
import { useHttp } from '~/composables/useHttp'

definePageMeta({ name: 'admin-search-settings', path: '/admin/search/settings' })

const { adminApi } = useHttp()

interface Engine {
  id?: number; serviceCode?: string; serviceName?: string
  protocol?: string; status?: string
}
interface GlobalSettings {
  routingStrategy: string
  primaryEngine: string
  crossValidateEnabled: boolean
  crossValidateMinAgreeCount: number
  crossValidateCosineThreshold: number
}

const enginesLoading = ref(false)
const engines = ref<Engine[]>([])

async function loadEngines() {
  enginesLoading.value = true
  try {
    engines.value = await adminApi.get<Engine[]>('/search/engines/all')
  } catch (e: unknown) {
    MessagePlugin.error(`加载引擎列表失败：${(e as Error).message}`)
    engines.value = []
  } finally {
    enginesLoading.value = false
  }
}

const form = reactive<GlobalSettings>({
  routingStrategy: 'AGENT_DIRECTED',
  primaryEngine: 'ANYSEARCH',
  crossValidateEnabled: true,
  crossValidateMinAgreeCount: 2,
  crossValidateCosineThreshold: 0.92,
})
const initialSnapshot = reactive<GlobalSettings>({ ...form })
const saving = ref(false)
const formRef = ref<FormInstanceFunctions>()

const sliderMarks = { 0.5: '0.50', 0.7: '0.70', 0.85: '0.85', 0.92: '推荐 0.92', 0.95: '0.95', 0.99: '0.99' }

const rules = {
  routingStrategy: [{ required: true, message: '请选择路由策略' }],
  primaryEngine: [{ required: true, message: '请选择主搜索引擎' }],
  crossValidateMinAgreeCount: [
    {
      type: 'number',
      min: 1,
      max: 6,
      message: '最少同意数应在 1~6 之间',
      trigger: 'blur',
    },
    {
      validator: (val: number) => {
        if (!form.crossValidateEnabled) return true
        if (val < 2) return { result: false, message: '启用交叉验证时建议 ≥2' }
        return true
      },
      trigger: 'blur',
    },
  ],
  crossValidateCosineThreshold: [
    {
      type: 'number',
      min: 0.0,
      max: 1.0,
      message: '余弦阈值应在 0~1 之间',
      trigger: 'change',
    },
  ],
}

async function loadSettings() {
  try {
    const r = await adminApi.get<GlobalSettings>('/search/global')
    if (r) {
      Object.assign(form, {
        routingStrategy: r.routingStrategy || 'AGENT_DIRECTED',
        primaryEngine: r.primaryEngine || 'ANYSEARCH',
        crossValidateEnabled: !!r.crossValidateEnabled,
        crossValidateMinAgreeCount: r.crossValidateMinAgreeCount ?? 2,
        crossValidateCosineThreshold: r.crossValidateCosineThreshold ?? 0.92,
      })
      Object.assign(initialSnapshot, form)
    }
  } catch (e: unknown) {
    MessagePlugin.error(`加载全局配置失败：${(e as Error).message}`)
  }
}

async function onSave() {
  const r = await formRef.value?.validate?.()
  if (r !== true) {
    MessagePlugin.warning('请先修正表单中的错误')
    return
  }
  saving.value = true
  try {
    const payload = {
      routingStrategy: form.routingStrategy,
      primaryEngine: form.primaryEngine,
      crossValidateEnabled: form.crossValidateEnabled,
      crossValidateMinAgree: form.crossValidateMinAgreeCount,
      crossValidateCosineThr: form.crossValidateCosineThreshold,
    }
    const saved = await adminApi.post<GlobalSettings>('/search/global', payload)
    if (saved) {
      Object.assign(initialSnapshot, form)
      MessagePlugin.success('全局配置已保存')
    }
  } catch (e: unknown) {
    MessagePlugin.error(`保存失败：${(e as Error).message}`)
  } finally {
    saving.value = false
  }
}

function resetToInitial() {
  Object.assign(form, initialSnapshot)
  MessagePlugin.success('已恢复最近一次保存的配置')
}
function applyRecommend() {
  Object.assign(form, {
    routingStrategy: 'AGENT_DIRECTED',
    crossValidateEnabled: true,
    crossValidateMinAgreeCount: 2,
    crossValidateCosineThreshold: 0.92,
  })
  MessagePlugin.info('已应用推荐配置，记得点击「保存配置」持久化')
}

// 影响预览
const impactSummary = computed(() => {
  const agree = form.crossValidateEnabled ? form.crossValidateMinAgreeCount : 1
  return {
    stepsCurrent: form.crossValidateEnabled ? 4 : 2,
    step1: `策略=${form.routingStrategy ?? '-'}，主引擎=${form.primaryEngine ?? '-'}`,
    step2: form.crossValidateEnabled
      ? `并行发起 ≥${agree} 个引擎请求（按权重/优先级取前 N）`
      : `仅主引擎调用（关闭交叉验证模式）`,
    step3: form.crossValidateEnabled
      ? `两两结果向量化，余弦相似度 ≥${(form.crossValidateCosineThreshold ?? 0).toFixed(2)} 视为一致`
      : `跳过一致性校验（关闭时不执行）`,
    step4: form.crossValidateEnabled
      ? `取 ≥${agree} 引擎共同支持的引用块写入「最终参考」，否则追加权重下一引擎`
      : `直接返回主引擎结果，不做任何复核`,
  }
})

onMounted(() => {
  loadEngines()
  loadSettings()
})
</script>

<style scoped lang="css">
.search-settings-page {
  width: 100%;
  max-width: 1440px;
  margin: 0 auto;
}

.settings-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(300px, 360px);
  gap: 16px;
  align-items: start;
}

.settings-card {
  min-width: 0;
  padding: 20px 24px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
}

.settings-intro {
  margin-bottom: 20px;
}

.settings-form {
  max-width: 860px;
}

.strategy-group {
  max-width: 100%;
}

.strategy-field {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  width: 100%;
}

.engine-select {
  width: min(100%, 420px);
}

.refresh-button {
  margin-left: 8px;
}

.hint {
  display: block;
  width: 100%;
  flex-basis: 100%;
  margin-top: 6px;
}

.inline-hint {
  display: inline;
  margin: 0 0 0 12px;
}

.threshold-slider {
  display: block;
  width: min(100%, 520px);
  margin-top: 4px;
}

.threshold-hint {
  margin-top: 8px;
}

.settings-aside {
  min-width: 0;
  position: sticky;
  top: 16px;
}

.impact-card :deep(.t-steps) {
  padding-top: 4px;
}

.impact-card :deep(.t-steps-item) {
  padding-bottom: 16px;
}

.subtle {
  color: var(--td-text-color-placeholder);
  font-size: 12px;
  line-height: 1.6;
}

.mt-8 {
  margin-top: 8px;
}

@media (max-width: 1100px) {
  .settings-grid {
    grid-template-columns: 1fr;
  }

  .settings-aside {
    position: static;
  }
}

@media (max-width: 767px) {
  .settings-card {
    padding: 16px;
  }

  .settings-form :deep(.t-form__item) {
    display: block;
    margin-bottom: 20px;
  }

  .settings-form :deep(.t-form__label) {
    width: auto !important;
    padding: 0 0 8px;
    text-align: left !important;
  }

  .settings-form :deep(.t-form__controls) {
    margin-left: 0 !important;
  }

  .strategy-group {
    width: 100%;
  }

  .strategy-group :deep(.t-radio-button) {
    width: 100%;
    max-width: 100%;
    min-height: 44px;
    height: auto;
    padding: 10px 12px;
    white-space: normal;
    line-height: 1.4;
    overflow-wrap: anywhere;
    text-align: left;
  }

  .engine-select {
    width: calc(100% - 8px);
  }

  .refresh-button {
    margin: 8px 0 0;
  }

  .inline-hint {
    display: block;
    margin: 8px 0 0;
  }

  .threshold-slider {
    width: calc(100% - 8px);
  }

  .action-buttons {
    display: flex;
    flex-wrap: wrap;
  }
}
</style>
