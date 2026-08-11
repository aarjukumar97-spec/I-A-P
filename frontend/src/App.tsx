import {
  BoxSelect,
  Download,
  Hexagon,
  ImagePlus,
  Layers3,
  LoaderCircle,
  Plus,
  Tags,
  Trash2,
  UploadCloud,
} from 'lucide-react'
import { useEffect, useRef, useState } from 'react'

import { api } from './api'
import { AnnotationCanvas } from './components/AnnotationCanvas'
import { colorForLabel } from './lib/geometry'
import type { AnnotationInput, AnnotationType, ImageDetail, ImageSummary } from './types'

export default function App() {
  const inputRef = useRef<HTMLInputElement>(null)
  const [images, setImages] = useState<ImageSummary[]>([])
  const [active, setActive] = useState<ImageDetail | null>(null)
  const [mode, setMode] = useState<AnnotationType>('box')
  const [label, setLabel] = useState('object')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const loadImages = async (preferredId?: string) => {
    const items = await api.listImages()
    setImages(items)
    const retainedId = active && items.some((item) => item.id === active.id) ? active.id : undefined
    const nextId = preferredId ?? retainedId ?? items[0]?.id
    if (nextId && items.some((item) => item.id === nextId)) {
      setActive(await api.getImage(nextId))
    } else {
      setActive(null)
    }
  }

  useEffect(() => {
    loadImages().catch((reason: unknown) => setError(messageFor(reason)))
    // The initial dataset load should only run once.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const run = async (action: () => Promise<void>) => {
    setBusy(true)
    setError('')
    try {
      await action()
    } catch (reason) {
      setError(messageFor(reason))
    } finally {
      setBusy(false)
    }
  }

  const upload = (file?: File) => {
    if (!file) return
    void run(async () => {
      const image = await api.uploadImage(file)
      await loadImages(image.id)
    })
  }

  const createAnnotation = async (annotation: AnnotationInput) => {
    await run(async () => {
      await api.createAnnotation(annotation)
      await loadImages(annotation.image_id)
    })
  }

  const removeImage = () => {
    if (!active || !window.confirm(`Delete ${active.filename} and all of its annotations?`)) return
    void run(async () => {
      await api.deleteImage(active.id)
      setActive(null)
      await loadImages()
    })
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand-mark"><Layers3 size={20} /></div>
        <div className="brand-copy"><strong>FrameMark</strong><span>Annotation Studio</span></div>
        <div className="topbar-status"><span className="status-dot" /> Dataset saved locally</div>
        <div className="export-group">
          <a href={api.exportUrl('json')} className="secondary-button"><Download size={15} /> JSON</a>
          <a href={api.exportUrl('coco')} className="primary-button"><Download size={15} /> Export COCO</a>
        </div>
      </header>

      <aside className="sidebar">
        <div className="section-heading"><span>Images</span><b>{images.length}</b></div>
        <button className="upload-button" onClick={() => inputRef.current?.click()} disabled={busy}>
          <Plus size={16} /> Add images
        </button>
        <input
          ref={inputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp,image/bmp,image/tiff"
          hidden
          onChange={(event) => {
            upload(event.target.files?.[0])
            event.target.value = ''
          }}
        />
        <div className="image-list">
          {images.map((image, index) => (
            <button
              key={image.id}
              className={`image-row ${active?.id === image.id ? 'active' : ''}`}
              onClick={() => run(async () => setActive(await api.getImage(image.id)))}
            >
              <img src={api.contentUrl(image.content_url)} alt="" />
              <span><strong>{image.filename}</strong><small>{image.width}×{image.height} · {image.annotation_count} labels</small></span>
              <i>{String(index + 1).padStart(2, '0')}</i>
            </button>
          ))}
          {!images.length && !busy ? (
            <div className="empty-list"><ImagePlus size={24} /><span>No images yet</span></div>
          ) : null}
        </div>
      </aside>

      <main className="workspace">
        {error ? <div className="error-banner">{error}<button onClick={() => setError('')}>×</button></div> : null}
        {active ? (
          <>
            <div className="workspace-heading">
              <div><span>ACTIVE IMAGE</span><h1>{active.filename}</h1></div>
              <div className="tool-cluster">
                <button className={mode === 'box' ? 'selected' : ''} onClick={() => setMode('box')}><BoxSelect size={17} /> Box</button>
                <button className={mode === 'polygon' ? 'selected' : ''} onClick={() => setMode('polygon')}><Hexagon size={17} /> Polygon</button>
              </div>
              <button className="danger-icon" onClick={removeImage} title="Delete image"><Trash2 size={17} /></button>
            </div>
            <AnnotationCanvas
              image={active}
              imageUrl={api.contentUrl(active.content_url)}
              label={label}
              mode={mode}
              busy={busy}
              onCreate={createAnnotation}
            />
          </>
        ) : (
          <button className="drop-zone" onClick={() => inputRef.current?.click()}>
            <span className="drop-icon"><UploadCloud size={30} /></span>
            <strong>Bring in your first image</strong>
            <small>PNG, JPEG, WebP, BMP or TIFF · up to 20 MB</small>
          </button>
        )}
        {busy ? <div className="busy-overlay"><LoaderCircle className="spinner" size={24} /> Saving changes</div> : null}
      </main>

      <aside className="inspector">
        <div className="inspector-section">
          <div className="section-heading"><span>Class label</span><Tags size={15} /></div>
          <label className="label-input">
            <span style={{ background: colorForLabel(label) }} />
            <input value={label} maxLength={80} placeholder="e.g. vehicle" onChange={(event) => setLabel(event.target.value)} />
          </label>
          <p>The active label is applied to every new shape.</p>
        </div>
        <div className="inspector-section annotations-panel">
          <div className="section-heading"><span>Annotations</span><b>{active?.annotations.length ?? 0}</b></div>
          <div className="annotation-list">
            {active?.annotations.map((annotation) => (
              <div className="annotation-row" key={annotation.id}>
                <span className={`shape-icon ${annotation.type}`} style={{ borderColor: colorForLabel(annotation.label) }} />
                <span><strong>{annotation.label}</strong><small>{annotation.type}</small></span>
                <button
                  title="Delete annotation"
                  onClick={() => run(async () => {
                    await api.deleteAnnotation(annotation.id)
                    await loadImages(active.id)
                  })}
                ><Trash2 size={14} /></button>
              </div>
            ))}
            {active && !active.annotations.length ? (
              <div className="empty-annotations"><BoxSelect size={24} /><span>No shapes yet</span><small>Choose a tool and draw on the image.</small></div>
            ) : null}
          </div>
        </div>
      </aside>
    </div>
  )
}

function messageFor(reason: unknown): string {
  return reason instanceof Error ? reason.message : 'Something went wrong'
}
