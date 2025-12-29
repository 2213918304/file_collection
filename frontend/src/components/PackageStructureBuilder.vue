<template>
  <div class="package-structure-builder">
    <!-- 预设选择 -->
    <div class="structure-select">
      <a-select 
        v-model="selectedStructureId" 
        placeholder="选择打包结构"
        @change="onStructureSelect"
      >
        <a-optgroup label="系统预设">
          <a-option v-for="s in systemStructures" :key="s.id" :value="s.id">
            {{ s.name }} - {{ s.description }}
          </a-option>
        </a-optgroup>
        <a-optgroup v-if="userStructures.length" label="我的结构">
          <a-option v-for="s in userStructures" :key="s.id" :value="s.id">
            {{ s.name }}
          </a-option>
        </a-optgroup>
        <a-option :value="-1">自定义结构...</a-option>
      </a-select>
    </div>

    <!-- 结构预览 -->
    <div class="structure-preview">
      <div class="preview-title">
        <icon-folder /> 打包结构预览
      </div>
      <div class="tree-preview">
        <div v-for="(node, i) in previewTree" :key="i" class="tree-node" :style="{ paddingLeft: node.depth * 16 + 'px' }">
          <icon-folder v-if="node.type === 'folder'" class="node-icon folder" />
          <icon-file v-else class="node-icon file" />
          <span class="node-name">{{ node.name }}</span>
        </div>
      </div>
    </div>

    <!-- 自定义结构编辑器 -->
    <div v-if="selectedStructureId === -1" class="custom-editor">
      <div class="editor-header">
        <span>自定义结构</span>
        <a-button size="small" type="primary" @click="addRootFolder">
          <template #icon><icon-plus /></template>添加层级
        </a-button>
      </div>
      
      <div class="structure-layers">
        <div v-for="(layer, index) in customLayers" :key="index" class="layer-item">
          <div class="layer-header">
            <span class="layer-label">第 {{ index + 1 }} 层</span>
            <a-radio-group v-model="layer.type" size="small">
              <a-radio value="folder">文件夹</a-radio>
              <a-radio value="file" :disabled="index < customLayers.length - 1">文件</a-radio>
            </a-radio-group>
            <a-button v-if="index > 0" type="text" status="danger" size="small" @click="removeLayer(index)">
              <template #icon><icon-delete /></template>
            </a-button>
          </div>
          <div class="layer-rule">
            <span class="rule-label">命名规则：</span>
            <a-select v-model="layer.rule" placeholder="选择命名规则" allow-clear style="flex: 1">
              <a-option :value="null">使用任务默认规则</a-option>
              <a-optgroup label="变量">
                <a-option v-for="v in allVariables" :key="v.name" :value="`{${v.name}}`">
                  {{ v.label }}
                </a-option>
              </a-optgroup>
              <a-optgroup label="组合">
                <a-option value="{class}">班级</a-option>
                <a-option value="{student_id}_{name}">学号_姓名</a-option>
                <a-option value="{class}_{student_id}_{name}">班级_学号_姓名</a-option>
                <a-option value="{slot}">槽位名</a-option>
              </a-optgroup>
            </a-select>
          </div>
        </div>
      </div>
      
      <div class="save-structure">
        <a-link @click="showSaveModal = true">
          <icon-save /> 保存为结构模板
        </a-link>
      </div>
    </div>

    <!-- 保存结构弹窗 -->
    <a-modal v-model:visible="showSaveModal" title="保存打包结构" @ok="saveStructure" :ok-loading="saving">
      <a-form :model="saveForm" layout="vertical">
        <a-form-item label="结构名称" required>
          <a-input v-model="saveForm.name" placeholder="如：按班级分类" />
        </a-form-item>
        <a-form-item label="描述">
          <a-input v-model="saveForm.description" placeholder="可选" />
        </a-form-item>
      </a-form>
    </a-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import namingApi, { PackageStructure, StructureNode, NamingVariable } from '../api/naming'
import { Message } from '@arco-design/web-vue'

interface Layer {
  type: 'folder' | 'file'
  rule: string | null
}

interface TreeNode {
  type: 'folder' | 'file'
  name: string
  depth: number
}

const props = defineProps<{
  modelValue?: number | null
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', value: number | null): void
  (e: 'change', structure: StructureNode[]): void
}>()

const structures = ref<PackageStructure[]>([])
const variables = ref<{ builtin: NamingVariable[], custom: NamingVariable[] }>({ builtin: [], custom: [] })
const selectedStructureId = ref<number | null>(null)
const customLayers = ref<Layer[]>([
  { type: 'folder', rule: '{class}_{student_id}_{name}' },
  { type: 'file', rule: null }
])
const showSaveModal = ref(false)
const saving = ref(false)
const saveForm = ref({ name: '', description: '' })

const systemStructures = computed(() => structures.value.filter(s => s.is_system))
const userStructures = computed(() => structures.value.filter(s => !s.is_system))
const allVariables = computed(() => [...variables.value.builtin, ...variables.value.custom])

const sampleData: Record<string, string> = {
  class: '计算机1班',
  student_id: '2024001',
  name: '张三',
  task: '实验报告',
  slot: '报告',
  original: '我的文件'
}

