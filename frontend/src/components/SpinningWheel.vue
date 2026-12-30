<template>
  <div class="relative flex flex-col items-center select-none">
    <!-- Top pointer indicator -->
    <div class="relative z-10 -mb-3 flex flex-col items-center pointer-events-none">
      <div
        class="w-0 h-0 border-l-[12px] border-l-transparent border-r-[12px] border-r-transparent border-t-[20px] border-t-amber-400 drop-shadow-[0_2px_6px_rgba(251,191,36,0.6)]"
      />
    </div>

    <!-- SVG Wheel (shadow on static wrapper; transform on GPU-composited child) -->
    <div class="relative w-72 h-72 sm:w-80 sm:h-80 md:w-96 md:h-96 rounded-full shadow-2xl">
      <div class="w-full h-full will-change-transform" :style="wheelStyle">
        <svg viewBox="0 0 360 360" class="w-full h-full">
        <defs>
          <filter id="wheelShadow" x="-10%" y="-10%" width="120%" height="120%">
            <feDropShadow dx="0" dy="0" stdDeviation="3" flood-color="#000" flood-opacity="0.35" />
          </filter>
          <clipPath id="wheelCircleClip">
            <circle cx="180" cy="180" r="168" />
          </clipPath>
          <clipPath id="canonicalWedgeClip">
            <path :d="canonicalSlicePath(items.length)" />
          </clipPath>
        </defs>

        <!-- Outer ring -->
        <circle cx="180" cy="180" r="174" fill="#0f172a" stroke="#334155" stroke-width="5" />

        <!-- Empty state -->
        <g v-if="items.length === 0">
          <circle cx="180" cy="180" r="168" fill="#1e293b" />
          <text
            x="180"
            y="174"
            text-anchor="middle"
            fill="#94a3b8"
            font-size="15"
            font-weight="600"
          >
            Waiting for
          </text>
          <text
            x="180"
            y="196"
            text-anchor="middle"
            fill="#94a3b8"
            font-size="15"
            font-weight="600"
          >
            nominations...
          </text>
        </g>

        <!-- Single item -->
        <g v-else-if="items.length === 1">
          <circle cx="180" cy="180" r="168" :fill="sliceColor(0)" />
          <image
            v-if="hasPoster(items[0])"
            :href="items[0].posterUrl || ''"
            x="12"
            y="12"
            width="336"
            height="336"
            preserveAspectRatio="xMidYMid slice"
            clip-path="url(#wheelCircleClip)"
            @error="markPosterFailed(items[0].key)"
          />
          <g v-else>
            <g
              transform="translate(152, 134) scale(2.3)"
              fill="none"
              stroke="#ffffff"
              stroke-opacity="0.22"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="M20.2 6 3 11l-.9-2.4c-.3-1.1.3-2.2 1.3-2.5l13.5-4c1.1-.3 2.2.3 2.5 1.3Z" />
              <path d="m6.2 5.3 3.1 3.9" />
              <path d="m12.4 3.4 3.1 4" />
              <path d="M3 11h18v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z" />
            </g>
            <g :transform="labelPillTransform(0, 1)">
              <rect
                :x="-pillWidth(truncateLabel(items[0].label, 22)) / 2"
                y="-13"
                :width="pillWidth(truncateLabel(items[0].label, 22))"
                height="26"
                rx="13"
                fill="rgba(15, 23, 42, 0.8)"
              />
              <text
                x="0"
                y="5"
                text-anchor="middle"
                fill="#ffffff"
                font-size="14"
                font-weight="700"
              >
                {{ truncateLabel(items[0].label, 22) }}
              </text>
            </g>
          </g>
        </g>

        <!-- Multiple slices (each wedge oriented outward so poster & title are upright under the top pointer) -->
        <g v-else>
          <g
            v-for="(item, idx) in items"
            :key="item.key"
            :transform="wedgeTransform(idx, items.length)"
          >
            <!-- Colored base slice -->
            <path
              :d="canonicalSlicePath(items.length)"
              :fill="sliceColor(idx)"
            />

            <!-- Poster oriented upright relative to this wedge -->
            <image
              v-if="hasPoster(item)"
              :href="item.posterUrl || ''"
              :x="canonicalPosterBox(items.length).x"
              :y="canonicalPosterBox(items.length).y"
              :width="canonicalPosterBox(items.length).width"
              :height="canonicalPosterBox(items.length).height"
              preserveAspectRatio="xMidYMid slice"
              clip-path="url(#canonicalWedgeClip)"
              @error="markPosterFailed(item.key)"
            />

            <!-- Subtle clapperboard fallback icon when no poster -->
            <g
              v-else-if="items.length <= 12"
              :transform="canonicalClapperTransform(items.length)"
              fill="none"
              stroke="#ffffff"
              stroke-opacity="0.24"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="M20.2 6 3 11l-.9-2.4c-.3-1.1.3-2.2 1.3-2.5l13.5-4c1.1-.3 2.2.3 2.5 1.3Z" />
              <path d="m6.2 5.3 3.1 3.9" />
              <path d="m12.4 3.4 3.1 4" />
              <path d="M3 11h18v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z" />
            </g>

            <!-- Crisp wedge divider border -->
            <path
              :d="canonicalSlicePath(items.length)"
              fill="none"
              stroke="#0f172a"
              stroke-width="2.5"
            />

            <!-- Title pill only shown when a movie has no poster -->
            <g v-if="!hasPoster(item)" :transform="`translate(${CX}, ${canonicalLabelY(items.length)})`">
              <rect
                :x="-pillWidth(truncateLabel(item.label, maxChars)) / 2"
                :y="-pillHeight / 2"
                :width="pillWidth(truncateLabel(item.label, maxChars))"
                :height="pillHeight"
                :rx="pillHeight / 2"
                fill="rgba(15, 23, 42, 0.85)"
              />
              <text
                x="0"
                :y="labelYOffset"
                text-anchor="middle"
                fill="#ffffff"
                :font-size="labelFontSize"
                font-weight="700"
              >
                {{ truncateLabel(item.label, maxChars) }}
              </text>
            </g>
          </g>
        </g>

        <!-- Center hub -->
        <circle cx="180" cy="180" r="26" fill="#0f172a" stroke="#e2e8f0" stroke-width="3" />
        <circle cx="180" cy="180" r="8" fill="#fbbf24" />
        </svg>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onUnmounted, ref, watch } from 'vue'

