<template>
  <div class="w-full space-y-2">
    <!-- Desktop / Tablet: Full cinema stage (projector + volumetric beam + curtained screen) -->
    <div class="hidden md:block w-full rounded-xl overflow-hidden border border-navy-700/80 bg-[#09080c] shadow-2xl">
      <canvas ref="desktopCanvas" width="880" height="330" class="w-full h-auto block" />
    </div>

    <!-- Mobile: Screen-only stage with curtains & warm projection wash -->
    <div class="md:hidden w-full rounded-xl overflow-hidden border border-navy-700/80 bg-[#09080c] shadow-2xl">
      <canvas ref="mobileCanvas" width="540" height="300" class="w-full h-auto block" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'

export interface CinemaFeatureMovie {
  title: string
  release_year?: number | null
  poster_url?: string | null
}

const props = withDefaults(
  defineProps<{
    movie: CinemaFeatureMovie | null
    /** 'idle' = curtains closed, 'playing' = full sequence, 'revealed' = poster open */
    phase: 'idle' | 'playing' | 'revealed'
    /** Increment to trigger a fresh playback sequence */
    playTrigger: number
    /** Elapsed ms offset for participants joining mid-sequence */
    elapsedOffsetMs?: number
    /** Subtle status caption shown on idle screen when curtains are open/empty */
    emptyMessage?: string
  }>(),
  {
    elapsedOffsetMs: 0,
    emptyMessage: '',
  }
)

const emit = defineEmits<{
  (e: 'revealed'): void
}>()

// Sequence timing (matches backend SPIN_DURATION_MS = 9100)
const CURTAIN_MS = 1100
const COUNTDOWN_BEATS = 7 // SMPTE 8, 7, 6, 5, 4, 3, 2
const BEAT_MS = 1000
const COUNTDOWN_MS = COUNTDOWN_BEATS * BEAT_MS // 7000
const BLACKOUT_MS = 1000
const TOTAL_PRE_REVEAL_MS = CURTAIN_MS + COUNTDOWN_MS + BLACKOUT_MS // 9100
const FOCUS_PULL_MS = 1900

const desktopCanvas = ref<HTMLCanvasElement | null>(null)
const mobileCanvas = ref<HTMLCanvasElement | null>(null)

let rafId: number | null = null
let lastFrameTime = performance.now()
let seqStart = 0
let internalPhase: 'idle' | 'playing' | 'revealed' = props.phase
let revealedEmitted = false
let reelAngle = 0
let reelSpeed = 0.015

// Poster image preload cache
let loadedPosterUrl: string | null = null
let posterImg: HTMLImageElement | null = null
let posterReady = false

function preloadPoster(url: string | null | undefined) {
  if (!url) {
    loadedPosterUrl = null
    posterImg = null
    posterReady = false
    return
  }
  if (url === loadedPosterUrl) return
  loadedPosterUrl = url
  posterReady = false
  const img = new Image()
  img.crossOrigin = 'anonymous'
  img.onload = () => {
    if (loadedPosterUrl === url) {
      posterImg = img
      posterReady = true
    }
  }
  img.onerror = () => {
    if (loadedPosterUrl === url) {
      posterImg = null
      posterReady = false
    }
  }
  img.src = url
}

watch(
  () => props.movie?.poster_url,
  (url) => preloadPoster(url),
  { immediate: true }
)

watch(
  () => props.phase,
  (next) => {
    if (next === 'idle') {
      internalPhase = 'idle'
      revealedEmitted = false
      reelSpeed = 0.015
    } else if (next === 'revealed' && internalPhase !== 'playing') {
      internalPhase = 'revealed'
      seqStart = performance.now() - TOTAL_PRE_REVEAL_MS - FOCUS_PULL_MS
      revealedEmitted = true
    }
  },
  { immediate: true }
)

watch(
  () => props.playTrigger,
  (val) => {
    if (!val) return
    preloadPoster(props.movie?.poster_url)
    internalPhase = 'playing'
    revealedEmitted = false
    seqStart = performance.now() - Math.max(0, props.elapsedOffsetMs || 0)
  }
)

const motes = Array.from({ length: 42 }, () => ({
  t: Math.random(),
  v: Math.random() * 2 - 1,
  size: 0.7 + Math.random() * 1.9,
  speed: 0.00018 + Math.random() * 0.00045,
  drift: Math.random() * Math.PI * 2,
  alpha: 0.25 + Math.random() * 0.55,
}))

const scratches = Array.from({ length: 3 }, () => ({
  x: Math.random(),
  life: 0,
}))

function easeInOutCos(p: number): number {
  const c = Math.max(0, Math.min(1, p))
  return 0.5 - 0.5 * Math.cos(Math.PI * c)
}

