import type { ThemeId, ThemePreset } from './themeTypes'

const databaseName = 'agent-local-theme-assets'
const storeName = 'backgrounds'
const databaseVersion = 1

function openDatabase(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = window.indexedDB.open(databaseName, databaseVersion)
    request.onupgradeneeded = () => {
      const database = request.result
      if (!database.objectStoreNames.contains(storeName)) database.createObjectStore(storeName)
    }
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error ?? new Error('无法打开主题图片存储。'))
  })
}

function runTransaction<T>(
  mode: IDBTransactionMode,
  execute: (store: IDBObjectStore) => IDBRequest<T>,
): Promise<T> {
  return openDatabase().then((database) => new Promise<T>((resolve, reject) => {
    const transaction = database.transaction(storeName, mode)
    const request = execute(transaction.objectStore(storeName))
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error ?? new Error('主题图片存储操作失败。'))
    transaction.oncomplete = () => database.close()
    transaction.onerror = () => database.close()
  }))
}

export async function saveThemeBackground(themeId: ThemeId, file: File): Promise<void> {
  await runTransaction('readwrite', (store) => store.put(file, themeId))
}

export async function deleteThemeBackground(themeId: ThemeId): Promise<void> {
  await runTransaction('readwrite', (store) => store.delete(themeId))
}

export async function hydrateThemeBackground(theme: ThemePreset): Promise<ThemePreset> {
  const background = theme.background
  const imageKey = background?.imageKey
  if (!background || !imageKey || background.image) return theme

  try {
    const blob = await runTransaction<Blob | undefined>('readonly', (store) => store.get(imageKey))
    if (!blob) return theme
    return {
      ...theme,
      background: {
        ...background,
        image: URL.createObjectURL(blob),
      },
    }
  } catch {
    return theme
  }
}
