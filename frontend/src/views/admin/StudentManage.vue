<template>
  <a-card title="学生管理">
    <template #extra>
      <a-space>
        <a-select v-model="selectedClass" placeholder="按班级筛选" allow-clear style="width: 160px" @change="loadData">
          <a-option v-for="c in classes" :key="c.id" :value="c.id">{{ c.name }}</a-option>
        </a-select>
        <a-input-search v-model="searchKey" placeholder="搜索学号或姓名" allow-clear style="width: 180px" />
        <a-button @click="showFieldModal = true">
          <template #icon><icon-settings /></template>
          管理字段
        </a-button>
        <a-button @click="downloadTemplate">
          <template #icon><icon-download /></template>
          下载模板
        </a-button>
        <a-button type="primary" @click="showImportModal = true">
          <template #icon><icon-upload /></template>
          导入学生
        </a-button>
      </a-space>
    </template>
    
    <a-table
      :columns="dynamicColumns"
      :data="filteredStudents"
      :loading="loading"
      :pagination="{ pageSize: 10, showTotal: true }"
      :scroll="{ x: 'max-content' }"
    >
      <template #student_id="{ record }">
        <a-typography-text copyable>{{ record.student_id }}</a-typography-text>
      </template>
      <template #class_name="{ record }">
        <a-tag>{{ record.class_name }}</a-tag>
      </template>
      <template #allow_quick_login="{ record }">
        <a-tag :color="record.allow_quick_login ? 'green' : 'gray'">{{ record.allow_quick_login ? '允许' : '禁止' }}</a-tag>
      </template>
      <template #can_manage="{ record }">
        <a-tag :color="record.can_manage ? 'arcoblue' : 'gray'">{{ record.can_manage ? '是' : '否' }}</a-tag>
      </template>
      <template #operations="{ record }">
        <a-space>
          <a-button type="text" size="small" @click="openEditModal(record)">编辑</a-button>
          <a-button type="text" size="small" @click="viewSubmissions(record)">作业</a-button>
          <a-button type="text" size="small" @click="resetPassword(record.id)">重置密码</a-button>
          <a-popconfirm content="确定删除该学生？" @ok="deleteStudent(record.id)">
            <a-button type="text" size="small" status="danger">删除</a-button>
          </a-popconfirm>
        </a-space>
      </template>
    </a-table>
  </a-card>

  <!-- 导入学生弹窗 -->
  <a-modal v-model:visible="showImportModal" title="导入学生" @before-ok="handleImport">
    <a-form layout="vertical">
      <a-form-item label="选择文件">
        <a-upload ref="uploadRef" :auto-upload="false" accept=".xlsx,.xls" :limit="1" @change="handleFileChange">
          <template #upload-button>
            <a-button><template #icon><icon-upload /></template>选择 Excel 文件</a-button>
          </template>
        </a-upload>
      </a-form-item>
      <a-form-item label="重复学生处理">
        <a-radio-group v-model="importOptions.duplicateAction">
          <a-radio value="skip">跳过（保留原数据）</a-radio>
          <a-radio value="overwrite">覆盖（更新为新数据）</a-radio>
        </a-radio-group>
      </a-form-item>
      <a-alert type="info">
        <template #title>导入说明</template>
        <ul style="margin: 0; padding-left: 16px;">
          <li>只有"用户名"列是必填的，其他列可以留空</li>
          <li>新用户如果没有密码，默认密码为 123456</li>
          <li>班级不存在时会自动创建</li>
        </ul>
      </a-alert>
    </a-form>
  </a-modal>
  
  <!-- 管理自定义字段弹窗 -->
  <a-modal v-model:visible="showFieldModal" title="管理学生字段" width="700px" :footer="false">
    <a-alert type="info" style="margin-bottom: 16px">添加的字段会显示在学生列表中，也可用于任务命名规则</a-alert>
    <a-table :columns="fieldColumns" :data="customFields" :pagination="false" size="small">
      <template #field_type="{ record }">
        <a-tag>{{ fieldTypeLabels[record.field_type] || record.field_type }}</a-tag>
      </template>
      <template #required="{ record }">
        <a-tag :color="record.required ? 'green' : 'gray'">{{ record.required ? '是' : '否' }}</a-tag>
      </template>
      <template #operations="{ record }">
        <a-space>
          <a-button type="text" size="small" @click="editField(record)">编辑</a-button>
          <a-popconfirm content="确定删除该字段？" @ok="deleteField(record.id)">
            <a-button type="text" size="small" status="danger">删除</a-button>
          </a-popconfirm>
        </a-space>
      </template>
    </a-table>
    <a-divider />
    <a-form :model="fieldForm" layout="inline">
      <a-form-item label="字段名"><a-input v-model="fieldForm.name" placeholder="英文标识" style="width: 120px" /></a-form-item>
      <a-form-item label="显示名"><a-input v-model="fieldForm.label" placeholder="如：地区" style="width: 100px" /></a-form-item>
      <a-form-item label="类型">
        <a-select v-model="fieldForm.field_type" style="width: 100px">
          <a-option value="text">文本</a-option>
          <a-option value="select">下拉选择</a-option>
        </a-select>
      </a-form-item>
      <a-form-item v-if="fieldForm.field_type === 'select'" label="选项">
        <a-input v-model="fieldForm.optionsText" placeholder="用逗号分隔" style="width: 150px" />
      </a-form-item>
      <a-form-item>
        <a-button type="primary" @click="saveField">{{ editingField ? '更新' : '添加' }}</a-button>
        <a-button v-if="editingField" @click="cancelEditField" style="margin-left: 8px">取消</a-button>
      </a-form-item>
    </a-form>
  </a-modal>

  <!-- 编辑学生弹窗 -->
  <a-modal v-model:visible="showEditModal" title="编辑学生信息" width="600px" @before-ok="handleEditSubmit">
    <a-form :model="editForm" layout="vertical">
      <a-row :gutter="16">
        <a-col :span="12">
          <a-form-item label="用户名">
            <a-input v-model="editForm.username" disabled />
          </a-form-item>
        </a-col>
        <a-col :span="12">
          <a-form-item label="学号">
            <a-input v-model="editForm.student_id" />
          </a-form-item>
        </a-col>
        <a-col :span="12">
          <a-form-item label="姓名">
            <a-input v-model="editForm.name" />
          </a-form-item>
        </a-col>
        <a-col :span="12">
          <a-form-item label="邮箱">
            <a-input v-model="editForm.email" />
          </a-form-item>
        </a-col>
        <a-col :span="12">
          <a-form-item label="班级">
            <a-select v-model="editForm.class_id" allow-clear>
              <a-option v-for="c in classes" :key="c.id" :value="c.id">{{ c.name }}</a-option>
            </a-select>
          </a-form-item>
        </a-col>
        <a-col :span="12">
          <a-form-item label="允许快捷登录">
            <a-switch v-model="editForm.allow_quick_login" />
            <template #help><span style="font-size: 12px; color: var(--color-text-3)">关闭后学生必须输入密码登录</span></template>
          </a-form-item>
        </a-col>
        <a-col :span="12">
          <a-form-item label="管理权限">
            <a-switch v-model="editForm.can_manage" />
            <template #help><span style="font-size: 12px; color: var(--color-text-3)">允许发布任务、管理作业</span></template>
          </a-form-item>
        </a-col>
      </a-row>
      <a-divider orientation="left">自定义字段</a-divider>
      <a-row :gutter="16">
        <a-col :span="12" v-for="field in customFields" :key="field.id">
          <a-form-item :label="field.label">
            <a-select v-if="field.field_type === 'select'" v-model="editForm.custom_fields[field.name]" allow-clear>
              <a-option v-for="opt in field.options" :key="opt" :value="opt">{{ opt }}</a-option>
            </a-select>
            <a-input v-else v-model="editForm.custom_fields[field.name]" :placeholder="field.placeholder" />
          </a-form-item>
        </a-col>
      </a-row>
    </a-form>
  </a-modal>
  
  <!-- 查看学生作业弹窗 -->
  <a-modal v-model:visible="showSubmissionsModal" :title="`${currentStudent?.name || currentStudent?.username} 的作业`" width="900px" :footer="false">
    <a-table :columns="submissionColumns" :data="studentSubmissions" :loading="submissionsLoading" :pagination="{ pageSize: 10 }">
      <template #task_title="{ record }">
        <span>{{ record.task?.title || '-' }}</span>
      </template>
      <template #status="{ record }">
        <a-tag v-if="record.status === 'rejected'" color="red">已打回</a-tag>
        <a-tag v-else-if="record.is_late" color="orange">迟交</a-tag>
        <a-tag v-else color="green">正常</a-tag>
      </template>
      <template #submitted_at="{ record }">
        {{ formatDate(record.submitted_at) }}
      </template>
      <template #operations="{ record }">
        <a-space>
          <a-button type="text" size="small" @click="downloadSubmission(record)"><icon-download /> 下载</a-button>
          <a-button type="text" size="small" status="warning" @click="rejectSubmission(record)"><icon-undo /> 打回</a-button>
          <a-popconfirm content="确定删除该作业？" @ok="deleteSubmission(record)">
            <a-button type="text" size="small" status="danger"><icon-delete /> 删除</a-button>
          </a-popconfirm>
        </a-space>
      </template>
    </a-table>
  </a-modal>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import adminApi from '../../api/admin'
