<script setup lang="ts">
import 'gridstack/dist/gridstack.min.css'
import { GridStack, type GridItemHTMLElement, type GridStackNode } from 'gridstack'
import { nextTick, onActivated, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { DashboardWidget, WidgetLayoutPatchItem } from '../types'
import WidgetShell from './WidgetShell.vue'

interface Props {
  widgets: DashboardWidget[]
  editMode: boolean
  globalFilterVersion: number
  cellHeight?: number
  margin?: number
}

const props = withDefaults(defineProps<Props>(), {
  cellHeight: 92,
  margin: 12,
})

const emit = defineEmits<{
  layoutChange: [items: WidgetLayoutPatchItem[]]
  editWidget: [widget: DashboardWidget]
  removeWidget: [widget: DashboardWidget]
}>()

const gridEl = ref<HTMLElement | null>(null)
let grid: GridStack | null = null
let layoutDebounceTimer: number | undefined

function collectLayoutItems(): WidgetLayoutPatchItem[] {
  if (!grid) return []
  return grid.engine.nodes
    .filter((node) => node.id !== undefined)
    .map((node: GridStackNode, index: number) => ({
      widget_id: Number(node.id),
      layout: {
        x: node.x ?? 0,
        y: node.y ?? 0,
        w: node.w ?? 4,
        h: node.h ?? 3,
        minW: node.minW ?? 2,
        minH: node.minH ?? 2,
      },
      sort_order: index,
    }))
}

function scheduleLayoutEmit() {
  if (!grid || grid.getColumn() !== 12) return
  window.clearTimeout(layoutDebounceTimer)
  layoutDebounceTimer = window.setTimeout(() => {
    if (!grid || grid.getColumn() !== 12) return
    const items = collectLayoutItems()
    if (items.length > 0) {
      emit('layoutChange', items)
    }
  }, 350)
}

onMounted(() => {
  if (!gridEl.value) return
  grid = GridStack.init(
    {
      column: 12,
      columnOpts: {
        breakpointForWindow: true,
        columnMax: 12,
        layout: 'compact',
        breakpoints: [
          { w: 1023, c: 6 },
          { w: 767, c: 1 },
        ],
      },
      cellHeight: props.cellHeight,
      margin: props.margin,
      mode: 'top',
      animate: true,
      staticGrid: !props.editMode,
      draggable: { handle: '.widget-drag-handle' },
      resizable: { handles: 'se, sw, ne, nw, e, w, s, n' },
    },
    gridEl.value,
  )
  if (!grid) return

  grid.on('dragstop resizestop', () => {
    scheduleLayoutEmit()
  })
})

onActivated(() => {
  grid?.onResize()
})

watch(
  () => props.editMode,
  (isEdit) => {
    grid?.setStatic(!isEdit)
  },
)

watch(
  () => props.widgets.map((w) => w.id),
  async (newIds, oldIds = []) => {
    if (!grid) return

    const newSet = new Set(newIds)
    // Remove do motor GridStack os nós que saíram do array antes do Vue removê-los do DOM.
    for (const oldId of oldIds) {
      if (!newSet.has(oldId)) {
        const el = gridEl.value?.querySelector(`[gs-id="${oldId}"]`) as GridItemHTMLElement | null
        if (el) {
          grid.removeWidget(el, false, false)
        }
      }
    }

    await nextTick()

    const existingEngineIds = new Set(grid.engine.nodes.map((n) => Number(n.id)))
    for (const id of newIds) {
      if (!existingEngineIds.has(id)) {
        const el = gridEl.value?.querySelector(`[gs-id="${id}"]`) as GridItemHTMLElement | null
        if (el) {
          grid.makeWidget(el)
        }
      }
    }
  },
)

onBeforeUnmount(() => {
  window.clearTimeout(layoutDebounceTimer)
  grid?.destroy(false)
  grid = null
})
</script>

<template>
  <div ref="gridEl" class="grid-stack">
    <div
      v-for="widget in widgets"
      :key="widget.id"
      class="grid-stack-item"
      :gs-id="String(widget.id)"
      :gs-x="widget.layout.x"
      :gs-y="widget.layout.y"
      :gs-w="widget.layout.w"
      :gs-h="widget.layout.h"
      :gs-min-w="widget.layout.minW"
      :gs-min-h="widget.layout.minH"
    >
      <div class="grid-stack-item-content">
        <WidgetShell
          :widget="widget"
          :edit-mode="editMode"
          :global-filter-version="globalFilterVersion"
          @edit="emit('editWidget', $event)"
          @remove="emit('removeWidget', $event)"
        />
      </div>
    </div>
  </div>
</template>

<style>
.grid-stack > .grid-stack-item > .grid-stack-item-content {
  overflow: visible;
}

.grid-stack-placeholder > .placeholder-content {
  border: 2px dashed rgba(28, 50, 148, 0.45) !important;
  background-color: rgba(28, 50, 148, 0.06) !important;
  border-radius: 1rem;
}
</style>
