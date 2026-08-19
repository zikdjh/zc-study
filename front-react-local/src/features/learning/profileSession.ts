export type ProfileDimension = 'goal' | 'foundation' | 'preference' | 'rhythm' | 'challenge'

export type ProfileMessage = {
  id: string
  role: 'assistant' | 'user'
  content: string
}

export type ProfileDraft = Record<ProfileDimension, string[]>

export type LearningProfileSession = {
  messages: ProfileMessage[]
  profile: ProfileDraft
  draft: string
}

export function createLearningProfileSession(profileName: string): LearningProfileSession {
  return {
    messages: [
      {
        id: 'profile-welcome',
        role: 'assistant',
        content: `这里是“${profileName}”的独立学习对话。我们可以像平常聊天一样聊聊最近在学什么、遇到了什么问题，或者想完成什么事情。我会随着对话逐渐更新这个画像；不需要按顺序回答问题，也没有必须填完的项目。`,
      },
    ],
    profile: {
      goal: [],
      foundation: [],
      preference: [],
      rhythm: [],
      challenge: [],
    },
    draft: '',
  }
}
