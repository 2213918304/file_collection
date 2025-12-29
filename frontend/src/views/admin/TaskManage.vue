<template>
  <a-card title="任务列表">
    <template #extra>
      <a-space>
        <a-input-search v-model="searchKey" placeholder="搜索任务" allow-clear style="width: 200px" />
        <a-button type="primary" @click="openModal()">
          <template #icon><icon-plus /></template>
          新建任务
        </a-button>
      </a-space>
    </template>
    
    <a-table
      :columns="columns"
      :data="filteredTasks"
      :loading="loading"
      :pagination="{ pageSize: 10, showTotal: true }"
    >
      <template #title="{ record }">
        <a-link @click="viewStatistics(record.id)">{{ record.title }}</a-link>
      </template>
      <template #deadline="{ record }">
        {{ formatDate(record.deadline) }}
      </template>
      <template #status="{ record }">
        <a-tag v-if="isOverdue(record)" color="red" size="small">已截止</a-tag>
        <a-tag v-else-if="isNearDeadline(record)" color="orangered" size="small">即将截止</a-tag>
        <a-tag v-else color="green" size="small">进行中</a-tag>
      </template>
      <template #operations="{ record }">
        <a-space>
          <a-button type="text" size="small" @click="viewStatistics(record.id)">统计</a-button>
          <a-button type="text" size="small" @click="openModal(record)">编辑</a-button>
          <a-popconfirm content="确定删除该任务？" @ok="deleteTask(record.id)">
            <a-button type="text" size="small" status="danger">删除</a-button>
          </a-popconfirm>
        </a-space>
      </template>
    </a-table>
  </a-card>
  
  <a-modal v-model:visible="showModal" :title="editingTask ? '编辑任务' : '新建任务'" @before-ok="handleSubmit" :ok-loading="submitting" width="600px">
    <a-form :model="form" layout="vertical">
      <a-form-item field="title" label="任务名称" required>
        <a-input v-model="form.title" placeholder="请输入任务名称" />
      </a-form-item>
      <a-form-item field="description" label="任务描述">
        <a-textarea v-model="form.description" placeholder="请输入任务描述" :max-length="500" show-word-limit />
      </a-form-item>
      <a-row :gutter="16">
        <a-col :span="12">
          <a-form-item field="deadline" label="截止时间" required>
            <a-date-picker v-model="form.deadline" show-time style="width: 100%" />
          </a-form-item>
        </a-col>
        <a-col :span="12">
          <a-form-item field="class_ids" label="目标班级" required>
            <a-select v-model="form.class_ids" multiple placeholder="选择班级">
              <a-option v-for="c in classes" :key="c.id" :value="c.id">{{ c.name }}</a-option>
            </a-select>
          </a-form-item>
        </a-col>
      </a-row>
      
      <!-- 命名规则开关 -->
      <a-form-item field="enable_naming" label="文件命名">
        <a-switch v-model="form.enable_naming" />
        <template #help>
          <span v-if="form.enable_naming">开启后，学生提交的文件将按规则自动重命名</span>
          <span v-else>关闭后，保留学生上传的原始文件名</span>
        </template>
      </a-form-item>
      
      <!-- 可视化命名规则构建器 -->
      <a-form-item v-if="form.enable_naming" label="命名规则">
        <NamingRuleBuilder v-model="form.naming_rule" :show-template-select="true" :show-save-template="true" />
      </a-form-item>
      
      <a-form-item field="allowed_formats" label="允许格式">
        <a-select v-model="form.allowed_formats" multiple allow-create placeholder="选择或输入格式，留空允许所有格式">
          <a-option value=".pdf">.pdf</a-option>
          <a-option value=".docx">.docx</a-option>
          <a-option value=".doc">.doc</a-option>
          <a-option value=".zip">.zip</a-option>
          <a-option value=".rar">.rar</a-option>
          <a-option value=".jpg">.jpg</a-option>
          <a-option value=".png">.png</a-option>
        </a-select>
      </a-form-item>
      
      <!-- 文件大小限制 -->
      <a-row :gutter="16">
        <a-col :span="12">
          <a-form-item field="max_file_size" label="单文件大小限制">
            <a-input-number v-model="form.max_file_size_mb" :min="1" :max="500" :precision="0" style="width: 100%">
              <template #suffix>MB</template>
            </a-input-number>
          </a-form-item>
        </a-col>
        <a-col :span="12">
          <a-form-item field="max_total_size" label="总大小限制">
            <a-input-number v-model="form.max_total_size_mb" :min="1" :max="2000" :precision="0" style="width: 100%">
              <template #suffix>MB</template>
            </a-input-number>
            <template #help>学生所有提交文件的总大小限制</template>
          </a-form-item>
        </a-col>
      </a-row>
      
      <!-- 文件模式选择 -->
      <a-form-item field="file_mode" label="文件模式">
        <a-radio-group v-model="form.file_mode">
          <a-radio value="single">单文件模式</a-radio>
          <a-radio value="multi">多文件模式（槽位）</a-radio>
        </a-radio-group>
        <template #help>
          <span v-if="form.file_mode === 'single'">学生提交单个文件，按命名规则直接命名</span>
          <span v-else>学生按槽位分类提交多个文件，下载时自动创建文件夹</span>
        </template>
      </a-form-item>
      
      <!-- 文件槽位配置（多文件模式） -->
      <a-form-item v-if="form.file_mode === 'multi'" label="文件槽位配置">
        <div class="slot-config">
          <div v-for="(slot, index) in form.file_slots" :key="index" class="slot-item">
            <a-row :gutter="8" align="center">
              <a-col :span="6">
                <a-input v-model="slot.name" placeholder="槽位名称（如：实验报告）" size="small" />
              </a-col>
              <a-col :span="6">
                <a-select v-model="slot.allowed_formats" multiple allow-create placeholder="格式限制" size="small">
                  <a-option value=".pdf">.pdf</a-option>
                  <a-option value=".docx">.docx</a-option>
                  <a-option value=".zip">.zip</a-option>
                  <a-option value=".rar">.rar</a-option>
                  <a-option value=".pptx">.pptx</a-option>
                  <a-option value=".mp4">.mp4</a-option>
                </a-select>
              </a-col>
              <a-col :span="6">
                <a-select v-model="slot.naming_rule" placeholder="命名规则" size="small" allow-clear>
                  <a-option value="">保留原文件名</a-option>
                  <a-option v-for="t in fileTemplates" :key="t.id" :value="t.rule">
                    {{ t.name }}
                  </a-option>
                </a-select>
              </a-col>
              <a-col :span="3">
                <a-checkbox v-model="slot.required">必填</a-checkbox>
              </a-col>
              <a-col :span="3">
                <a-button type="text" status="danger" size="small" @click="removeSlot(index)">
                  <template #icon><icon-delete /></template>
                </a-button>
              </a-col>
            </a-row>
          </div>
          <a-button type="dashed" long @click="addSlot">
            <template #icon><icon-plus /></template>
            添加槽位（如：实验报告、代码包、演示视频）
          </a-button>
        </div>
        <template #help>
          <div>每个槽位可单独设置格式限制和命名规则</div>
        </template>
      </a-form-item>
    </a-form>
  </a-modal>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import taskApi from '../../api/task'
