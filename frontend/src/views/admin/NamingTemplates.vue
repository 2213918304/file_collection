<template>
  <div class="naming-templates-page">
    <a-tabs v-model:active-key="activeTab">
      <!-- 文件命名模板 -->
      <a-tab-pane key="file" title="文件命名模板">
        <div class="tab-header">
          <a-button type="primary" @click="openModal('file')">
            <template #icon><icon-plus /></template>
            新建模板
          </a-button>
        </div>
        <a-table :columns="templateColumns" :data="fileTemplates" :loading="loading" :pagination="false">
          <template #name="{ record }">
            <a-tag v-if="record.is_system" color="blue" size="small">系统</a-tag>
            {{ record.name }}
          </template>
          <template #preview="{ record }">
            <span class="preview-text">{{ getPreview(record.rule) }}</span>
          </template>
          <template #rule="{ record }">
            <code class="rule-code">{{ record.rule }}</code>
          </template>
          <template #operations="{ record }">
            <a-space>
              <a-button type="text" size="small" @click="openModal('file', record)" :disabled="record.is_system">编辑</a-button>
              <a-popconfirm content="确定删除该模板？" @ok="deleteTemplate(record.id)" :disabled="record.is_system">
                <a-button type="text" size="small" status="danger" :disabled="record.is_system">删除</a-button>
              </a-popconfirm>
            </a-space>
          </template>
        </a-table>
      </a-tab-pane>

      <!-- 文件夹命名模板 -->
      <a-tab-pane key="folder" title="文件夹命名模板">
        <div class="tab-header">
          <a-button type="primary" @click="openModal('folder')">
            <template #icon><icon-plus /></template>
            新建模板
          </a-button>
        </div>
        <a-table :columns="templateColumns" :data="folderTemplates" :loading="loading" :pagination="false">
          <template #name="{ record }">
            <a-tag v-if="record.is_system" color="blue" size="small">系统</a-tag>
            {{ record.name }}
          </template>
          <template #preview="{ record }">
            <span class="preview-text">{{ getPreview(record.rule) }}/</span>
          </template>
          <template #rule="{ record }">
            <code class="rule-code">{{ record.rule }}</code>
          </template>
          <template #operations="{ record }">
            <a-space>
              <a-button type="text" size="small" @click="openModal('folder', record)" :disabled="record.is_system">编辑</a-button>
              <a-popconfirm content="确定删除该模板？" @ok="deleteTemplate(record.id)" :disabled="record.is_system">
                <a-button type="text" size="small" status="danger" :disabled="record.is_system">删除</a-button>
              </a-popconfirm>
            </a-space>
          </template>
        </a-table>
      </a-tab-pane>

      <!-- 打包结构 -->
      <a-tab-pane key="structure" title="打包结构">
        <div class="tab-header">
          <a-button type="primary" @click="openStructureModal()">
            <template #icon><icon-plus /></template>
            新建结构
          </a-button>
        </div>
        <a-table :columns="structureColumns" :data="structures" :loading="loading" :pagination="false">
          <template #name="{ record }">
            <a-tag v-if="record.is_system" color="blue" size="small">系统</a-tag>
            {{ record.name }}
          </template>
          <template #preview="{ record }">
            <div class="structure-preview">
              <div v-for="(node, i) in getStructurePreview(record.structure)" :key="i" 
                   class="preview-node" :style="{ paddingLeft: node.depth * 12 + 'px' }">
                <icon-folder v-if="node.type === 'folder'" class="folder-icon" />
                <icon-file v-else class="file-icon" />
                {{ node.name }}
              </div>
            </div>
          </template>
          <template #operations="{ record }">
            <a-space>
              <a-button type="text" size="small" @click="openStructureModal(record)" :disabled="record.is_system">编辑</a-button>
              <a-popconfirm content="确定删除该结构？" @ok="deleteStructure(record.id)" :disabled="record.is_system">
                <a-button type="text" size="small" status="danger" :disabled="record.is_system">删除</a-button>
              </a-popconfirm>
            </a-space>
          </template>
        </a-table>
      </a-tab-pane>
    </a-tabs>

    <!-- 模板编辑弹窗 -->
    <a-modal v-model:visible="showModal" :title="editingTemplate ? '编辑模板' : '新建模板'" @before-ok="saveTemplate" :ok-loading="saving">
      <a-form :model="templateForm" layout="vertical">
        <a-form-item label="模板名称" required>
          <a-input v-model="templateForm.name" placeholder="如：标准学号姓名格式" />
        </a-form-item>
        <a-form-item label="描述">
          <a-input v-model="templateForm.description" placeholder="可选" />
        </a-form-item>
        <a-form-item label="命名规则">
          <NamingRuleBuilder v-model="templateForm.rule" :show-template-select="false" :show-save-template="false" />
        </a-form-item>
      </a-form>
    </a-modal>

    <!-- 打包结构编辑弹窗 -->
    <a-modal v-model:visible="showStructureModal" :title="editingStructure ? '编辑结构' : '新建结构'" @before-ok="saveStructure" :ok-loading="saving" width="600px">
      <a-form :model="structureForm" layout="vertical">
        <a-form-item label="结构名称" required>
          <a-input v-model="structureForm.name" placeholder="如：按班级分类" />
        </a-form-item>
        <a-form-item label="描述">
          <a-input v-model="structureForm.description" placeholder="可选" />
        </a-form-item>
        <a-form-item label="目录结构">
          <div class="structure-builder">
            <div v-for="(layer, index) in structureLayers" :key="index" class="layer-item">
              <div class="layer-header">
                <span class="layer-label">第 {{ index + 1 }} 层</span>
                <a-radio-group v-model="layer.type" size="small">
                  <a-radio value="folder">文件夹</a-radio>
                  <a-radio value="file" :disabled="index < structureLayers.length - 1">文件</a-radio>
                </a-radio-group>
                <a-button v-if="index > 0" type="text" status="danger" size="small" @click="removeLayer(index)">
                  <template #icon><icon-delete /></template>
                </a-button>
              </div>
              <a-select v-model="layer.rule" placeholder="选择命名规则" allow-clear>
                <a-option :value="null">使用任务默认规则</a-option>
                <a-optgroup label="常用组合">
                  <a-option value="{class}">班级</a-option>
                  <a-option value="{student_id}_{name}">学号_姓名</a-option>
                  <a-option value="{class}_{student_id}_{name}">班级_学号_姓名</a-option>
                  <a-option value="{slot}">槽位名</a-option>
                </a-optgroup>
              </a-select>
            </div>
            <a-button type="dashed" long @click="addLayer" size="small">
              <template #icon><icon-plus /></template>
              添加层级
            </a-button>
          </div>
        </a-form-item>
      </a-form>
    </a-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, reactive, onMounted } from 'vue'
