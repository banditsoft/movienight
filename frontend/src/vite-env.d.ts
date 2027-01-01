/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}

interface MovieNightAndroidBridge {
  onTokenChanged(token: string): void
  openAppSettings(): void
  isNotificationsEnabled(): boolean
  getServerUrl(): string
  saveDownloadedFile(filename: string, mimeType: string, base64Data: string): void
}

interface Window {
  MovieNightAndroid?: MovieNightAndroidBridge
}

declare module '*.vue' {
  import type { DefineComponent } from 'vue'
  const component: DefineComponent<{}, {}, any>
  export default component
}