function drawSpokedReel(ctx: CanvasRenderingContext2D, cx: number, cy: number, r: number, angle: number) {
  ctx.save()
  ctx.translate(cx, cy)
  ctx.rotate(angle)

  const rim = ctx.createRadialGradient(-r * 0.25, -r * 0.25, r * 0.1, 0, 0, r)
  rim.addColorStop(0, '#57534e')
  rim.addColorStop(0.7, '#292524')
  rim.addColorStop(1, '#1c1917')
  ctx.fillStyle = rim
  ctx.beginPath()
  ctx.arc(0, 0, r, 0, Math.PI * 2)
  ctx.fill()
  ctx.strokeStyle = '#a8a29e'
  ctx.lineWidth = 2
  ctx.stroke()

  ctx.fillStyle = '#0c0a09'
  ctx.beginPath()
  ctx.arc(0, 0, r * 0.72, 0, Math.PI * 2)
  ctx.fill()

  for (let i = 0; i < 5; i++) {
    const a = (i / 5) * Math.PI * 2
    ctx.fillStyle = '#0d0b0f'
    ctx.beginPath()
    ctx.arc(Math.cos(a) * r * 0.48, Math.sin(a) * r * 0.48, r * 0.2, 0, Math.PI * 2)
    ctx.fill()
    ctx.strokeStyle = 'rgba(214, 211, 209, 0.25)'
    ctx.lineWidth = 1
    ctx.stroke()
  }

  ctx.fillStyle = '#d97706'
  ctx.beginPath()
  ctx.arc(0, 0, r * 0.17, 0, Math.PI * 2)
  ctx.fill()
  ctx.fillStyle = '#fef3c7'
  ctx.beginPath()
  ctx.arc(0, 0, r * 0.06, 0, Math.PI * 2)
  ctx.fill()

  ctx.restore()
}

function drawProjector(ctx: CanvasRenderingContext2D, now: number, beamAlpha: number) {
  const LENS = { x: 182, y: 152 }

  // Tripod legs
  ctx.strokeStyle = '#292524'
  ctx.lineWidth = 5
  ctx.lineCap = 'round'
  ctx.beginPath()
  ctx.moveTo(114, 210)
  ctx.lineTo(74, 312)
  ctx.moveTo(126, 210)
  ctx.lineTo(122, 316)
  ctx.moveTo(138, 210)
  ctx.lineTo(176, 312)
  ctx.stroke()

  ctx.fillStyle = '#44403c'
  ctx.fillRect(102, 198, 48, 12)

  // Body
  const bodyGrad = ctx.createLinearGradient(76, 130, 162, 204)
  bodyGrad.addColorStop(0, '#44403c')
  bodyGrad.addColorStop(0.5, '#292524')
  bodyGrad.addColorStop(1, '#1c1917')
  ctx.fillStyle = bodyGrad
  ctx.beginPath()
  ctx.roundRect(74, 132, 86, 68, 8)
  ctx.fill()
  ctx.strokeStyle = '#78716c'
  ctx.lineWidth = 1.5
  ctx.stroke()

  // Louvers
  ctx.strokeStyle = 'rgba(0,0,0,0.65)'
  ctx.lineWidth = 2
  for (let i = 0; i < 4; i++) {
    ctx.beginPath()
    ctx.moveTo(88, 150 + i * 8)
    ctx.lineTo(118, 150 + i * 8)
    ctx.stroke()
  }

  // Pilot lamp
  const pulse = 0.75 + 0.25 * Math.sin(now * 0.008)
  ctx.fillStyle = `rgba(251, 191, 36, ${internalPhase === 'idle' ? 0.45 : pulse})`
  ctx.beginPath()
  ctx.arc(146, 184, 3.5, 0, Math.PI * 2)
  ctx.fill()

  // Brass lens barrel
  const lensGrad = ctx.createLinearGradient(158, 138, 184, 166)
  lensGrad.addColorStop(0, '#d97706')
  lensGrad.addColorStop(0.45, '#78350f')
  lensGrad.addColorStop(1, '#b45309')
  ctx.fillStyle = lensGrad
  ctx.fillRect(158, 140, 24, 24)
  ctx.fillStyle = '#fef08a'
  ctx.globalAlpha = Math.max(0.25, beamAlpha)
  ctx.beginPath()
  ctx.ellipse(LENS.x, LENS.y, 4, 11, 0, 0, Math.PI * 2)
  ctx.fill()
  ctx.globalAlpha = 1

  drawSpokedReel(ctx, 90, 102, 34, reelAngle)
  drawSpokedReel(ctx, 152, 108, 28, -reelAngle * 1.2)
}