import { Message } from '@arco-design/web-vue'

const loading = ref(false)
const searchKey = ref('')
const students = ref<any[]>([])
const classes = ref<any[]>([])
const customFields = ref<any[]>([])
const selectedClass = ref<number | undefined>()
const showFieldModal = ref(false)
const showEditModal = ref(false)
const showImportModal = ref(false)
const showSubmissionsModal = ref(false)
const editingStudent = ref<any>(null)
const editingField = ref<any>(null)
const importFile = ref<File | null>(null)
const currentStudent = ref<any>(null)
const studentSubmissions = ref<any[]>([])
const submissionsLoading = ref(false)

const importOptions = reactive({ duplicateAction: 'skip' as 'skip' | 'overwrite' })
const fieldTypeLabels: Record<string, string> = { text: '文本', select: '下拉选择' }
const fieldForm = reactive({ name: '', label: '', field_type: 'text', optionsText: '', required: false })
const editForm = reactive({
  username: '', student_id: '', name: '', email: '', class_id: undefined as number | undefined,
  allow_quick_login: true, can_manage: false, custom_fields: {} as Record<string, any>
})

const fieldColumns = [
  { title: '字段名', dataIndex: 'name', width: 120 },
  { title: '显示名', dataIndex: 'label', width: 100 },
  { title: '类型', slotName: 'field_type', width: 100 },
  { title: '必填', slotName: 'required', width: 80 },
  { title: '操作', slotName: 'operations', width: 120 }
]

