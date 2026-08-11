import { Check, MousePointer2, RotateCcw } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'

import { colorForLabel, normalizeBox, polygonPoints } from '../lib/geometry'
import type { Annotation, AnnotationInput, AnnotationType, ImageDetail, Point } from '../types'

interface Props {
  image: ImageDetail
  imageUrl: string
  label: string
  mode: AnnotationType
  busy: boolean
  onCreate: (input: AnnotationInput) => Promise<void>
}

export function AnnotationCanvas({ image, imageUrl, label, mode, busy, onCreate }: Props) {
  const svgRef = useRef<SVGSVGElement>(null)
  const [dragStart, setDragStart] = useState<Point | null>(null)
  const [pointer, setPointer] = useState<Point | null>(null)
  const [polygon, setPolygon] = useState<Point[]>([])

  useEffect(() => {
    setDragStart(null)
    setPointer(null)
    setPolygon([])
  }, [image.id, mode])

  const eventPoint = (event: React.PointerEvent<SVGSVGElement>): Point => {
    const bounds = event.currentTarget.getBoundingClientRect()
    return {
      x: Math.max(0, Math.min(image.width, ((event.clientX - bounds.left) / bounds.width) * image.width)),
      y: Math.max(0, Math.min(image.height, ((event.clientY - bounds.top) / bounds.height) * image.height)),
    }
  }

  const finishPolygon = async () => {
    if (polygon.length < 3 || !label.trim() || busy) return
    const points = polygon
    setPolygon([])
    await onCreate({ image_id: image.id, label: label.trim(), type: 'polygon', points })
  }

  return (
    <div className="canvas-shell">
      <div className={`canvas-frame mode-${mode}`}>
        <img src={imageUrl} alt={image.filename} draggable={false} />
        <svg
          ref={svgRef}
          className="annotation-layer"
          viewBox={`0 0 ${image.width} ${image.height}`}
          aria-label={`Annotate ${image.filename}`}
          onPointerDown={(event) => {
            if (busy || !label.trim()) return
            const point = eventPoint(event)
            if (mode === 'box') {
              event.currentTarget.setPointerCapture(event.pointerId)
              setDragStart(point)
              setPointer(point)
            } else {
              setPolygon((current) => [...current, point])
            }
          }}
          onPointerMove={(event) => {
            if (dragStart) setPointer(eventPoint(event))
          }}
          onPointerUp={async (event) => {
            if (!dragStart || mode !== 'box') return
            const box = normalizeBox(dragStart, eventPoint(event))
            setDragStart(null)
            setPointer(null)
            if (box.width >= 2 && box.height >= 2) {
              await onCreate({ image_id: image.id, label: label.trim(), type: 'box', box })
            }
          }}
        >
          {image.annotations.map((annotation) => (
            <SavedAnnotation key={annotation.id} annotation={annotation} />
          ))}
          {dragStart && pointer ? (
            <rect
              {...normalizeBox(dragStart, pointer)}
              className="draft-shape"
              style={{ stroke: colorForLabel(label) }}
            />
          ) : null}
          {polygon.length ? (
            <g>
              <polyline
                points={polygonPoints(pointer ? [...polygon, pointer] : polygon)}
                className="draft-shape"
                style={{ stroke: colorForLabel(label) }}
              />
              {polygon.map((point, index) => (
                <circle
                  key={`${point.x}-${point.y}-${index}`}
                  cx={point.x}
                  cy={point.y}
                  r={Math.max(image.width, image.height) * 0.006}
                  style={{ fill: colorForLabel(label) }}
                />
              ))}
            </g>
          ) : null}
        </svg>
        {!label.trim() ? (
          <div className="canvas-prompt"><MousePointer2 size={17} /> Enter a label to start drawing</div>
        ) : null}
      </div>
      <div className="canvas-footer">
        <span>{image.width} × {image.height}px</span>
        {mode === 'polygon' ? (
          <div className="polygon-actions">
            <span>{polygon.length ? `${polygon.length} points placed` : 'Click to place polygon points'}</span>
            {polygon.length ? (
              <button className="icon-button" onClick={() => setPolygon([])} title="Reset polygon">
                <RotateCcw size={15} />
              </button>
            ) : null}
            <button className="finish-button" disabled={polygon.length < 3 || busy} onClick={finishPolygon}>
              <Check size={15} /> Finish polygon
            </button>
          </div>
        ) : (
          <span>Drag across the object to create a box</span>
        )}
      </div>
    </div>
  )
}

function SavedAnnotation({ annotation }: { annotation: Annotation }) {
  const color = colorForLabel(annotation.label)
  if (annotation.type === 'box' && annotation.box) {
    return (
      <g className="saved-annotation">
        <rect {...annotation.box} style={{ stroke: color, fill: color }} />
        <AnnotationLabel annotation={annotation} color={color} />
      </g>
    )
  }
  if (annotation.type === 'polygon' && annotation.points?.length) {
    return (
      <g className="saved-annotation">
        <polygon points={polygonPoints(annotation.points)} style={{ stroke: color, fill: color }} />
        <AnnotationLabel annotation={annotation} color={color} />
      </g>
    )
  }
  return null
}

function AnnotationLabel({ annotation, color }: { annotation: Annotation; color: string }) {
  const anchor = annotation.box ?? annotation.points?.[0]
  if (!anchor) return null
  const x = anchor.x
  const y = Math.max(14, anchor.y)
  return (
    <text x={x + 3} y={y - 3} style={{ fill: color }} className="shape-label">
      {annotation.label}
    </text>
  )
}