export interface WheelSliceItem {
  key: string | number
  label: string
  sublabel?: string
  color?: string
  posterUrl?: string | null
}

const props = withDefaults(
  defineProps<{
    items: WheelSliceItem[]
    winnerIndex: number | null
    spinTrigger: number
    durationMs?: number
    initialRemainingMs?: number | null
  }>(),
  {
    durationMs: 7500,
    initialRemainingMs: null,
  }
)

const PALETTE = [
  '#7c3aed', // violet
  '#2563eb', // blue
  '#0891b2', // cyan
  '#059669', // emerald
  '#d97706', // amber
  '#db2777', // pink
  '#4f46e5', // indigo
  '#dc2626', // red
  '#0d9488', // teal
  '#9333ea', // purple
]

const CX = 180
const CY = 180
const R = 168

const uid = Math.random().toString(36).slice(2, 8)
const rotation = ref(0)
const failedPosters = ref<Set<string | number>>(new Set())
let rafId: number | null = null

function hasPoster(item: WheelSliceItem): boolean {
  return Boolean(item.posterUrl) && !failedPosters.value.has(item.key)
}

function markPosterFailed(key: string | number) {
  const next = new Set(failedPosters.value)
  next.add(key)
  failedPosters.value = next
}

function wedgeTransform(index: number, total: number): string {
  const angle = (index + 0.5) * (360 / total)
  return `rotate(${angle.toFixed(2)} ${CX} ${CY})`
}

function canonicalSlicePath(total: number): string {
  if (total <= 1) {
    return `M ${CX} ${CY - R} A ${R} ${R} 0 1 1 ${CX} ${CY + R} A ${R} ${R} 0 1 1 ${CX} ${CY - R} Z`
  }
  const halfAngle = 180 / total
  const start = polarToCartesian(-halfAngle, R)
  const end = polarToCartesian(halfAngle, R)
  const largeArc = halfAngle * 2 > 180 ? 1 : 0
  return `M ${CX} ${CY} L ${start.x.toFixed(2)} ${start.y.toFixed(2)} A ${R} ${R} 0 ${largeArc} 1 ${end.x.toFixed(2)} ${end.y.toFixed(2)} Z`
}

function canonicalPosterBox(total: number): { x: number; y: number; width: number; height: number } {
  if (total <= 2) {
    return { x: CX - R, y: CY - R, width: R * 2, height: R }
  }
  const halfRad = (Math.PI / total)
  const chord = 2 * R * Math.sin(halfRad)
  const width = Math.max(110, Math.min(R * 2, chord + 10))
  const height = R
  return { x: CX - width / 2, y: CY - R, width, height }
}

function canonicalClapperTransform(total: number): string {
  const scale = total <= 4 ? 1.9 : total <= 8 ? 1.4 : 1.0
  const offset = 12 * scale
  return `translate(${(CX - offset).toFixed(2)}, ${(CY - 96 - offset).toFixed(2)}) scale(${scale})`
}

