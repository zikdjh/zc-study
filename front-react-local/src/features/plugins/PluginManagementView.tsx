import { useCallback, useEffect, useRef, useState } from 'react'
import { Button, Card, MessagePlugin, Tag } from 'tdesign-react'
import { CheckCircleIcon, DeleteIcon, ExtensionIcon, UploadIcon } from 'tdesign-icons-react'
import { deletePlugin, getPluginConfigSchema, listPluginSkills, listPlugins, listSkillRuns, setPluginStatus, uploadPluginPackage, type LocalPlugin, type PluginSkill, type SkillRun } from '../../api/pluginApi'
import './plugins.css'

export function PluginManagementView() {
  const [plugins, setPlugins] = useState<LocalPlugin[]>([])
  const [selected, setSelected] = useState<LocalPlugin | null>(null)
  const [skills, setSkills] = useState<PluginSkill[]>([])
  const [runs, setRuns] = useState<SkillRun[]>([])
  const [configSchema, setConfigSchema] = useState<Record<string, unknown> | null>(null)
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const fileRef = useRef<HTMLInputElement>(null)

  const refresh = useCallback(async () => {
    setLoading(true)
    try {
      const [items, runItems] = await Promise.all([listPlugins(), listSkillRuns()])
      setPlugins(items)
      setRuns(runItems)
    } catch {
      MessagePlugin.error('插件列表加载失败')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { void refresh() }, [refresh])

  async function openDetails(plugin: LocalPlugin) {
    setSelected(plugin)
    try {
      const [pluginSkills, schema] = await Promise.all([listPluginSkills(plugin.id), getPluginConfigSchema(plugin.id)])
      setSkills(pluginSkills)
      setConfigSchema(Object.keys(schema).length ? schema : null)
    } catch {
      MessagePlugin.error('Skill 详情加载失败')
      setSkills([])
      setConfigSchema(null)
    }
  }

  async function toggle(plugin: LocalPlugin) {
    try {
      const updated = await setPluginStatus(plugin.id, plugin.status !== 'ENABLED')
      setPlugins((items) => items.map((item) => item.id === updated.id ? updated : item))
      if (selected?.id === updated.id) setSelected(updated)
      MessagePlugin.success(updated.status === 'ENABLED' ? '插件已启用' : '插件已禁用')
    } catch {
      MessagePlugin.error('插件状态保存失败')
    }
  }

  async function remove(plugin: LocalPlugin) {
    if (!window.confirm(`确定卸载“${plugin.name}”吗？已有运行审计会保留。`)) return
    try {
      await deletePlugin(plugin.id)
      setPlugins((items) => items.filter((item) => item.id !== plugin.id))
      if (selected?.id === plugin.id) setSelected(null)
      if (selected?.id === plugin.id) setConfigSchema(null)
      MessagePlugin.success('插件已卸载')
    } catch {
      MessagePlugin.error('插件卸载失败')
    }
  }

  async function importPackage(file: File | undefined) {
    if (!file) return
    setUploading(true)
    try {
      const installed = await uploadPluginPackage(file)
      setPlugins((items) => [...items.filter((item) => item.id !== installed.id), installed])
      MessagePlugin.success('插件包已导入，当前默认禁用')
    } catch {
      MessagePlugin.error('插件包导入失败，请检查 ZIP 与 plugin.json')
    } finally {
      setUploading(false)
      if (fileRef.current) fileRef.current.value = ''
    }
  }

  return (
    <section className="plugin-management-view">
      <div className="page-intro compact-intro">
        <div>
          <span className="eyebrow">EXTENSIONS</span>
          <h1>插件与 Skill</h1>
          <p>管理本地 manifest-only 插件。导入包会先校验并默认禁用，不执行包内代码。</p>
        </div>
        <div>
          <input ref={fileRef} type="file" accept=".zip" hidden onChange={(event) => void importPackage(event.target.files?.[0])} />
          <Button theme="primary" icon={<UploadIcon />} loading={uploading} onClick={() => fileRef.current?.click()}>导入 ZIP</Button>
        </div>
      </div>

      <div className="plugin-layout">
        <Card className="panel-card plugin-list-card" bordered={false}>
          <div className="panel-heading compact"><div><span className="eyebrow">LOCAL REGISTRY</span><h2>已安装插件</h2></div><span className="plugin-count">{plugins.length} 个</span></div>
          {loading ? <div className="plugin-empty">正在加载插件...</div> : plugins.length === 0 ? <div className="plugin-empty">暂无插件，导入 ZIP 开始使用。</div> : (
            <div className="plugin-list">
              {plugins.map((plugin) => (
                <button type="button" className={`plugin-row ${selected?.id === plugin.id ? 'is-selected' : ''}`} key={plugin.id} onClick={() => void openDetails(plugin)}>
                  <span className="plugin-row-icon"><ExtensionIcon /></span>
                  <span className="plugin-row-copy"><strong>{plugin.name}</strong><small>{plugin.id} · v{plugin.version}</small></span>
                  <Tag theme={plugin.status === 'ENABLED' ? 'success' : 'default'} variant="light">{plugin.status === 'ENABLED' ? '已启用' : '已禁用'}</Tag>
                </button>
              ))}
            </div>
          )}
        </Card>

        <Card className="panel-card plugin-detail-card" bordered={false}>
          {selected ? <>
            <div className="panel-heading compact"><div><span className="eyebrow">PLUGIN DETAIL</span><h2>{selected.name}</h2><p className="plugin-detail-id">{selected.id} · v{selected.version}</p></div><div className="plugin-detail-actions"><Button variant="outline" onClick={() => void toggle(selected)}>{selected.status === 'ENABLED' ? '禁用' : '启用'}</Button><Button shape="square" variant="text" theme="danger" icon={<DeleteIcon />} aria-label="卸载插件" onClick={() => void remove(selected)} /></div></div>
            <div className="plugin-detail-meta"><span>入口 <code>{selected.entrypoint}</code></span><span>权限 {Object.keys(selected.permissions ?? {}).filter((key) => selected.permissions[key]).join('、') || '无'}</span></div>
            <div className="plugin-skill-heading"><strong>Skills</strong><span>{skills.length} 个</span></div>
            <div className="plugin-skill-list">{skills.map((skill) => <div className="plugin-skill-row" key={skill.id}><CheckCircleIcon /><div><strong>{skill.name}</strong><small>{skill.description || '未提供描述'}</small><code>{skill.tools.length ? skill.tools.join(' · ') : '无工具'}</code></div></div>)}</div>
            {configSchema && <div className="plugin-schema-section"><div className="plugin-audit-heading"><strong>配置 Schema</strong><span>只读预览</span></div><pre>{JSON.stringify(configSchema, null, 2)}</pre></div>}
            <div className="plugin-audit-heading"><strong>最近运行</strong><span>{runs.filter((run) => run.pluginId === selected.id).length} 条</span></div>
            <div className="plugin-audit-list">{runs.filter((run) => run.pluginId === selected.id).slice(0, 8).map((run) => <div className="plugin-audit-row" key={run.id}><Tag theme={run.status === 'COMPLETED' ? 'success' : run.status === 'FAILED' || run.status === 'REJECTED' ? 'danger' : 'warning'} variant="light">{run.status}</Tag><span>{run.skillId}</span><small>{run.errorMessage || (run.toolCalls.length ? `${run.toolCalls.length} 次工具调用` : '无工具调用')}</small><code>{run.id.slice(0, 8)}</code></div>)}</div>
          </> : <div className="plugin-detail-placeholder"><ExtensionIcon /><strong>选择一个插件查看详情</strong><span>可在这里启用、禁用或卸载插件。</span></div>}
        </Card>
      </div>
    </section>
  )
}
