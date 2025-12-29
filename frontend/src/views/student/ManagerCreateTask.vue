<template>
  <div class="create-task-page">
    <a-page-header :title="isEdit ? '编辑任务' : '发布任务'" @back="$router.back()" />
    
    <div class="form-container">
      <a-form :model="form" layout="vertical">
        <!-- 基本信息 -->
        <a-card title="基本信息" :bordered="false" class="form-card">
          <a-row :gutter="16">
            <a-col :xs="24" :sm="12">
              <a-form-item label="任务名称" required>
                <a-input v-model="form.title" placeholder="如：实验报告提交" />
              </a-form-item>
            </a-col>
            <a-col :xs="24" :sm="12">
              <a-form-item label="截止时间" required>
                <a-date-picker v-model="form.deadline" show-time style="width: 100%" />
              </a-form-item>
            </a-col>
          </a-row>
          <a-form-item label="任务描述">
            <a-textarea v-model="form.description" :auto-size="{ minRows: 2 }" placeholder="可选，描述任务要求" />
          </a-form-item>
          <a-form-item label="目标班级" required>
            <a-select v-model="form.class_ids" multiple placeholder="选择班级">
              <a-option v-for="c in classes" :key="c.id" :value="c.id">{{ c.name }}</a-option>
            </a-select>
          </a-form-item>
        </a-card>

        <!-- 文件设置 -->
        <a-card title="文件设置" :bordered="false" class="form-card">
          <a-row :gutter="16">
            <a-col :xs="24" :sm="12">
              <a-form-item label="允许格式">
                <a-select v-model="form.allowed_formats" multiple allow-create placeholder="留空允许所有格式">
                  <a-option v-for="f in commonFormats" :key="f" :value="f">{{ f }}</a-option>
                </a-select>
              </a-form-item>
            </a-col>
            <a-col :xs="24" :sm="12">
              <a-form-item label="单文件大小限制">
                <a-input-number v-model="form.max_file_size_mb" :min="1" :max="500" style="width: 100%">
                  <template #suffix>MB</template>
                </a-input-number>
              </a-form-item>
            </a-col>
          </a-row>
          <a-row :gutter="16">
            <a-col :xs="24" :sm="12">
              <a-form-item label="总大小限制">
                <a-input-number v-model="form.max_total_size_mb" :min="1" :max="2000" style="width: 100%">
                  <template #suffix>MB</template>
                </a-input-number>
                <template #help>学生所有提交文件的总大小限制</template>
              </a-form-item>
            </a-col>
            <a-col :xs="24" :sm="12">
              <a-form-item label="文件模式">
                <a-radio-group v-model="form.file_mode">
                  <a-radio value="single">单文件模式</a-radio>
                  <a-radio value="multi">多文件模式</a-radio>
                </a-radio-group>
              </a-form-item>
            </a-col>
          </a-row>
        </a-card>

        <!-- 命名规则 -->
        <a-card title="命名规则" :bordered="false" class="form-card">
          <a-form-item label="启用自动命名">
            <a-switch v-model="form.enable_naming" />
            <template #help>
              <span v-if="form.enable_naming">开启后，学生提交的文件将按规则自动重命名</span>
              <span v-else>关闭后，保留学生上传的原始文件名</span>
            </template>
          </a-form-item>
          
          <NamingRuleBuilder v-if="form.enable_naming" v-model="form.naming_rule" :show-template-select="true" :show-save-template="true" />
        </a-card>

        <!-- 多文件槽位配置 -->
        <a-card v-if="form.file_mode === 'multi'" title="文件槽位配置" :bordered="false" class="form-card">
          <template #extra>
            <a-button type="primary" size="small" @click="addSlot">
              <template #icon><icon-plus /></template>添加槽位
            </a-button>
          </template>
          
          <div v-if="form.file_slots.length === 0" class="empty-slots">
            <icon-folder :size="32" />
            <div>暂无槽位，点击上方按钮添加</div>
            <div class="hint">如：实验报告、代码包、演示视频</div>
          </div>
          
          <div v-for="(slot, index) in form.file_slots" :key="index" class="slot-item">
            <div class="slot-header">
              <span class="slot-index">槽位 {{ index + 1 }}</span>
              <a-button type="text" status="danger" size="mini" @click="removeSlot(index)">
                <template #icon><icon-delete /></template>
              </a-button>
            </div>
            <a-row :gutter="12">
              <a-col :xs="24" :sm="8">
                <a-form-item label="槽位名称">
                  <a-input v-model="slot.name" placeholder="如：实验报告" size="small" />
                </a-form-item>
              </a-col>
              <a-col :xs="24" :sm="8">
                <a-form-item label="格式限制">
                  <a-select v-model="slot.allowed_formats" multiple allow-create placeholder="留空不限" size="small">
                    <a-option v-for="f in commonFormats" :key="f" :value="f">{{ f }}</a-option>
                  </a-select>
                </a-form-item>
              </a-col>
              <a-col :xs="12" :sm="4">
                <a-form-item label="必填">
                  <a-switch v-model="slot.required" size="small" />
                </a-form-item>
              </a-col>
              <a-col :xs="12" :sm="4">
                <a-form-item label="命名规则">
                  <a-select v-model="slot.naming_rule" placeholder="选择" size="small" allow-clear>
                    <a-option value="">保留原文件名</a-option>
                    <a-option v-for="t in fileTemplates" :key="t.id" :value="t.rule">
                      {{ t.name }}
                    </a-option>
                  </a-select>
                </a-form-item>
              </a-col>
            </a-row>
          </div>
          
          <div class="slot-help">
            <icon-info-circle /> 每个槽位可单独设置格式限制，下载时按 <code>班级_学号_姓名/槽位名.扩展名</code> 结构打包
          </div>
        </a-card>

        <!-- 提交按钮 -->
        <div class="form-actions">
          <a-space>
            <a-button @click="$router.back()">取消</a-button>
            <a-button type="primary" :loading="saving" @click="handleSubmit">
              {{ isEdit ? '保存修改' : '发布任务' }}
            </a-button>
          </a-space>
        </div>
      </a-form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import taskApi from '../../api/task'