import namingApi, { NamingTemplate, PackageStructure, StructureNode } from '../../api/naming'
import { Message } from '@arco-design/web-vue'
import NamingRuleBuilder from '../../components/NamingRuleBuilder.vue'

const loading = ref(false)
const saving = ref(false)
const activeTab = ref('file')
const templates = ref<NamingTemplate[]>([])
const structures = ref<PackageStructure[]>([])

const showModal = ref(false)
const showStructureModal = ref(false)
const editingTemplate = ref<NamingTemplate | null>(null)
const editingStructure = ref<PackageStructure | null>(null)
const currentType = ref<'file' | 'folder'>('file')

const templateForm = reactive({
  name: '',
  description: '',
  rule: '{student_id}_{name}'
})

const structureForm = reactive({
  name: '',
  description: ''
})

interface Layer {
  type: 'folder' | 'file'
  rule: string | null
}

const structureLayers = ref<Layer[]>([
  { type: 'folder', rule: '{class}_{student_id}_{name}' },
  { type: 'file', rule: null }
])

const fileTemplates = computed(() => templates.value.filter(t => t.template_type === 'file'))
const folderTemplates = computed(() => templates.value.filter(t => t.template_type === 'folder'))

const templateColumns = [
  { title: '名称', slotName: 'name', width: 180 },
  { title: '预览', slotName: 'preview' },
  { title: '规则', slotName: 'rule', width: 200 },
  { title: '操作', slotName: 'operations', width: 120 }
]

const structureColumns = [
  { title: '名称', slotName: 'name', width: 180 },
  { title: '结构预览', slotName: 'preview' },
  { title: '描述', dataIndex: 'description' },
  { title: '操作', slotName: 'operations', width: 120 }
]

const sampleData: Record<string, string> = {
  class: '计算机1班',
  student_id: '2024001',
  name: '张三',
  task: '实验报告',
  slot: '报告',
  original: '我的文件'
}

function getPreview(rule: string): string {
  if (!rule) return ''
  let result = rule
  for (const [key, value] of Object.entries(sampleData)) {
    result = result.replace(new RegExp(`\\{${key}\\}`, 'g'), value)
  }
  return result
}

interface PreviewNode {
  type: 'folder' | 'file'
  name: string
  depth: number
}

function getStructurePreview(structure: StructureNode[]): PreviewNode[] {
  const result: PreviewNode[] = []
  
  function traverse(nodes: StructureNode[], depth: number) {
    for (const node of nodes) {
      const name = node.rule ? getPreview(node.rule) : (node.type === 'file' ? '文件名.pdf' : '文件夹')
      result.push({ type: node.type, name: node.type === 'file' ? name + '.pdf' : name, depth })
      if (node.children) {
        traverse(node.children, depth + 1)
      }
    }
  }
  
  traverse(structure, 0)
  return result
}

