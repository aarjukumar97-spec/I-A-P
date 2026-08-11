import type { Annotation, AnnotationInput, ImageDetail, ImageSummary } from './types'

const API_ROOT = import.meta.env.VITE_API_URL ?? ''

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_ROOT}${path}`, options)
  if (!response.ok) {
    let message = `Request failed (${response.status})`
    try {
      const error = (await response.json()) as { detail?: string }
      message = error.detail ?? message
    } catch {
      // Preserve the useful HTTP fallback when the response is not JSON.
    }
    throw new Error(message)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export const api = {
  listImages: () => request<ImageSummary[]>('/api/images'),
  getImage: (id: string) => request<ImageDetail>(`/api/images/${id}`),
  uploadImage: (file: File) => {
    const body = new FormData()
    body.append('file', file)
    return request<ImageSummary>('/api/images', { method: 'POST', body })
  },
  deleteImage: (id: string) => request<void>(`/api/images/${id}`, { method: 'DELETE' }),
  createAnnotation: (annotation: AnnotationInput) =>
    request<Annotation>('/api/annotations', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(annotation),
    }),
  deleteAnnotation: (id: string) =>
    request<void>(`/api/annotations/${id}`, { method: 'DELETE' }),
  contentUrl: (path: string) => `${API_ROOT}${path}`,
  exportUrl: (format: 'json' | 'coco') => `${API_ROOT}/api/export/${format}`,
}