// 生成预览树
const previewTree = computed((): TreeNode[] => {
  const result: TreeNode[] = []
  
  let currentStructure: StructureNode[]
  if (selectedStructureId.value === -1) {
    // 自定义结构
    currentStructure = layersToStructure(customLayers.value)
  } else if (selectedStructureId.value) {
    const s = structures.value.find(s => s.id === selectedStructureId.value)
    currentStructure = s?.structure || []
  } else {
    return [{ type: 'file', name: '文件名.pdf', depth: 0 }]
  }
  
  function traverse(nodes: StructureNode[], depth: number) {
    for (const node of nodes) {
      const name = applyRule(node.rule, node.type)
      result.push({ type: node.type, name, depth })
      if (node.children) {
        traverse(node.children, depth + 1)
      }
    }
  }
  
  traverse(currentStructure, 0)
  return result
})

function applyRule(rule: string | null | undefined, type: 'folder' | 'file'): string {
  if (!rule) {
    return type === 'file' ? '班级_学号_姓名.pdf' : '文件夹'
  }
  
  let result = rule
  for (const [key, value] of Object.entries(sampleData)) {
    result = result.replace(new RegExp(`\\{${key}\\}`, 'g'), value)
  }
  
  if (type === 'file' && !result.includes('.')) {
    result += '.pdf'
  }
  
  return result
}

function layersToStructure(layers: Layer[]): StructureNode[] {
  if (layers.length === 0) return []
  
  const buildNode = (index: number): StructureNode => {
    const layer = layers[index]
    const node: StructureNode = {
      type: layer.type,
      rule: layer.rule
    }
    
    if (layer.type === 'folder' && index < layers.length - 1) {
      node.children = [buildNode(index + 1)]
    }
    
    return node
  }
  
  return [buildNode(0)]
}

function onStructureSelect(id: number) {
  emit('update:modelValue', id === -1 ? null : id)
  
  if (id === -1) {
    // 自定义
    emit('change', layersToStructure(customLayers.value))
  } else {
    const s = structures.value.find(s => s.id === id)
    if (s) {
      emit('change', s.structure)
    }
  }
}

function addRootFolder() {
  // 在文件之前插入文件夹
  const fileIndex = customLayers.value.findIndex(l => l.type === 'file')
  if (fileIndex >= 0) {
    customLayers.value.splice(fileIndex, 0, { type: 'folder', rule: null })
  } else {
    customLayers.value.push({ type: 'folder', rule: null })
  }
}

function removeLayer(index: number) {
  customLayers.value.splice(index, 1)
}

// 监听自定义层级变化
watch(customLayers, () => {
  if (selectedStructureId.value === -1) {
    emit('change', layersToStructure(customLayers.value))
  }
}, { deep: true })

async function saveStructure() {
  if (!saveForm.value.name) {
    Message.warning('请输入结构名称')
    return
  }
  
  saving.value = true
  try {
    await namingApi.createStructure({
      name: saveForm.value.name,
      description: saveForm.value.description,
      structure: layersToStructure(customLayers.value)
    })
    
    Message.success('结构保存成功')
    showSaveModal.value = false
    saveForm.value = { name: '', description: '' }
    
    structures.value = await namingApi.getStructures()
  } catch (e: any) {
    Message.error(e.error?.message || '保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  try {
    const [structs, vars] = await Promise.all([
      namingApi.getStructures(),
      namingApi.getVariables()
    ])
    structures.value = structs
    variables.value = vars
    
    // 默认选择第一个
    if (props.modelValue) {
      selectedStructureId.value = props.modelValue
    } else if (structs.length > 0) {
      selectedStructureId.value = structs[0].id
      emit('update:modelValue', structs[0].id)
      emit('change', structs[0].structure)
    }
  } catch (e) {
    console.error('加载打包结构失败', e)
  }
})
</script>

<style scoped>
.package-structure-builder {
  border: 1px solid var(--color-border);
  border-radius: 6px;
  padding: 12px;
  background: var(--color-fill-1);
}

.structure-select {
  margin-bottom: 12px;
}

.structure-select :deep(.arco-select) {
  width: 100%;
}

.structure-preview {
  background: var(--color-bg-2);
  border-radius: 4px;
  padding: 12px;
  margin-bottom: 12px;
}

.preview-title {
  font-size: 13px;
  color: var(--color-text-2);
  margin-bottom: 8px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.tree-preview {
  font-family: monospace;
  font-size: 13px;
}

.tree-node {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 0;
}

.node-icon {
  font-size: 14px;
}

.node-icon.folder {
  color: rgb(var(--warning-6));
}

.node-icon.file {
  color: var(--color-text-3);
}

.node-name {
  color: var(--color-text-1);
}

.custom-editor {
  border-top: 1px solid var(--color-border-2);
  padding-top: 12px;
}

.editor-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  font-size: 13px;
  color: var(--color-text-2);
}

.structure-layers {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.layer-item {
  background: var(--color-bg-2);
  border-radius: 4px;
  padding: 10px;
}

.layer-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.layer-label {
  font-size: 12px;
  color: var(--color-text-3);
  min-width: 50px;
}

.layer-rule {
  display: flex;
  align-items: center;
  gap: 8px;
}

.rule-label {
  font-size: 12px;
  color: var(--color-text-3);
  white-space: nowrap;
}

.save-structure {
  margin-top: 12px;
  text-align: right;
}

.save-structure :deep(.arco-link) {
  font-size: 12px;
}

@media (max-width: 768px) {
  .layer-header {
    flex-wrap: wrap;
  }
  
  .layer-rule {
    flex-direction: column;
    align-items: flex-start;
  }
  
  .layer-rule :deep(.arco-select) {
    width: 100%;
  }
}
</style>