import adminApi from '../../api/admin'
import namingApi, { NamingTemplate } from '../../api/naming'
import { Message } from '@arco-design/web-vue'
import NamingRuleBuilder from '../../components/NamingRuleBuilder.vue'

const router = useRouter()
const loading = ref(false)
const submitting = ref(false)
const showModal = ref(false)
const searchKey = ref('')
const tasks = ref<any[]>([])
const classes = ref<any[]>([])
const editingTask = ref<any>(null)
const fileTemplates = ref<NamingTemplate[]>([])

const form = reactive({
  title: '',
  description: '',
  deadline: '',
  class_ids: [] as number[],
  naming_rule: '{class}_{student_id}_{name}',
  allowed_formats: [] as string[],
  max_file_size_mb: 10,
  max_total_size_mb: 100,
  file_mode: 'single' as 'single' | 'multi',
  file_slots: [] as Array<{name: string, naming_rule: string, allowed_formats: string[], required: boolean}>,
  enable_naming: true
})

// 槽位管理
function addSlot() {
  form.file_slots.push({
    name: '',
    naming_rule: '',
    allowed_formats: [],
    required: false
  })
}

function removeSlot(index: number) {
  form.file_slots.splice(index, 1)
}

const columns = [
  { title: '任务名称', slotName: 'title' },
  { title: '截止时间', slotName: 'deadline', width: 160 },
  { title: '状态', slotName: 'status', width: 100 },
  { title: '操作', slotName: 'operations', width: 180 }
]