function drawBeam(
  ctx: CanvasRenderingContext2D,
  now: number,
  scr: { x: number; y: number; w: number; h: number },
  beamAlpha: number,
  strobe: number
) {
  if (beamAlpha <= 0.02) return
  const LENS = { x: 182, y: 152 }
  const flicker = 0.92 + Math.random() * 0.14
  const alpha = beamAlpha * flicker * strobe

  ctx.save()
  const outer = ctx.createLinearGradient(LENS.x, LENS.y, scr.x + 40, LENS.y)
  outer.addColorStop(0, `rgba(255, 244, 204, ${alpha * 0.52})`)
  outer.addColorStop(0.35, `rgba(255, 232, 178, ${alpha * 0.24})`)
  outer.addColorStop(1, `rgba(255, 224, 165, ${alpha * 0.05})`)

  ctx.filter = 'blur(8px)'
  ctx.fillStyle = outer
  ctx.beginPath()
  ctx.moveTo(LENS.x, LENS.y - 10)
  ctx.lineTo(scr.x + 12, scr.y - 16)
  ctx.lineTo(scr.x + 12, scr.y + scr.h + 16)
  ctx.lineTo(LENS.x, LENS.y + 10)
  ctx.closePath()
  ctx.fill()

  // God-ray striations
  ctx.filter = 'blur(3px)'
  for (let i = 0; i < 4; i++) {
    const y0 = scr.y + (scr.h / 4) * i + 10 * Math.sin(now * 0.001 + i * 2)
    const y1 = y0 + 26 + (i % 2) * 14
    const rayGrad = ctx.createLinearGradient(LENS.x, LENS.y, scr.x + 20, (y0 + y1) / 2)
    rayGrad.addColorStop(0, `rgba(255, 250, 225, ${alpha * 0.26})`)
    rayGrad.addColorStop(0.7, `rgba(255, 236, 190, ${alpha * 0.08})`)
    rayGrad.addColorStop(1, 'rgba(255, 230, 180, 0)')
    ctx.fillStyle = rayGrad
    ctx.beginPath()
    ctx.moveTo(LENS.x, LENS.y - 4 + i * 2)
    ctx.lineTo(scr.x + 8, y0)
    ctx.lineTo(scr.x + 8, y1)
    ctx.lineTo(LENS.x, LENS.y + i * 2)
    ctx.closePath()
    ctx.fill()
  }
  ctx.filter = 'none'

  // Dust motes
  for (const m of motes) {
    const mx = LENS.x + m.t * (scr.x - LENS.x)
    const halfH = 10 + m.t * (scr.h / 2 + 6)
    const my = LENS.y + m.v * halfH * 0.86 + Math.sin(now * 0.0014 + m.drift) * 4
    const distFade = Math.sin(m.t * Math.PI)
    ctx.fillStyle = `rgba(255, 244, 210, ${m.alpha * distFade * alpha * 1.15})`
    ctx.beginPath()
    ctx.arc(mx, my, m.size, 0, Math.PI * 2)
    ctx.fill()
  }

  ctx.restore()
}

function drawBlankScreen(
  ctx: CanvasRenderingContext2D,
  scr: { x: number; y: number; w: number; h: number },
  beamAlpha: number,
  strobe: number
) {
  ctx.save()
  ctx.beginPath()
  ctx.rect(scr.x, scr.y, scr.w, scr.h)
  ctx.clip()

  const cx = scr.x + scr.w / 2
  const cy = scr.y + scr.h / 2
  const brightness = Math.max(0.08, beamAlpha)
  const grad = ctx.createRadialGradient(cx, cy, 20, cx, cy, scr.w * 0.65)
  grad.addColorStop(0, `rgba(235, 224, 198, ${brightness * 0.85})`)
  grad.addColorStop(0.65, `rgba(148, 134, 110, ${brightness * 0.55})`)
  grad.addColorStop(1, `rgba(38, 30, 24, ${brightness * 0.9})`)
  ctx.fillStyle = '#0c0a0d'
  ctx.fillRect(scr.x, scr.y, scr.w, scr.h)
  ctx.fillStyle = grad
  ctx.fillRect(scr.x, scr.y, scr.w, scr.h)

  if (beamAlpha > 0.15) {
    for (let i = 0; i < 32; i++) {
      ctx.fillStyle = Math.random() > 0.5 ? 'rgba(255,248,225,0.16)' : 'rgba(0,0,0,0.2)'
      ctx.fillRect(scr.x + Math.random() * scr.w, scr.y + Math.random() * scr.h, 1.5, 1.5)
    }
    if (strobe < 0.99) {
      ctx.fillStyle = `rgba(0, 0, 0, ${(1 - strobe) * 0.35})`
      ctx.fillRect(scr.x, scr.y, scr.w, scr.h)
    }
  }

  const vig = ctx.createRadialGradient(cx, cy, scr.w * 0.25, cx, cy, scr.w * 0.62)
  vig.addColorStop(0, 'rgba(0,0,0,0)')
  vig.addColorStop(1, 'rgba(8,5,5,0.78)')
  ctx.fillStyle = vig
  ctx.fillRect(scr.x, scr.y, scr.w, scr.h)

  ctx.restore()
}