const submissionColumns = [
  { title: '任务', slotName: 'task_title', width: 150 },
  { title: '文件名', dataIndex: 'renamed_filename', ellipsis: true },
  { title: '槽位', dataIndex: 'slot_name', width: 100 },
  { title: '状态', slotName: 'status', width: 80 },
  { title: '提交时间', slotName: 'submitted_at', width: 160 },
  { title: '操作', slotName: 'operations', width: 180 }
]

const dynamicColumns = computed(() => {
  const base: any[] = [
    { title: '学号', slotName: 'student_id', width: 140, fixed: 'left' },
    { title: '姓名', dataIndex: 'name', width: 100 },
    { title: '班级', slotName: 'class_name', width: 120 }
  ]
  customFields.value.forEach(f => {
    base.push({ title: f.label, dataIndex: `custom_fields.${f.name}`, width: 100, render: ({ record }: any) => record.custom_fields?.[f.name] || '-' })
  })
  base.push(
    { title: '邮箱', dataIndex: 'email', width: 180, ellipsis: true },
    { title: '快捷登录', slotName: 'allow_quick_login', width: 90 },
    { title: '管理权限', slotName: 'can_manage', width: 90 },
    { title: '操作', slotName: 'operations', width: 220, fixed: 'right' }
  )
  return base
})

const filteredStudents = computed(() => {
  if (!searchKey.value) return students.value
  const key = searchKey.value.toLowerCase()
  return students.value.filter(s => s.student_id?.toLowerCase().includes(key) || s.name?.toLowerCase().includes(key))
})

function formatDate(d: string) { return d ? new Date(d).toLocaleString('zh-CN') : '-' }

onMounted(async () => {
  await Promise.all([loadClasses(), loadFields()])
  await loadData()
})

async function loadClasses() { classes.value = await adminApi.getClasses() }
async function loadFields() { customFields.value = await adminApi.getCustomFields() }
async function loadData() {
  loading.value = true
  try { students.value = await adminApi.getStudents(selectedClass.value) }
  finally { loading.value = false }
}

function openEditModal(student: any) {
  editingStudent.value = student
  Object.assign(editForm, {
    username: student.username, student_id: student.student_id, name: student.name,
    email: student.email, class_id: student.class_id,
    allow_quick_login: student.allow_quick_login !== false,
    can_manage: student.can_manage === true,
    custom_fields: { ...student.custom_fields } || {}
  })
  showEditModal.value = true
}

async function handleEditSubmit(done: (closed: boolean) => void) {
  try {
    await adminApi.updateStudent(editingStudent.value.id, {
      student_id: editForm.student_id, name: editForm.name, email: editForm.email,
      class_id: editForm.class_id, allow_quick_login: editForm.allow_quick_login,
      can_manage: editForm.can_manage, custom_fields: editForm.custom_fields
    })
    Message.success('更新成功')
    await loadData()
    done(true)
  } catch (error: any) {
    Message.error(error.error?.message || '更新失败')
    done(false)
  }
}

async function resetPassword(id: number) {
  try {
    await adminApi.resetStudentPassword(id)
    Message.success('密码已重置为 123456')
  } catch (error: any) { Message.error(error.error?.message || '重置失败') }
}