function canonicalLabelY(total: number): number {
  if (total <= 2) return CY - 102
  if (total <= 4) return CY - 108
  if (total <= 8) return CY - 118
  return CY - 126
}

const sliceAngle = computed(() => (props.items.length > 0 ? 360 / props.items.length : 360))

const labelFontSize = computed(() => {
  const n = props.items.length
  if (n <= 4) return 13
  if (n <= 8) return 11
  if (n <= 12) return 10
  return 8.5
})

const pillHeight = computed(() => (props.items.length <= 4 ? 22 : props.items.length <= 8 ? 18 : 15))
const labelYOffset = computed(() => (props.items.length <= 4 ? 4.5 : 3.5))

function pillWidth(label: string): number {
  const charW = labelFontSize.value * 0.62
  return Math.min(126, Math.max(44, Math.round(label.length * charW + 14)))
}

function labelPillTransform(index: number, total: number): string {
  if (total === 1) return `translate(${CX}, 112)`
  const midAngle = (index + 0.5) * (360 / total)
  const dist = total <= 4 ? 98 : total <= 8 ? 104 : 112
  const pt = polarToCartesian(midAngle, dist)
  return `translate(${pt.x.toFixed(2)}, ${pt.y.toFixed(2)})`
}

const maxChars = computed(() => {
  const n = props.items.length
  if (n <= 4) return 18
  if (n <= 8) return 15
  if (n <= 12) return 12
  return 10
})

function sliceColor(idx: number): string {
  return props.items[idx]?.color || PALETTE[idx % PALETTE.length]
}

function truncateLabel(text: string, max: number): string {
  if (text.length <= max) return text
  return text.slice(0, max - 1).trimEnd() + '…'
}

function polarToCartesian(angleDeg: number, radius: number) {
  const rad = ((angleDeg - 90) * Math.PI) / 180
  return {
    x: CX + radius * Math.cos(rad),
    y: CY + radius * Math.sin(rad),
  }
}

function slicePath(index: number, total: number): string {
  const startAngle = index * (360 / total)
  const endAngle = (index + 1) * (360 / total)
  const start = polarToCartesian(startAngle, R)
  const end = polarToCartesian(endAngle, R)
  const largeArc = endAngle - startAngle > 180 ? 1 : 0
  return `M ${CX} ${CY} L ${start.x.toFixed(2)} ${start.y.toFixed(2)} A ${R} ${R} 0 ${largeArc} 1 ${end.x.toFixed(2)} ${end.y.toFixed(2)} Z`
}

function labelTransform(index: number, total: number): string {
  const midAngle = (index + 0.5) * (360 / total) - 90
  return `rotate(${midAngle.toFixed(2)} ${CX} ${CY})`
}

function computeTargetRotation(targetIdx: number, baseRot: number, extraTurns = 6): number {
  const count = props.items.length
  if (count <= 0) return baseRot
  const anglePerSlice = 360 / count
  // Center of targetIdx slice sits at (targetIdx + 0.5) * anglePerSlice clockwise from top (0deg)
  const sliceCenter = (targetIdx + 0.5) * anglePerSlice
  const desiredMod = (360 - sliceCenter) % 360
  const currentMod = ((baseRot % 360) + 360) % 360
  let delta = desiredMod - currentMod
  if (delta < 0) delta += 360
  return baseRot + extraTurns * 360 + delta
}

const wheelStyle = computed(() => ({
  transform: `rotate(${rotation.value.toFixed(3)}deg) translateZ(0)`,
}))

function cancelAnimation() {
  if (rafId !== null) {
    window.cancelAnimationFrame(rafId)
    rafId = null
  }
}

watch(
  () => props.spinTrigger,
  (val) => {
    if (!val || props.winnerIndex === null || props.items.length === 0) return
    cancelAnimation()
    const ms =
      props.initialRemainingMs && props.initialRemainingMs > 200
        ? props.initialRemainingMs
        : props.durationMs
    const startRot = rotation.value
    const extraTurns = ms >= 3500 ? 8 : 3
    const targetRot = computeTargetRotation(props.winnerIndex, startRot, extraTurns)
    const deltaRot = targetRot - startRot
    const startTime = performance.now()

    const step = (now: number) => {
      const elapsed = now - startTime
      const t = Math.min(1, elapsed / ms)
      // Quadratic ease-out: keeps strong visible rotation through seconds 4–6
      const eased = 1 - Math.pow(1 - t, 2)
      rotation.value = startRot + deltaRot * eased
      if (t < 1) {
        rafId = window.requestAnimationFrame(step)
      } else {
        rotation.value = targetRot
        rafId = null
      }
    }

    rafId = window.requestAnimationFrame(step)
  }
)

onUnmounted(cancelAnimation)
</script>
