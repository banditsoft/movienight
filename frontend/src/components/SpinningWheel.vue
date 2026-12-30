<template>
  <div class="relative flex flex-col items-center select-none">
    <!-- Top pointer indicator -->
    <div class="relative z-10 -mb-3 flex flex-col items-center pointer-events-none">
      <div
        class="w-0 h-0 border-l-[12px] border-l-transparent border-r-[12px] border-r-transparent border-t-[20px] border-t-amber-400 drop-shadow-[0_2px_6px_rgba(251,191,36,0.6)]"
      />
    </div>

    <!-- SVG Wheel -->
    <div class="relative w-72 h-72 sm:w-80 sm:h-80 md:w-96 md:h-96">
      <svg
        viewBox="0 0 360 360"
        class="w-full h-full drop-shadow-2xl"
        :style="wheelStyle"
      >
        <defs>
          <filter id="wheelShadow" x="-10%" y="-10%" width="120%" height="120%">
            <feDropShadow dx="0" dy="0" stdDeviation="3" flood-color="#000" flood-opacity="0.35" />
          </filter>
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
          <text
            x="180"
            y="112"
            text-anchor="middle"
            fill="#ffffff"
            font-size="16"
            font-weight="700"
          >
            {{ truncateLabel(items[0].label, 22) }}
          </text>
        </g>

        <!-- Multiple slices -->
        <g v-else>
          <g v-for="(item, idx) in items" :key="item.key">
            <path
              :d="slicePath(idx, items.length)"
              :fill="sliceColor(idx)"
              stroke="#0f172a"
              stroke-width="2"
            />
            <g :transform="labelTransform(idx, items.length)">
              <text
                x="105"
                y="4"
                text-anchor="middle"
                fill="#ffffff"
                :font-size="labelFontSize"
                font-weight="700"
                style="text-shadow: 0 1px 3px rgba(0, 0, 0, 0.75)"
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
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'

export interface WheelSliceItem {
  key: string | number
  label: string
  sublabel?: string
  color?: string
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
    durationMs: 4500,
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

const rotation = ref(0)
const isAnimating = ref(false)
const activeDuration = ref(props.durationMs)

const sliceAngle = computed(() => (props.items.length > 0 ? 360 / props.items.length : 360))

const labelFontSize = computed(() => {
  const n = props.items.length
  if (n <= 4) return 14
  if (n <= 8) return 12
  if (n <= 12) return 10.5
  return 9
})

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
  transform: `rotate(${rotation.value}deg)`,
  transition: isAnimating.value
    ? `transform ${activeDuration.value}ms cubic-bezier(0.12, 0.85, 0.16, 1)`
    : 'none',
}))

watch(
  () => props.spinTrigger,
  (val) => {
    if (!val || props.winnerIndex === null || props.items.length === 0) return
    const ms =
      props.initialRemainingMs && props.initialRemainingMs > 200
        ? props.initialRemainingMs
        : props.durationMs
    activeDuration.value = ms
    isAnimating.value = true
    const extraTurns = ms >= 2500 ? 6 : 3
    rotation.value = computeTargetRotation(props.winnerIndex, rotation.value, extraTurns)
  }
)
</script>
