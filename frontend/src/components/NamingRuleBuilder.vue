<template>
  <div class="naming-rule-builder">
    <!-- 模板选择 -->
    <div class="template-select" v-if="showTemplateSelect">
      <a-select 
        v-model="selectedTemplateId" 
        placeholder="选择预设模板或自定义"
        allow-clear
        @change="onTemplateSelect"
      >
        <a-option :value="0">自定义规则</a-option>
        <a-optgroup label="系统模板">
          <a-option v-for="t in systemTemplates" :key="t.id" :value="t.id">
            {{ t.name }}
          </a-option>
        </a-optgroup>
        <a-optgroup v-if="userTemplates.length" label="我的模板">
          <a-option v-for="t in userTemplates" :key="t.id" :value="t.id">
            {{ t.name }}
          </a-option>
        </a-optgroup>
      </a-select>
    </div>

    <!-- 预览 -->
    <div class="naming-preview">
      <span class="preview-label">预览：</span>
      <span class="preview-text">{{ previewText }}{{ showExtension ? '.pdf' : '' }}</span>
    </div>

    <!-- 规则构建器 -->
    <div class="naming-parts">
      <a-tag 
        v-for="(part, index) in parts" 
        :key="index"
        :color="part.type === 'variable' ? 'arcoblue' : 'gray'"
        closable
        @close="removePart(index)"
        class="naming-tag"
      >
        {{ part.type === 'variable' ? getVariableLabel(part.value) : `"${part.value}"` }}
      </a-tag>
      
      <a-dropdown trigger="click">
        <a-button size="small" type="primary">
          <template #icon><icon-plus /></template>添加
        </a-button>
        <template #content>
          <a-dgroup title="变量">
            <a-doption v-for="v in allVariables" :key="v.name" @click="addVariable(v.name)">
              <div class="var-option">
                <span>{{ v.label }}</span>
                <span class="var-hint">{{ '{' + v.name + '}' }}</span>
              </div>
            </a-doption>
          </a-dgroup>
          <a-dgroup title="分隔符">
            <a-doption @click="addSeparator('_')">下划线 _</a-doption>
            <a-doption @click="addSeparator('-')">横线 -</a-doption>
            <a-doption @click="addSeparator('.')">点 .</a-doption>
            <a-doption @click="addSeparator(' ')">空格</a-doption>
          </a-dgroup>
          <a-dgroup title="自定义文本">
            <div class="custom-input">
              <a-input 
                v-model="customText" 
                placeholder="输入文本" 
                size="small"
                @keyup.enter="addCustomText"
                @click.stop
              />
              <a-button size="small" type="primary" @click.stop="addCustomText">添加</a-button>
            </div>
          </a-dgroup>
        </template>
      </a-dropdown>
    </div>

    <!-- 保存为模板 -->
    <div class="save-template" v-if="showSaveTemplate && parts.length > 0">
      <a-link @click="showSaveModal = true">
        <icon-save /> 保存为模板
      </a-link>
    </div>

    <!-- 保存模板弹窗 -->
    <a-modal v-model:visible="showSaveModal" title="保存为模板" @ok="saveAsTemplate" :ok-loading="saving">
      <a-form :model="saveForm" layout="vertical">
        <a-form-item label="模板名称" required>
          <a-input v-model="saveForm.name" placeholder="如：标准学号姓名格式" />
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
import namingApi, { NamingTemplate, NamingVariable } from '../api/naming'
import { Message } from '@arco-design/web-vue'

interface NamingPart {
  type: 'variable' | 'text'
  value: string
}

const props = withDefaults(defineProps<{
  modelValue: string
  templateType?: 'file' | 'folder'
  showTemplateSelect?: boolean
  showSaveTemplate?: boolean
  showExtension?: boolean
}>(), {
  templateType: 'file',
  showTemplateSelect: true,
  showSaveTemplate: true,
  showExtension: true
})

const emit = defineEmits<{
  (e: 'update:modelValue', value: string): void
}>()

const templates = ref<NamingTemplate[]>([])
const variables = ref<{ builtin: NamingVariable[], custom: NamingVariable[] }>({ builtin: [], custom: [] })
const selectedTemplateId = ref<number>(0)
const parts = ref<NamingPart[]>([])
const customText = ref('')
const showSaveModal = ref(false)
const saving = ref(false)
const saveForm = ref({ name: '', description: '' })

const systemTemplates = computed(() => 
  templates.value.filter(t => t.is_system && t.template_type === props.templateType)
)
const userTemplates = computed(() => 
  templates.value.filter(t => !t.is_system && t.template_type === props.templateType)
)

const allVariables = computed(() => [...variables.value.builtin, ...variables.value.custom])

const sampleData: Record<string, string> = {
  class: '计算机1班',
  student_id: '2024001',
  name: '张三',
  task: '实验报告',
  date: '20241229',
  slot: '报告',
  original: '我的文件',
  ext: '.pdf'
}

