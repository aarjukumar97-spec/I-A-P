export type AnnotationType = 'box' | 'polygon'

export interface Point {
  x: number
  y: number
}

export interface BoxGeometry {
  x: number
  y: number
  width: number
  height: number
}

export interface Annotation {
  id: string
  image_id: string
  label: string
  type: AnnotationType
  box: BoxGeometry | null
  points: Point[] | null
  created_at: string
}

export interface ImageSummary {
  id: string
  filename: string
  content_type: string
  width: number
  height: number
  size_bytes: number
  created_at: string
  annotation_count: number
  content_url: string
}

export interface ImageDetail extends ImageSummary {
  annotations: Annotation[]
}

export type AnnotationInput =
  | { image_id: string; label: string; type: 'box'; box: BoxGeometry }
  | { image_id: string; label: string; type: 'polygon'; points: Point[] }