const filteredTasks = computed(() => {
  if (!searchKey.value) return tasks.value
  return tasks.value.filter(t => t.title.includes(searchKey.value))
})

onMounted(async () => {
  await loadData()
})

async function loadData() {
  loading.value = true
  try {
    [tasks.value, classes.value, fileTemplates.value] = await Promise.all([
      taskApi.getTasks(),
      adminApi.getClasses(),
      namingApi.getTemplates('file')
    ])
  } finally {
    loading.value = false
  }
}

function formatDate(date: string) {
  return new Date(date).toLocaleString('zh-CN', {
    month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit'
  })
}

function isOverdue(task: any) {
  return new Date(task.deadline) < new Date()
}

function isNearDeadline(task: any) {
  const diff = new Date(task.deadline).getTime() - Date.now()
  return diff > 0 && diff < 24 * 60 * 60 * 1000
}

function viewStatistics(id: number) {
  router.push(`/admin/tasks/${id}/statistics`)
}

function openModal(task?: any) {
  if (task) {
    editingTask.value = task
    Object.assign(form, {
      title: task.title,
      description: task.description || '',
      deadline: task.deadline,
      class_ids: task.class_ids || [],
      naming_rule: task.naming_rule || '{class}_{student_id}_{name}',
      allowed_formats: task.allowed_formats || [],
      max_file_size_mb: (task.max_file_size || 10485760) / 1024 / 1024,
      max_total_size_mb: (task.max_total_size || 104857600) / 1024 / 1024,
      file_mode: task.file_mode || 'single',
      file_slots: task.file_slots || [],
      enable_naming: task.enable_naming !== false
    })
  } else {
    editingTask.value = null
    Object.assign(form, {
      title: '', description: '', deadline: '', class_ids: [],
      naming_rule: '{class}_{student_id}_{name}', allowed_formats: [],
      max_file_size_mb: 10, max_total_size_mb: 100,
      file_mode: 'single', file_slots: [], enable_naming: true
    })
  }
  showModal.value = true
}

async function deleteTask(id: number) {
  try {
    await taskApi.deleteTask(id)
    Message.success('删除成功')
    await loadData()
  } catch (error: any) {
    Message.error(error.error?.message || '删除失败')
  }
}

async function handleSubmit(done: (closed: boolean) => void) {
  if (!form.title || !form.deadline || form.class_ids.length === 0) {
    Message.warning('请填写必填项')
    done(false)
    return
  }
  
  // 转换 MB 为字节
  const submitData = {
    ...form,
    max_file_size: form.max_file_size_mb * 1024 * 1024,
    max_total_size: form.max_total_size_mb * 1024 * 1024
  }
  
  submitting.value = true
  try {
    if (editingTask.value) {
      await taskApi.updateTask(editingTask.value.id, submitData)
      Message.success('更新成功')
    } else {
      await taskApi.createTask(submitData)
      Message.success('创建成功')
    }
    await loadData()
    done(true)
  } catch (error: any) {
    Message.error(error.error?.message || '操作失败')
    done(false)
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.slot-config {
  border: 1px solid var(--color-border);
  border-radius: 4px;
  padding: 12px;
  background: var(--color-fill-1);
}

.slot-item {
  margin-bottom: 8px;
  padding: 8px;
  background: var(--color-bg-2);
  border-radius: 4px;
}

.slot-item:last-of-type {
  margin-bottom: 12px;
}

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
    flex-direction: column;
    width: 100%;
    gap: 8px !important;
  }
  
  :deep(.arco-card-header-extra .arco-input-search) {
    width: 100% !important;
  }
  
  :deep(.arco-card-header-extra .arco-btn) {
    width: 100%;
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
  
  .slot-config {
    padding: 8px;
  }
  
  .slot-item {
    padding: 6px;
  }
  
  .slot-item :deep(.arco-row) {
    flex-direction: column;
    gap: 8px;
  }
  
  .slot-item :deep(.arco-col) {
    max-width: 100% !important;
    flex: 0 0 100% !important;
  }
}
</style>