const previewText = computed(() => {
  return parts.value.map(p => {
    if (p.type === 'variable') {
      return sampleData[p.value] || `{${p.value}}`
    }
    return p.value
  }).filter(v => v).join('')
})

// 同步 parts 到 modelValue
watch(parts, () => {
  const rule = parts.value.map(p => {
    if (p.type === 'variable') return `{${p.value}}`
    return p.value
  }).join('')
  emit('update:modelValue', rule)
}, { deep: true })

// 从 modelValue 解析 parts
function parseRule(rule: string): NamingPart[] {
  if (!rule) return []
  const result: NamingPart[] = []
  const regex = /\{([^}]+)\}|([^{}]+)/g
  let match
  while ((match = regex.exec(rule)) !== null) {
    if (match[1]) {
      result.push({ type: 'variable', value: match[1] })
    } else if (match[2]) {
      result.push({ type: 'text', value: match[2] })
    }
  }
  return result
}

function getVariableLabel(name: string) {
  const v = allVariables.value.find(v => v.name === name)
  return v ? v.label : name
}

function addVariable(name: string) {
  parts.value.push({ type: 'variable', value: name })
}

function addSeparator(sep: string) {
  parts.value.push({ type: 'text', value: sep })
}

function addCustomText() {
  if (customText.value.trim()) {
    parts.value.push({ type: 'text', value: customText.value.trim() })
    customText.value = ''
  }
}

function removePart(index: number) {
  parts.value.splice(index, 1)
}

function onTemplateSelect(id: number) {
  if (id === 0) {
    // 自定义，清空
    parts.value = []
  } else {
    const template = templates.value.find(t => t.id === id)
    if (template) {
      parts.value = parseRule(template.rule)
    }
  }
}

async function saveAsTemplate() {
  if (!saveForm.value.name) {
    Message.warning('请输入模板名称')
    return
  }
  
  saving.value = true
  try {
    const rule = parts.value.map(p => {
      if (p.type === 'variable') return `{${p.value}}`
      return p.value
    }).join('')
    
    await namingApi.createTemplate({
      name: saveForm.value.name,
      description: saveForm.value.description,
      template_type: props.templateType,
      rule
    })
    
    Message.success('模板保存成功')
    showSaveModal.value = false
    saveForm.value = { name: '', description: '' }
    
    // 刷新模板列表
    templates.value = await namingApi.getTemplates(props.templateType)
  } catch (e: any) {
    Message.error(e.error?.message || '保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  try {
    const [tpls, vars] = await Promise.all([
      namingApi.getTemplates(props.templateType),
      namingApi.getVariables()
    ])
    templates.value = tpls
    variables.value = vars
    
    // 添加自定义字段到示例数据
    vars.custom.forEach(v => {
      sampleData[v.name] = `${v.label}示例`
    })
    
    // 初始化 parts
    if (props.modelValue) {
      parts.value = parseRule(props.modelValue)
    }
  } catch (e) {
    console.error('加载命名模板失败', e)
  }
})

// 监听外部 modelValue 变化
watch(() => props.modelValue, (newVal) => {
  const currentRule = parts.value.map(p => {
    if (p.type === 'variable') return `{${p.value}}`
    return p.value
  }).join('')
  
  if (newVal !== currentRule) {
    parts.value = parseRule(newVal)
  }
})
</script>

<style scoped>
.naming-rule-builder {
  border: 1px solid var(--color-border);
  border-radius: 6px;
  padding: 12px;
  background: var(--color-fill-1);
}

.template-select {
  margin-bottom: 12px;
}

.template-select :deep(.arco-select) {
  width: 100%;
}

.naming-preview {
  margin-bottom: 12px;
  padding: 10px 12px;
  background: var(--color-bg-2);
  border-radius: 4px;
}

.preview-label {
  color: var(--color-text-3);
  margin-right: 8px;
  font-size: 13px;
}

.preview-text {
  font-family: monospace;
  color: rgb(var(--primary-6));
  font-weight: 500;
  font-size: 14px;
}

.naming-parts {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  min-height: 36px;
  padding: 8px;
  background: var(--color-bg-2);
  border-radius: 4px;
}

.naming-tag {
  cursor: default;
}

.var-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  gap: 12px;
}

.var-hint {
  color: var(--color-text-4);
  font-size: 12px;
  font-family: monospace;
}

.custom-input {
  padding: 8px 12px;
  display: flex;
  gap: 8px;
}

.custom-input :deep(.arco-input-wrapper) {
  width: 120px;
}

.save-template {
  margin-top: 10px;
  text-align: right;
}

.save-template :deep(.arco-link) {
  font-size: 12px;
}

@media (max-width: 768px) {
  .naming-rule-builder {
    padding: 10px;
  }
  
  .naming-parts {
    padding: 6px;
  }
  
  .custom-input {
    flex-direction: column;
    gap: 6px;
  }
  
  .custom-input :deep(.arco-input-wrapper) {
    width: 100%;
  }
}
</style>