function drawCountdownLeader(
  ctx: CanvasRenderingContext2D,
  scr: { x: number; y: number; w: number; h: number },
  countdownElapsed: number,
  jitterX: number,
  jitterY: number,
  strobe: number
) {
  const num = Math.max(2, 8 - Math.floor(countdownElapsed / BEAT_MS))
  const beatProgress = (countdownElapsed % BEAT_MS) / BEAT_MS
  const cx = scr.x + scr.w / 2 + jitterX
  const cy = scr.y + scr.h / 2 + jitterY
  const ringR = Math.min(scr.w, scr.h) * 0.34

  ctx.save()
  ctx.beginPath()
  ctx.rect(scr.x, scr.y, scr.w, scr.h)
  ctx.clip()

  const leaderBg = ctx.createRadialGradient(cx, cy, 24, cx, cy, scr.w * 0.65)
  leaderBg.addColorStop(0, '#c8bfa8')
  leaderBg.addColorStop(0.65, '#9d947f')
  leaderBg.addColorStop(1, '#5d5647')
  ctx.fillStyle = leaderBg
  ctx.fillRect(scr.x, scr.y, scr.w, scr.h)

  // Clock-wipe wedge
  const sweepAngle = -Math.PI / 2 + beatProgress * Math.PI * 2
  ctx.fillStyle = 'rgba(28, 25, 23, 0.36)'
  ctx.beginPath()
  ctx.moveTo(cx, cy)
  ctx.arc(cx, cy, scr.w * 0.65, -Math.PI / 2, sweepAngle)
  ctx.closePath()
  ctx.fill()

  // Crosshairs
  ctx.strokeStyle = 'rgba(24, 22, 18, 0.72)'
  ctx.lineWidth = 2
  ctx.beginPath()
  ctx.moveTo(scr.x, cy)
  ctx.lineTo(scr.x + scr.w, cy)
  ctx.moveTo(cx, scr.y)
  ctx.lineTo(cx, scr.y + scr.h)
  ctx.stroke()

  // Target rings
  ctx.strokeStyle = '#f5f0e1'
  ctx.lineWidth = 4
  ctx.beginPath()
  ctx.arc(cx, cy, ringR, 0, Math.PI * 2)
  ctx.stroke()

  ctx.strokeStyle = '#1c1917'
  ctx.lineWidth = 3
  ctx.beginPath()
  ctx.arc(cx, cy, ringR * 0.84, 0, Math.PI * 2)
  ctx.stroke()

  // Sweeping hand
  ctx.strokeStyle = '#1c1917'
  ctx.lineWidth = 3
  ctx.beginPath()
  ctx.moveTo(cx, cy)
  ctx.lineTo(cx + Math.cos(sweepAngle) * (ringR * 1.65), cy + Math.sin(sweepAngle) * (ringR * 1.65))
  ctx.stroke()

  // Bold numeral
  const pop = 1 + 0.06 * (1 - beatProgress)
  ctx.save()
  ctx.translate(cx, cy)
  ctx.scale(pop, pop)
  ctx.fillStyle = '#1c1917'
  ctx.font = `bold ${Math.round(ringR * 1.12)}px Georgia, serif`
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillText(String(num), 0, 4)
  ctx.restore()

  ctx.fillStyle = 'rgba(255, 245, 215, 0.4)'
  ctx.font = 'bold 11px monospace'
  ctx.textAlign = 'left'
  ctx.fillText('35MM PICTURE START', scr.x + 14, scr.y + 20)
  ctx.textAlign = 'right'
  ctx.fillText('24 FPS', scr.x + scr.w - 14, scr.y + 20)

  for (let i = 0; i < 60; i++) {
    ctx.fillStyle = Math.random() > 0.5 ? 'rgba(255,248,225,0.22)' : 'rgba(0,0,0,0.28)'
    ctx.fillRect(scr.x + Math.random() * scr.w, scr.y + Math.random() * scr.h, 1.5, 1.5)
  }
  for (const s of scratches) {
    if (s.life > 0) {
      ctx.strokeStyle = 'rgba(20, 18, 15, 0.3)'
      ctx.lineWidth = 1.2
      ctx.beginPath()
      ctx.moveTo(scr.x + s.x * scr.w, scr.y)
      ctx.lineTo(scr.x + s.x * scr.w + (Math.random() - 0.5) * 3, scr.y + scr.h)
      ctx.stroke()
    }
  }
  if (strobe < 0.99) {
    ctx.fillStyle = `rgba(0, 0, 0, ${(1 - strobe) * 0.42})`
    ctx.fillRect(scr.x, scr.y, scr.w, scr.h)
  }

  const vig = ctx.createRadialGradient(cx, cy, scr.w * 0.24, cx, cy, scr.w * 0.62)
  vig.addColorStop(0, 'rgba(0,0,0,0)')
  vig.addColorStop(1, 'rgba(10,6,6,0.72)')
  ctx.fillStyle = vig
  ctx.fillRect(scr.x, scr.y, scr.w, scr.h)

  ctx.restore()
}

