export type AdenaSnapshot = {
  available: boolean
  connected: boolean
  address: string | null
  chainId: string | null
  networkName: string | null
  error?: string
}

type AdenaResult = {
  status?: string
  data?: Record<string, unknown>
  message?: string
}

type AdenaProvider = {
  GetAccount?: () => Promise<AdenaResult>
  GetNetwork?: () => Promise<AdenaResult>
}

declare global {
  interface Window {
    adena?: AdenaProvider
  }
}

function readString(data: Record<string, unknown> | undefined, keys: string[]): string | null {
  if (!data) return null
  for (const key of keys) {
    const value = data[key]
    if (typeof value === 'string' && value.trim()) return value.trim()
  }
  return null
}

/**
 * Read-only wallet inspection. This deliberately does not request signatures,
 * broadcast transactions, or access private keys.
 */
export async function inspectAdena(): Promise<AdenaSnapshot> {
  const provider = window.adena
  if (!provider) {
    return {
      available: false,
      connected: false,
      address: null,
      chainId: null,
      networkName: null,
      error: 'Adena extension was not detected in this browser.',
    }
  }
  if (!provider.GetAccount || !provider.GetNetwork) {
    return {
      available: true,
      connected: false,
      address: null,
      chainId: null,
      networkName: null,
      error: 'Adena provider is present but required read methods are unavailable.',
    }
  }

  try {
    const [accountResult, networkResult] = await Promise.all([
      provider.GetAccount(),
      provider.GetNetwork(),
    ])
    const account = accountResult?.status === 'success' ? accountResult.data : undefined
    const network = networkResult?.status === 'success' ? networkResult.data : undefined
    const address = readString(account, ['address', 'Address'])
    const chainId = readString(network, ['chainId', 'chain_id', 'ChainId'])
    const networkName = readString(network, ['name', 'network', 'Network', 'chainName'])
    return {
      available: true,
      connected: Boolean(address),
      address,
      chainId,
      networkName,
      error: accountResult?.status !== 'success'
        ? accountResult?.message || 'Adena did not return an account.'
        : networkResult?.status !== 'success'
          ? networkResult?.message || 'Adena did not return network details.'
          : undefined,
    }
  } catch (error) {
    return {
      available: true,
      connected: false,
      address: null,
      chainId: null,
      networkName: null,
      error: error instanceof Error ? error.message : 'Adena inspection failed.',
    }
  }
}
