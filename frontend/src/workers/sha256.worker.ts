/// <reference lib="webworker" />
type RequestMessage = { id: string; text: string }
self.onmessage = async (event: MessageEvent<RequestMessage>) => {
  const { id, text } = event.data
  try {
    const bytes = new TextEncoder().encode(text)
    const digest = await crypto.subtle.digest('SHA-256', bytes)
    const hash = Array.from(new Uint8Array(digest), value => value.toString(16).padStart(2, '0')).join('')
    self.postMessage({ id, hash })
  } catch (error) {
    self.postMessage({ id, error: error instanceof Error ? error.message : 'SHA-256 failed' })
  }
}
export {}