function drawBlackoutScreen(
  ctx: CanvasRenderingContext2D,
  scr: { x: number; y: number; w: number; h: number },
  strobe: number
) {
  ctx.save()
  ctx.beginPath()
  ctx.rect(scr.x, scr.y, scr.w, scr.h)
  ctx.clip()

  ctx.fillStyle = '#070609'
  ctx.fillRect(scr.x, scr.y, scr.w, scr.h)

  for (let i = 0; i < 18; i++) {
    ctx.fillStyle = 'rgba(255,248,225,0.06)'
    ctx.fillRect(scr.x + Math.random() * scr.w, scr.y + Math.random() * scr.h, 1.5, 1.5)
  }
  if (strobe < 0.99) {
    ctx.fillStyle = `rgba(255,240,200,${(1 - strobe) * 0.04})`
    ctx.fillRect(scr.x, scr.y, scr.w, scr.h)
  }

  ctx.restore()
}

function drawClapperFallback(ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number) {
  ctx.save()
  const scale = Math.min(w, h) / 48
  ctx.translate(x + w / 2 - 12 * scale, y + h / 2 - 12 * scale)
  ctx.scale(scale, scale)
  ctx.strokeStyle = 'rgba(255, 244, 210, 0.35)'
  ctx.lineWidth = 1.8
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'
  ctx.beginPath()
  ctx.moveTo(20.2, 6)
  ctx.lineTo(3, 11)
  ctx.lineTo(2.1, 8.6)
  ctx.lineTo(15.6, 4.6)
  ctx.closePath()
  ctx.stroke()
  ctx.strokeRect(3, 11, 18, 10)
  ctx.restore()
}

function drawCoverImage(
  ctx: CanvasRenderingContext2D,
  img: HTMLImageElement,
  dx: number,
  dy: number,
  dw: number,
  dh: number
) {
  const ir = img.width / img.height
  const dr = dw / dh
  let sx = 0
  let sy = 0
  let sw = img.width
  let sh = img.height
  if (ir > dr) {
    sw = img.height * dr
    sx = (img.width - sw) / 2
  } else {
    sh = img.width / dr
    sy = (img.height - sh) / 2
  }
  ctx.drawImage(img, sx, sy, sw, sh, dx, dy, dw, dh)
}

