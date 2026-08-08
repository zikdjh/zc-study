// ============================================================
// useConfirm：二次确认弹窗（Key 删除 / 渠道禁用等高危操作）
// ============================================================
import { DialogPlugin, MessagePlugin } from 'tdesign-vue-next'

/**
 * 统一二次确认封装
 * 用于：Key 删除、渠道禁用/启用、ADMIN 降级等高危操作
 * 所有确认弹窗均需用户点击确认后才执行，避免误操作
 */
export function useConfirm() {
  /**
   * 通用确认弹窗
   * @param options.title 标题（必填）
   * @param options.content 提示内容（支持 HTML/字符串）
   * @param options.confirmBtn 确认按钮文案
   * @param options.cancelBtn 取消按钮文案
   * @param options.theme 主题 danger/warning/default
   * @param options.countdown 倒计时秒数（高危操作强制等待，0=不等待）
   */
  const confirm = async (options: {
    title: string
    content?: string
    confirmBtn?: string
    cancelBtn?: string
    theme?: 'danger' | 'warning' | 'default'
    countdown?: number
  }): Promise<boolean> => {
    const {
      title,
      content = '该操作不可撤销，请确认是否继续？',
      confirmBtn = '确认',
      cancelBtn = '取消',
      theme = 'warning',
      countdown = 0,
    } = options

    return new Promise((resolve) => {
      // 倒计时机制：高危操作前 N 秒禁用确认按钮
      let countdownLeft = countdown
      let confirmBtnText = countdown > 0 ? `${confirmBtn} (${countdownLeft}s)` : confirmBtn
      let confirmed = false

      const dialog = DialogPlugin.confirm({
        header: title,
        body: content,
        confirmBtn,
        cancelBtn,
        theme,
        onConfirm: () => {
          if (countdownLeft > 0) {
            // 倒计时未结束，忽略
            MessagePlugin.warning(`请等待 ${countdownLeft} 秒后再确认`)
            return false
          }
          confirmed = true
          resolve(true)
          return true
        },
        onClose: (ctx: { e: Event; trigger: string }) => {
          if (!confirmed) resolve(false)
        },
        onCancel: () => {
          resolve(false)
        },
      })

      // 倒计时更新按钮文案
      if (countdown > 0) {
        const timer = setInterval(() => {
          countdownLeft -= 1
          if (countdownLeft <= 0) {
            clearInterval(timer)
            dialog.update?.({ confirmBtn })
          } else {
            dialog.update?.({ confirmBtn: `${confirmBtn} (${countdownLeft}s)` })
          }
        }, 1000)
      }
    })
  }

  /**
   * 删除 Key 确认
   */
  const confirmDeleteKey = async (keyMasked: string): Promise<boolean> => {
    return confirm({
      title: '确认删除 API Key？',
      content: `即将删除 Key：<b style="color:#d54941">${keyMasked}</b><br/>删除后不可恢复，依赖此 Key 的请求会立即失效。`,
      confirmBtn: '确认删除',
      theme: 'danger',
      countdown: 3,
    })
  }

  /**
   * 禁用渠道确认（手动禁用）
   */
  const confirmBanChannel = async (channelName: string): Promise<boolean> => {
    return confirm({
      title: '确认禁用渠道？',
      content: `即将手动禁用渠道：<b>${channelName}</b><br/>禁用后，该渠道不再参与请求分发。`,
      confirmBtn: '确认禁用',
      theme: 'danger',
      countdown: 2,
    })
  }

  /**
   * ADMIN 降级确认（将用户角色从 ADMIN 降为 STUDENT）
   */
  const confirmDemoteAdmin = async (userName: string, userEmail: string): Promise<boolean> => {
    return confirm({
      title: '确认将管理员降级为学生？',
      content: `用户：<b>${userName}</b>（${userEmail}）<br/>降级后该用户将失去所有管理端权限，且<b>无法自行恢复</b>。`,
      confirmBtn: '确认降级',
      theme: 'danger',
      countdown: 5,
    })
  }

  /**
   * 批量测试确认（会消耗 API 配额）
   */
  const confirmBatchTest = async (count: number): Promise<boolean> => {
    return confirm({
      title: '确认启动批量测试？',
      content: `本次测试包含 <b>${count}</b> 个渠道，将依次执行 5 类测试，<br/>预计消耗一定的 API 配额，请确认是否继续。`,
      confirmBtn: '开始测试',
      theme: 'warning',
    })
  }

  return {
    confirm,
    confirmDeleteKey,
    confirmBanChannel,
    confirmDemoteAdmin,
    confirmBatchTest,
  }
}