async function deleteStudent(id: number) {
  try {
    await adminApi.deleteStudent(id)
    Message.success('删除成功')
    await loadData()
  } catch (error: any) { Message.error(error.error?.message || '删除失败') }
}

// 查看学生作业
async function viewSubmissions(student: any) {
  currentStudent.value = student
  showSubmissionsModal.value = true
  submissionsLoading.value = true
  try {
    studentSubmissions.value = await adminApi.getStudentSubmissions(student.id)
  } catch (error: any) {
    Message.error('加载失败')
  } finally {
    submissionsLoading.value = false
  }
}

async function downloadSubmission(sub: any) {
  try {
    const blob = await adminApi.downloadSubmission(sub.id) as Blob
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = sub.renamed_filename
    a.click()
  } catch { Message.error('下载失败') }
}

async function rejectSubmission(sub: any) {
  try {
    await adminApi.rejectSubmission(sub.id)
    Message.success('已打回')
    sub.status = 'rejected'
  } catch (error: any) { Message.error(error.error?.message || '操作失败') }
}

async function deleteSubmission(sub: any) {
  try {
    await adminApi.deleteSubmission(sub.id)
    Message.success('已删除')
    studentSubmissions.value = studentSubmissions.value.filter(s => s.id !== sub.id)
  } catch (error: any) { Message.error(error.error?.message || '删除失败') }
}

// 字段管理
function editField(field: any) {
  editingField.value = field
  Object.assign(fieldForm, { name: field.name, label: field.label, field_type: field.field_type, optionsText: field.options?.join(',') || '', required: field.required })
}
function cancelEditField() {
  editingField.value = null
  Object.assign(fieldForm, { name: '', label: '', field_type: 'text', optionsText: '', required: false })
}
async function saveField() {
  if (!fieldForm.name || !fieldForm.label) { Message.warning('请填写字段名和显示名'); return }
  const data = { name: fieldForm.name, label: fieldForm.label, field_type: fieldForm.field_type, options: fieldForm.field_type === 'select' ? fieldForm.optionsText.split(',').map(s => s.trim()).filter(Boolean) : [], required: fieldForm.required }
  try {
    if (editingField.value) { await adminApi.updateCustomField(editingField.value.id, data); Message.success('更新成功') }
    else { await adminApi.createCustomField(data); Message.success('添加成功') }
    await loadFields()
    cancelEditField()
  } catch (error: any) { Message.error(error.error?.message || '操作失败') }
}
async function deleteField(id: number) {
  try { await adminApi.deleteCustomField(id); Message.success('删除成功'); await loadFields() }
  catch (error: any) { Message.error(error.error?.message || '删除失败') }
}

// 导入
function handleFileChange(fileList: any[]) { importFile.value = fileList.length > 0 ? fileList[0].file : null }
async function handleImport(done: (closed: boolean) => void) {
  if (!importFile.value) { Message.warning('请选择文件'); done(false); return }
  try {
    const result = await adminApi.importStudents(importFile.value, importOptions.duplicateAction)
    let msg = `导入完成：新增 ${result.imported} 人`
    if (result.updated > 0) msg += `，更新 ${result.updated} 人`
    if (result.skipped > 0) msg += `，跳过 ${result.skipped} 人`
    if (result.errors?.length > 0) { Message.warning(`${msg}，${result.errors.length} 条错误`); console.log('导入错误:', result.errors) }
    else Message.success(msg)
    await loadData()
    importFile.value = null
    done(true)
  } catch (error: any) { Message.error(error.error?.message || '导入失败'); done(false) }
}
function downloadTemplate() { window.open('/api/students/template', '_blank') }
</script>


<style scoped>
@media (max-width: 768px) {
  :deep(.arco-card-header) {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }
  
  :deep(.arco-card-header-extra) {
    width: 100%;
  }
  
  :deep(.arco-card-header-extra .arco-space) {
    flex-wrap: wrap;
    width: 100%;
    gap: 8px !important;
  }
  
  :deep(.arco-card-header-extra .arco-select),
  :deep(.arco-card-header-extra .arco-input-search) {
    width: 100% !important;
  }
  
  :deep(.arco-card-header-extra .arco-btn) {
    flex: 1;
    min-width: 80px;
  }
  
  :deep(.arco-table) {
    font-size: 12px;
  }
  
  :deep(.arco-table-th),
  :deep(.arco-table-td) {
    padding: 8px 6px !important;
  }
  
  :deep(.arco-modal) {
    width: 95% !important;
    max-width: 600px;
  }
  
  :deep(.arco-modal .arco-row) {
    flex-direction: column;
  }
  
  :deep(.arco-modal .arco-col) {
    max-width: 100% !important;
    flex: 0 0 100% !important;
  }
}
</style>