function drawRevealScreen(
  ctx: CanvasRenderingContext2D,
  scr: { x: number; y: number; w: number; h: number },
  revElapsed: number,
  jitterX: number,
  jitterY: number,
  strobe: number
) {
  const m = props.movie
  const cx = scr.x + scr.w / 2 + jitterX
  const cy = scr.y + scr.h / 2 + jitterY

  // Focus Pull with projectionist overshoot & dial-in
  const p = Math.min(1, revElapsed / FOCUS_PULL_MS)
  let blurPx = 0
  let lensScale = 1
  if (p < 0.38) {
    const q = p / 0.38
    blurPx = 20 - easeInOutCos(q) * 16.5
    lensScale = 1.035 - easeInOutCos(q) * 0.025
  } else if (p < 0.62) {
    const q = (p - 0.38) / 0.24
    blurPx = 3.5 + easeInOutCos(q) * 5.0
    lensScale = 1.01 - easeInOutCos(q) * 0.018
  } else if (p < 0.85) {
    const q = (p - 0.62) / 0.23
    blurPx = 8.5 - easeInOutCos(q) * 8.5
    lensScale = 0.992 + easeInOutCos(q) * 0.008
  }

  ctx.save()
  ctx.beginPath()
  ctx.rect(scr.x, scr.y, scr.w, scr.h)
  ctx.clip()

  ctx.fillStyle = '#09070a'
  ctx.fillRect(scr.x, scr.y, scr.w, scr.h)

  ctx.save()
  ctx.translate(cx, cy)
  ctx.scale(lensScale, lensScale)
  ctx.translate(-cx, -cy)
  if (blurPx > 0.25) ctx.filter = `blur(${blurPx.toFixed(1)}px)`

  if (m) {
    // Ambient blurred backdrop from movie poster
    if (posterReady && posterImg) {
      ctx.save()
      ctx.filter = `blur(${Math.max(12, blurPx + 12).toFixed(1)}px)`
      ctx.globalAlpha = 0.45
      drawCoverImage(ctx, posterImg, scr.x - 16, scr.y - 16, scr.w + 32, scr.h + 32)
      ctx.restore()
    } else {
      const bg = ctx.createLinearGradient(scr.x, scr.y, scr.x + scr.w, scr.y + scr.h)
      bg.addColorStop(0, '#1e1b4b')
      bg.addColorStop(1, '#3b0764')
      ctx.fillStyle = bg
      ctx.fillRect(scr.x, scr.y, scr.w, scr.h)
    }

    // Dark readability overlay
    ctx.fillStyle = 'rgba(9, 7, 12, 0.56)'
    ctx.fillRect(scr.x, scr.y, scr.w, scr.h)

    // Gold marquee double border
    ctx.strokeStyle = 'rgba(253, 224, 71, 0.78)'
    ctx.lineWidth = 3
    ctx.strokeRect(scr.x + 16, scr.y + 16, scr.w - 32, scr.h - 32)
    ctx.strokeStyle = 'rgba(253, 224, 71, 0.32)'
    ctx.lineWidth = 1
    ctx.strokeRect(scr.x + 23, scr.y + 23, scr.w - 46, scr.h - 46)

    // Poster frame + Title side-by-side
    const padX = 36
    const ph = scr.h - 68
    const pw = Math.round(ph * 0.67)
    const px = scr.x + padX
    const py = scr.y + 34

    ctx.fillStyle = '#0f172a'
    ctx.fillRect(px, py, pw, ph)
    if (posterReady && posterImg) {
      drawCoverImage(ctx, posterImg, px, py, pw, ph)
    } else {
      drawClapperFallback(ctx, px, py, pw, ph)
    }
    ctx.strokeStyle = 'rgba(253, 224, 71, 0.65)'
    ctx.lineWidth = 2
    ctx.strokeRect(px, py, pw, ph)

    // Title block
    const textX = px + pw + 24
    const maxTextW = scr.x + scr.w - 36 - textX
    ctx.textAlign = 'left'
    ctx.fillStyle = '#fde047'
    ctx.font = 'bold 12px sans-serif'
    ctx.fillText("★ TONIGHT'S FEATURE ★", textX, cy - 36)

    ctx.fillStyle = '#fef9c3'
    const fontSize = m.title.length > 22 ? 22 : m.title.length > 14 ? 26 : 32
    ctx.font = `bold ${fontSize}px Georgia, serif`
    const words = m.title.split(' ')
    const lines: string[] = []
    let line = ''
    for (const w of words) {
      const test = line ? `${line} ${w}` : w
      if (ctx.measureText(test).width > maxTextW && line) {
        lines.push(line)
        line = w
      } else {
        line = test
      }
    }
    if (line) lines.push(line)
    lines.slice(0, 2).forEach((ln, idx) => {
      ctx.fillText(ln, textX, cy + idx * (fontSize + 4))
    })

    if (m.release_year) {
      ctx.fillStyle = 'rgba(255, 244, 210, 0.8)'
      ctx.font = '15px monospace'
      ctx.fillText(String(m.release_year), textX, cy + Math.min(2, lines.length) * (fontSize + 4) + 12)
    }
  }

  ctx.restore()

  for (let i = 0; i < 36; i++) {
    ctx.fillStyle = Math.random() > 0.5 ? 'rgba(255,245,215,0.14)' : 'rgba(0,0,0,0.2)'
    ctx.fillRect(scr.x + Math.random() * scr.w, scr.y + Math.random() * scr.h, 1.5, 1.5)
  }
  if (strobe < 0.99) {
    ctx.fillStyle = `rgba(0, 0, 0, ${(1 - strobe) * 0.25})`
    ctx.fillRect(scr.x, scr.y, scr.w, scr.h)
  }

  const vig = ctx.createRadialGradient(cx, cy, scr.w * 0.28, cx, cy, scr.w * 0.62)
  vig.addColorStop(0, 'rgba(0,0,0,0)')
  vig.addColorStop(1, 'rgba(8,4,4,0.72)')
  ctx.fillStyle = vig
  ctx.fillRect(scr.x, scr.y, scr.w, scr.h)

  ctx.restore()
}