function openModal(type: 'file' | 'folder', template?: NamingTemplate) {
  currentType.value = type
  if (template) {
    editingTemplate.value = template
    templateForm.name = template.name
    templateForm.description = template.description || ''
    templateForm.rule = template.rule
  } else {
    editingTemplate.value = null
    templateForm.name = ''
    templateForm.description = ''
    templateForm.rule = type === 'file' ? '{student_id}_{name}' : '{class}'
  }
  showModal.value = true
}

function openStructureModal(structure?: PackageStructure) {
  if (structure) {
    editingStructure.value = structure
    structureForm.name = structure.name
    structureForm.description = structure.description || ''
    structureLayers.value = parseStructure(structure.structure)
  } else {
    editingStructure.value = null
    structureForm.name = ''
    structureForm.description = ''
    structureLayers.value = [
      { type: 'folder', rule: '{class}_{student_id}_{name}' },
      { type: 'file', rule: null }
    ]
  }
  showStructureModal.value = true
}

function parseStructure(structure: StructureNode[]): Layer[] {
  const layers: Layer[] = []
  let current = structure
  while (current && current.length > 0) {
    const node = current[0]
    layers.push({ type: node.type, rule: node.rule || null })
    current = node.children || []
  }
  return layers.length > 0 ? layers : [{ type: 'file', rule: null }]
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

function addLayer() {
  const fileIndex = structureLayers.value.findIndex(l => l.type === 'file')
  if (fileIndex >= 0) {
    structureLayers.value.splice(fileIndex, 0, { type: 'folder', rule: null })
  } else {
    structureLayers.value.push({ type: 'folder', rule: null })
  }
}

function removeLayer(index: number) {
  structureLayers.value.splice(index, 1)
}

async function saveTemplate(done: (closed: boolean) => void) {
  if (!templateForm.name || !templateForm.rule) {
    Message.warning('请填写名称和规则')
    done(false)
    return
  }
  
  saving.value = true
  try {
    const data = {
      name: templateForm.name,
      description: templateForm.description,
      template_type: currentType.value,
      rule: templateForm.rule
    }
    
    if (editingTemplate.value) {
      await namingApi.updateTemplate(editingTemplate.value.id, data)
      Message.success('更新成功')
    } else {
      await namingApi.createTemplate(data)
      Message.success('创建成功')
    }
    await loadData()
    done(true)
  } catch (e: any) {
    Message.error(e.error?.message || '操作失败')
    done(false)
  } finally {
    saving.value = false
  }
}

async function saveStructure(done: (closed: boolean) => void) {
  if (!structureForm.name) {
    Message.warning('请填写名称')
    done(false)
    return
  }
  
  saving.value = true
  try {
    const data = {
      name: structureForm.name,
      description: structureForm.description,
      structure: layersToStructure(structureLayers.value)
    }
    
    if (editingStructure.value) {
      await namingApi.updateStructure(editingStructure.value.id, data)
      Message.success('更新成功')
    } else {
      await namingApi.createStructure(data)
      Message.success('创建成功')
    }
    await loadData()
    done(true)
  } catch (e: any) {
    Message.error(e.error?.message || '操作失败')
    done(false)
  } finally {
    saving.value = false
  }
}

async function deleteTemplate(id: number) {
  try {
    await namingApi.deleteTemplate(id)
    Message.success('删除成功')
    await loadData()
  } catch (e: any) {
    Message.error(e.error?.message || '删除失败')
  }
}

async function deleteStructure(id: number) {
  try {
    await namingApi.deleteStructure(id)
    Message.success('删除成功')
    await loadData()
  } catch (e: any) {
    Message.error(e.error?.message || '删除失败')
  }
}

async function loadData() {
  loading.value = true
  try {
    const [tpls, structs] = await Promise.all([
      namingApi.getTemplates(),
      namingApi.getStructures()
    ])
    templates.value = tpls
    structures.value = structs
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.naming-templates-page {
  padding: 16px;
}

.tab-header {
  margin-bottom: 16px;
  display: flex;
  justify-content: flex-end;
}

.preview-text {
  font-family: monospace;
  color: rgb(var(--primary-6));
}

.rule-code {
  font-size: 12px;
  background: var(--color-fill-2);
  padding: 2px 6px;
  border-radius: 3px;
}

.structure-preview {
  font-family: monospace;
  font-size: 12px;
}

.preview-node {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 2px 0;
}

.folder-icon {
  color: rgb(var(--warning-6));
}

.file-icon {
  color: var(--color-text-3);
}

.structure-builder {
  border: 1px solid var(--color-border);
  border-radius: 6px;
  padding: 12px;
  background: var(--color-fill-1);
}

.layer-item {
  margin-bottom: 12px;
  padding: 10px;
  background: var(--color-bg-2);
  border-radius: 4px;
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

.layer-item :deep(.arco-select) {
  width: 100%;
}
</style>
