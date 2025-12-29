<template>
  <a-card title="自定义字段">
    <template #extra>
      <a-button type="primary" @click="showModal = true">
        <template #icon><icon-plus /></template>
        添加字段
      </a-button>
    </template>
    
    <a-alert style="margin-bottom: 16px">
      自定义字段可用于学生注册时填写额外信息，并可在文件命名规则中使用。
      例如添加字段名为 <code>major</code> 后，可在命名规则中使用 <code>{'{major}'}</code>
    </a-alert>
    
    <a-table :columns="columns" :data="fields" :loading="loading" :pagination="false">
      <template #field_type="{ record }">
        <a-tag>{{ fieldTypeLabels[record.field_type] || record.field_type }}</a-tag>
      </template>
      <template #required="{ record }">
        <a-tag :color="record.required ? 'red' : 'gray'" size="small">
          {{ record.required ? '必填' : '选填' }}
        </a-tag>
      </template>
      <template #variable="{ record }">
        <code>{{'{'}}{{ record.name }}{{'}'}}</code>
      </template>
      <template #actions="{ record }">
        <a-space>
          <a-button type="text" size="small" @click="editField(record)">编辑</a-button>
          <a-popconfirm content="确定删除此字段？" @ok="deleteField(record.id)">
            <a-button type="text" size="small" status="danger">删除</a-button>
          </a-popconfirm>
        </a-space>
      </template>
    </a-table>
  </a-card>
  
  <a-modal v-model:visible="showModal" :title="editingField ? '编辑字段' : '添加字段'" @ok="handleSubmit" @cancel="resetForm">
    <a-form :model="form" layout="vertical">
      <a-form-item label="字段名（英文）" required>
        <a-input v-model="form.name" placeholder="如: major, school" :disabled="!!editingField" />
        <template #extra>只能包含英文字母、数字和下划线</template>
      </a-form-item>
      <a-form-item label="显示名称" required>
        <a-input v-model="form.label" placeholder="如: 专业, 学校" />
      </a-form-item>
      <a-row :gutter="16">
        <a-col :span="12">
          <a-form-item label="字段类型">
            <a-select v-model="form.field_type">
              <a-option value="text">文本输入</a-option>
              <a-option value="select">下拉选择</a-option>
              <a-option value="number">数字输入</a-option>
            </a-select>
          </a-form-item>
        </a-col>
        <a-col :span="12">
          <a-form-item label="排序">
            <a-input-number v-model="form.sort_order" :min="0" style="width: 100%" />
          </a-form-item>
        </a-col>
      </a-row>
      <a-form-item v-if="form.field_type === 'select'" label="选项列表">
        <a-select v-model="form.options" multiple allow-create placeholder="输入后按回车添加" />
      </a-form-item>
      <a-form-item label="输入提示">
        <a-input v-model="form.placeholder" placeholder="如: 请输入您的专业" />
      </a-form-item>
      <a-form-item label="是否必填">
        <a-switch v-model="form.required" />
      </a-form-item>
    </a-form>
  </a-modal>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import adminApi from '../../api/admin'
import { Message } from '@arco-design/web-vue'

const loading = ref(false)
const showModal = ref(false)
const fields = ref<any[]>([])
const editingField = ref<any>(null)

const fieldTypeLabels: Record<string, string> = {
  text: '文本',
  select: '下拉选择',
  number: '数字'
}

const form = reactive({
  name: '',
  label: '',
  field_type: 'text',
  options: [] as string[],
  required: false,
  placeholder: '',
  sort_order: 0
})

const columns = [
  { title: '字段名', dataIndex: 'name' },
  { title: '显示名称', dataIndex: 'label' },
  { title: '类型', slotName: 'field_type', width: 100 },
  { title: '必填', slotName: 'required', width: 80 },
  { title: '命名变量', slotName: 'variable', width: 120 },
  { title: '操作', slotName: 'actions', width: 140 }
]

onMounted(loadData)

async function loadData() {
  loading.value = true
  try {
    fields.value = await adminApi.getCustomFields()
  } finally {
    loading.value = false
  }
}

function editField(field: any) {
  editingField.value = field
  Object.assign(form, {
    name: field.name,
    label: field.label,
    field_type: field.field_type,
    options: field.options || [],
    required: field.required,
    placeholder: field.placeholder || '',
    sort_order: field.sort_order
  })
  showModal.value = true
}

async function deleteField(id: number) {
  try {
    await adminApi.deleteCustomField(id)
    Message.success('删除成功')
    await loadData()
  } catch (error: any) {
    Message.error(error.error?.message || '删除失败')
  }
}

async function handleSubmit() {
  if (!form.name || !form.label) {
    Message.warning('请填写字段名和显示名称')
    return
  }
  
  try {
    if (editingField.value) {
      await adminApi.updateCustomField(editingField.value.id, form)
      Message.success('更新成功')
    } else {
      await adminApi.createCustomField(form)
      Message.success('添加成功')
    }
    showModal.value = false
    resetForm()
    await loadData()
  } catch (error: any) {
    Message.error(error.error?.message || '操作失败')
  }
}

function resetForm() {
  editingField.value = null
  Object.assign(form, {
    name: '',
    label: '',
    field_type: 'text',
    options: [],
    required: false,
    placeholder: '',
    sort_order: 0
  })
}
</script>