function drawCurtains(
  ctx: CanvasRenderingContext2D,
  scr: { x: number; y: number; w: number; h: number },
  curtainOpen: number
) {
  const halfW = scr.w / 2
  const leftW = halfW * (1 - curtainOpen * 0.92)
  const rightX = scr.x + scr.w - leftW

  const paintDrape = (x: number, w: number, alignRight: boolean) => {
    const folds = 6
    const fw = w / folds
    for (let i = 0; i < folds; i++) {
      const fx = x + i * fw
      const g = ctx.createLinearGradient(fx, 0, fx + fw, 0)
      g.addColorStop(0, '#3b0712')
      g.addColorStop(0.45, '#7f1d2d')
      g.addColorStop(0.85, '#4c0b18')
      g.addColorStop(1, '#26040b')
      ctx.fillStyle = g
      ctx.fillRect(fx, scr.y - 8, fw + 0.6, scr.h + 16)
    }
    ctx.fillStyle = 'rgba(217, 119, 6, 0.72)'
    ctx.fillRect(alignRight ? x : x + w - 4, scr.y - 8, 4, scr.h + 16)
  }

  paintDrape(scr.x - 10, leftW + 10, false)
  paintDrape(rightX, leftW + 10, true)

  // Valance
  const valGrad = ctx.createLinearGradient(0, scr.y - 24, 0, scr.y + 8)
  valGrad.addColorStop(0, '#2a040c')
  valGrad.addColorStop(0.7, '#7f1d2d')
  valGrad.addColorStop(1, '#450a16')
  ctx.fillStyle = valGrad
  ctx.fillRect(scr.x - 16, scr.y - 20, scr.w + 32, 24)
  ctx.fillStyle = '#d97706'
  ctx.fillRect(scr.x - 16, scr.y + 2, scr.w + 32, 3)

  // Wooden proscenium frame
  ctx.strokeStyle = '#3b2416'
  ctx.lineWidth = 10
  ctx.strokeRect(scr.x - 14, scr.y - 18, scr.w + 28, scr.h + 34)

  // Subtle caption on closed curtains when idle
  if (internalPhase === 'idle' && curtainOpen < 0.05 && props.emptyMessage) {
    ctx.save()
    ctx.fillStyle = 'rgba(254, 243, 199, 0.85)'
    ctx.font = '600 14px sans-serif'
    ctx.textAlign = 'center'
    ctx.fillText(props.emptyMessage, scr.x + scr.w / 2, scr.y + scr.h / 2 + 4)
    ctx.restore()
  }
}

function renderStage(
  canvas: HTMLCanvasElement,
  withProjector: boolean,
  now: number,
  elapsed: number,
  curtainOpen: number,
  beamAlpha: number,
  jitterX: number,
  jitterY: number,
  strobe: number
) {
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  const W = canvas.width
  const H = canvas.height
  const scr = withProjector
    ? { x: 350, y: 36, w: 486, h: 256 }
    : { x: 24, y: 26, w: W - 48, h: H - 52 }

  // Background
  const bg = ctx.createLinearGradient(0, 0, W, H)
  bg.addColorStop(0, '#09080c')
  bg.addColorStop(0.55, '#120e12')
  bg.addColorStop(1, '#08060a')
  ctx.fillStyle = bg
  ctx.fillRect(0, 0, W, H)

  if (withProjector) {
    const floor = ctx.createLinearGradient(0, H - 46, 0, H)
    floor.addColorStop(0, 'rgba(30, 22, 26, 0)')
    floor.addColorStop(1, 'rgba(40, 26, 20, 0.55)')
    ctx.fillStyle = floor
    ctx.fillRect(0, H - 46, W, 46)
  }

  // Ambient bounce behind screen
  if (beamAlpha > 0.1) {
    const glow = ctx.createRadialGradient(
      scr.x + scr.w / 2,
      scr.y + scr.h / 2,
      40,
      scr.x + scr.w / 2,
      scr.y + scr.h / 2,
      withProjector ? 360 : 300
    )
    glow.addColorStop(0, `rgba(255, 225, 165, ${beamAlpha * 0.24})`)
    glow.addColorStop(1, 'rgba(0,0,0,0)')
    ctx.fillStyle = glow
    ctx.fillRect(0, 0, W, H)
  }

  if (withProjector) {
    drawBeam(ctx, now, scr, beamAlpha, strobe)
  } else if (beamAlpha > 0.15) {
    // Subtle top projection wash on mobile
    const wash = ctx.createLinearGradient(0, 0, 0, scr.y + 70)
    wash.addColorStop(0, `rgba(255, 240, 200, ${beamAlpha * 0.16 * strobe})`)
    wash.addColorStop(1, 'rgba(0,0,0,0)')
    ctx.fillStyle = wash
    ctx.fillRect(0, 0, W, scr.y + 70)
  }

  if (internalPhase === 'idle' || (internalPhase === 'playing' && elapsed < CURTAIN_MS)) {
    drawBlankScreen(ctx, scr, beamAlpha, strobe)
  } else if (internalPhase === 'playing' && elapsed < CURTAIN_MS + COUNTDOWN_MS) {
    drawCountdownLeader(ctx, scr, elapsed - CURTAIN_MS, jitterX, jitterY, strobe)
  } else if (internalPhase === 'playing' && elapsed < TOTAL_PRE_REVEAL_MS) {
    drawBlackoutScreen(ctx, scr, strobe)
  } else {
    const revElapsed = internalPhase === 'revealed'
      ? Math.max(FOCUS_PULL_MS, now - seqStart - TOTAL_PRE_REVEAL_MS)
      : Math.max(0, elapsed - TOTAL_PRE_REVEAL_MS)
    drawRevealScreen(ctx, scr, revElapsed, jitterX, jitterY, strobe)
  }

  drawCurtains(ctx, scr, curtainOpen)
  if (withProjector) {
    drawProjector(ctx, now, beamAlpha)
  }
}