import adminApi from '../../api/admin'
import namingApi, { NamingTemplate } from '../../api/naming'
import { Message } from '@arco-design/web-vue'
import NamingRuleBuilder from '../../components/NamingRuleBuilder.vue'

const router = useRouter()
const route = useRoute()
const saving = ref(false)
const classes = ref<any[]>([])
const fileTemplates = ref<NamingTemplate[]>([])

const taskId = computed(() => route.params.id ? Number(route.params.id) : null)
const isEdit = computed(() => !!taskId.value)

const commonFormats = ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.zip', '.rar', '.jpg', '.png', '.mp4']

const form = reactive({
  title: '',
  description: '',
  deadline: '',
  class_ids: [] as number[],
  allowed_formats: [] as string[],
  max_file_size_mb: 10,
  max_total_size_mb: 100,
  file_mode: 'single' as 'single' | 'multi',
  file_slots: [] as Array<{name: string, naming_rule: string, allowed_formats: string[], required: boolean}>,
  enable_naming: true,
  naming_rule: '{class}_{student_id}_{name}'
})

// 槽位管理
function addSlot() {
  form.file_slots.push({ name: '', naming_rule: '', allowed_formats: [], required: false })
}

function removeSlot(index: number) {
  form.file_slots.splice(index, 1)
}

onMounted(async () => {
  const [classesData, templatesData] = await Promise.all([
    adminApi.getClasses(),
    namingApi.getTemplates('file')
  ])
  classes.value = classesData
  fileTemplates.value = templatesData
  
  if (taskId.value) {
    const task = await taskApi.getTask(taskId.value)
    Object.assign(form, {
      title: task.title,
      description: task.description || '',
      deadline: task.deadline,
      class_ids: task.class_ids || [],
      allowed_formats: task.allowed_formats || [],
      max_file_size_mb: (task.max_file_size || 10485760) / 1024 / 1024,
      max_total_size_mb: (task.max_total_size || 104857600) / 1024 / 1024,
      file_mode: task.file_mode || 'single',
      file_slots: task.file_slots || [],
      enable_naming: task.enable_naming !== false,
      naming_rule: task.naming_rule || '{class}_{student_id}_{name}'
    })
  }
})

async function handleSubmit() {
  if (!form.title || !form.deadline || form.class_ids.length === 0) {
    Message.warning('请填写必填项')
    return
  }
  
  saving.value = true
  try {
    const data = {
      title: form.title,
      description: form.description,
      deadline: form.deadline,
      class_ids: form.class_ids,
      allowed_formats: form.allowed_formats,
      max_file_size: form.max_file_size_mb * 1024 * 1024,
      max_total_size: form.max_total_size_mb * 1024 * 1024,
      file_mode: form.file_mode,
      file_slots: form.file_slots,
      enable_naming: form.enable_naming,
      naming_rule: form.naming_rule
    }
    
    if (isEdit.value) {
      await taskApi.updateTask(taskId.value!, data)
      Message.success('保存成功')
    } else {
      await taskApi.createTask(data)
      Message.success('发布成功')
    }
    router.push({ name: 'ManagerTasks' })
  } catch (e: any) {
    Message.error(e.error?.message || '操作失败')
  } finally {
    saving.value = false
  }
}
</script>


<style scoped>
.create-task-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.form-container {
  flex: 1;
  overflow-y: auto;
  padding: 0 16px 16px;
}

.form-card {
  margin-bottom: 16px;
}

.form-card :deep(.arco-card-header) {
  padding: 12px 16px;
  border-bottom: 1px solid var(--color-border-2);
}

.form-card :deep(.arco-card-body) {
  padding: 16px;
}

.empty-slots {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 32px;
  color: var(--color-text-3);
  gap: 8px;
}

.empty-slots .hint {
  font-size: 12px;
  color: var(--color-text-4);
}

.slot-item {
  margin-bottom: 12px;
  padding: 12px;
  background: var(--color-fill-2);
  border-radius: 6px;
  border: 1px solid var(--color-border-2);
}

.slot-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.slot-index {
  font-size: 13px;
  font-weight: 500;
  color: var(--color-text-2);
}

.slot-help {
  margin-top: 12px;
  padding: 10px 12px;
  background: rgb(var(--primary-1));
  border-radius: 4px;
  font-size: 12px;
  color: var(--color-text-2);
  display: flex;
  align-items: center;
  gap: 6px;
}

.slot-help code {
  background: var(--color-fill-3);
  padding: 2px 6px;
  border-radius: 3px;
  font-family: monospace;
}

.form-actions {
  padding: 16px;
  background: var(--color-bg-2);
  border-top: 1px solid var(--color-border);
  display: flex;
  justify-content: flex-end;
}

/* Mobile */
@media (max-width: 768px) {
  .form-container {
    padding: 0 8px 8px;
  }
  
  .form-card {
    margin-bottom: 12px;
  }
  
  .form-card :deep(.arco-card-header) {
    padding: 10px 12px;
  }
  
  .form-card :deep(.arco-card-body) {
    padding: 12px;
  }
  
  .slot-item {
    padding: 10px;
  }
  
  .slot-item :deep(.arco-form-item) {
    margin-bottom: 8px;
  }
  
  .form-actions {
    padding: 12px;
  }
}
</style>