function tick(now: number) {
  const dt = Math.min(50, now - lastFrameTime)
  lastFrameTime = now
  const elapsed = internalPhase === 'playing' ? Math.max(0, now - seqStart) : 0

  let curtainOpen = 0
  let beamAlpha = 0.08
  if (internalPhase === 'idle') {
    curtainOpen = 0
    beamAlpha = 0.08
    reelSpeed = 0.015
  } else if (internalPhase === 'revealed') {
    curtainOpen = 1
    beamAlpha = 1
    reelSpeed = 0.018
  } else if (elapsed < CURTAIN_MS) {
    const p = elapsed / CURTAIN_MS
    curtainOpen = easeInOutCos(p)
    beamAlpha = 0.08 + curtainOpen * 0.92
    reelSpeed = 0.015 + p * 0.045
  } else if (elapsed < CURTAIN_MS + COUNTDOWN_MS) {
    curtainOpen = 1
    beamAlpha = 1
    reelSpeed = 0.065
  } else if (elapsed < TOTAL_PRE_REVEAL_MS) {
    curtainOpen = 1
    beamAlpha = 1
    reelSpeed = 0.055
  } else {
    curtainOpen = 1
    beamAlpha = 1
    reelSpeed = 0.02
    if (!revealedEmitted && elapsed >= TOTAL_PRE_REVEAL_MS + FOCUS_PULL_MS) {
      revealedEmitted = true
      internalPhase = 'revealed'
      emit('revealed')
    }
  }

  reelAngle += reelSpeed * (dt / 16.67)

  // Advance shared particle & scratch state once per frame
  for (const m of motes) {
    m.t += m.speed * (dt / 16.67)
    if (m.t > 1) {
      m.t = 0
      m.v = Math.random() * 2 - 1
    }
  }
  for (const s of scratches) {
    if (s.life <= 0 && Math.random() < 0.05) {
      s.x = Math.random()
      s.life = 8 + Math.floor(Math.random() * 12)
    } else if (s.life > 0) {
      s.life--
    }
  }

  const fxActive = beamAlpha > 0.2
  const strobe = fxActive ? (Math.sin(now * 0.048) > 0.88 ? 0.72 : 1) : 1
  const inCountdown = internalPhase === 'playing' && elapsed >= CURTAIN_MS && elapsed < CURTAIN_MS + COUNTDOWN_MS
  const jitterX = fxActive ? (Math.random() - 0.5) * (inCountdown ? 2.1 : 0.95) : 0
  const jitterY = fxActive ? (Math.random() - 0.5) * (inCountdown ? 1.8 : 0.85) : 0

  if (desktopCanvas.value && desktopCanvas.value.offsetParent !== null) {
    renderStage(desktopCanvas.value, true, now, elapsed, curtainOpen, beamAlpha, jitterX, jitterY, strobe)
  }
  if (mobileCanvas.value && mobileCanvas.value.offsetParent !== null) {
    renderStage(mobileCanvas.value, false, now, elapsed, curtainOpen, beamAlpha, jitterX, jitterY, strobe)
  }

  rafId = window.requestAnimationFrame(tick)
}

onMounted(() => {
  lastFrameTime = performance.now()
  rafId = window.requestAnimationFrame(tick)
})

onUnmounted(() => {
  if (rafId !== null) {
    window.cancelAnimationFrame(rafId)
    rafId = null
  }
})
</script>
