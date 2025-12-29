<template>
  <div class="task-stats-page">
    <a-page-header :title="task?.title || '任务统计'" @back="$router.back()">
      <template #extra>
        <a-button @click="downloadAll" :loading="downloading">
          <template #icon><icon-download /></template>打包下载
        </a-button>
      </template>
    </a-page-header>
    
    <div class="stats-content">
      <a-spin :loading="loading" style="width: 100%">
        <!-- 统计卡片 -->
        <a-row :gutter="12" class="stats-row">
          <a-col :xs="8" :sm="6">
            <a-statistic title="应交" :value="stats.total" />
          </a-col>
          <a-col :xs="8" :sm="6">
            <a-statistic title="已交" :value="stats.submitted" value-style="color: rgb(var(--success-6))" />
          </a-col>
          <a-col :xs="8" :sm="6">
            <a-statistic title="未交" :value="stats.not_submitted" value-style="color: rgb(var(--danger-6))" />
          </a-col>
          <a-col :xs="24" :sm="6">
            <a-statistic title="迟交" :value="stats.late" value-style="color: rgb(var(--warning-6))" />
          </a-col>
        </a-row>
        
        <!-- 提交列表 -->
        <a-card title="已提交学生" class="list-card">
          <div class="table-container">
            <a-table 
              :columns="columns" 
              :data="submittedList" 
              :pagination="{ pageSize: 10 }"
              :scroll="{ x: 500 }"
              size="small"
            >
              <template #status="{ record }">
                <a-tag v-if="hasRejected(record)" color="red" size="small">已打回</a-tag>
                <a-tag v-else-if="record.is_late" color="orange" size="small">迟交</a-tag>
                <a-tag v-else color="green" size="small">正常</a-tag>
              </template>
              <template #operations="{ record }">
                <a-space size="mini">
                  <a-button type="text" size="mini" @click="viewSubmissions(record)">
                    <template #icon><icon-eye /></template>
                  </a-button>
                  <a-button type="text" size="mini" status="warning" @click="rejectLatest(record)">
                    <template #icon><icon-undo /></template>
                  </a-button>
                </a-space>
              </template>
            </a-table>
          </div>
        </a-card>
        
        <!-- 未提交列表 -->
        <a-card title="未提交学生" class="list-card" style="margin-top: 12px">
          <div class="table-container">
            <a-table 
              :columns="notSubmittedColumns" 
              :data="notSubmittedList" 
              :pagination="{ pageSize: 10 }"
              :scroll="{ x: 400 }"
              size="small"
            />
          </div>
        </a-card>
      </a-spin>
    </div>

    <!-- 查看提交详情弹窗 -->
    <a-modal v-model:visible="detailVisible" title="提交详情" :footer="false" width="90%" style="max-width: 600px">
      <div v-if="currentStudent">
        <div class="student-info">
          <span><strong>学号：</strong>{{ currentStudent.student_id }}</span>
          <span><strong>姓名：</strong>{{ currentStudent.name }}</span>
          <span><strong>班级：</strong>{{ currentStudent.class_name }}</span>
        </div>
        <a-table :columns="detailColumns" :data="currentStudent.submissions" :pagination="false" size="small">
          <template #status="{ record }">
            <a-tag v-if="record.status === 'rejected'" color="red" size="small">已打回</a-tag>
            <a-tag v-else color="green" size="small">正常</a-tag>
          </template>
          <template #operations="{ record }">
            <a-space size="mini">
              <a-button type="text" size="mini" @click="downloadFile(record)">
                <template #icon><icon-download /></template>
              </a-button>
              <a-button v-if="record.status !== 'rejected'" type="text" size="mini" status="warning" @click="rejectFile(record)">
                <template #icon><icon-undo /></template>
              </a-button>
            </a-space>
          </template>
        </a-table>
      </div>
    </a-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import taskApi from '../../api/task'
import adminApi from '../../api/admin'
import { Message } from '@arco-design/web-vue'

const route = useRoute()
const taskId = Number(route.params.id)
const loading = ref(false)
const downloading = ref(false)
const task = ref<any>(null)
const submittedList = ref<any[]>([])
const notSubmittedList = ref<any[]>([])
const stats = reactive({ total: 0, submitted: 0, not_submitted: 0, late: 0 })
const detailVisible = ref(false)
const currentStudent = ref<any>(null)

const columns = [
  { title: '学号', dataIndex: 'student_id', width: 100 },
  { title: '姓名', dataIndex: 'name', width: 80 },
  { title: '班级', dataIndex: 'class_name', width: 100, ellipsis: true },
  { title: '提交数', dataIndex: 'submission_count', width: 60 },
  { title: '状态', slotName: 'status', width: 70 },
  { title: '操作', slotName: 'operations', width: 80 }
]

const notSubmittedColumns = [
  { title: '学号', dataIndex: 'student_id', width: 100 },
  { title: '姓名', dataIndex: 'name', width: 80 },
  { title: '班级', dataIndex: 'class_name', ellipsis: true }
]

const detailColumns = [
  { title: '文件名', dataIndex: 'renamed_filename', ellipsis: true },
  { title: '槽位', dataIndex: 'slot_name', width: 80 },
  { title: '状态', slotName: 'status', width: 60 },
  { title: '操作', slotName: 'operations', width: 80 }
]

onMounted(loadData)

async function loadData() {
  loading.value = true
  try {
    task.value = await taskApi.getTask(taskId)
    const data = await taskApi.getTaskStatistics(taskId)
    submittedList.value = data.submitted || []
    notSubmittedList.value = data.not_submitted || []
    stats.total = data.total_count || 0
    stats.submitted = data.submitted_count || 0
    stats.not_submitted = data.not_submitted_count || 0
    stats.late = data.late_count || 0
  } finally {
    loading.value = false
  }
}

function hasRejected(record: any) {
  return record.submissions?.some((s: any) => s.status === 'rejected')
}

function viewSubmissions(record: any) {
  currentStudent.value = record
  detailVisible.value = true
}

async function downloadFile(sub: any) {
  try {
    const blob = await adminApi.downloadSubmission(sub.id) as Blob
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = sub.renamed_filename || sub.original_filename
    a.click()
  } catch {
    Message.error('下载失败')
  }
}

async function rejectFile(sub: any) {
  try {
    await adminApi.rejectSubmission(sub.id)
    Message.success('已打回')
    sub.status = 'rejected'
  } catch (e: any) {
    Message.error(e.error?.message || '操作失败')
  }
}

async function rejectLatest(record: any) {
  const latestSub = record.submissions?.[0]
  if (!latestSub) {
    Message.warning('没有可打回的提交')
    return
  }
  if (latestSub.status === 'rejected') {
    Message.warning('最新提交已被打回')
    return
  }
  try {
    await adminApi.rejectSubmission(latestSub.id)
    Message.success('已打回最新提交')
    latestSub.status = 'rejected'
  } catch (e: any) {
    Message.error(e.error?.message || '操作失败')
  }
}

async function downloadAll() {
  downloading.value = true
  try {
    const blob = await taskApi.downloadAllSubmissions(taskId) as Blob
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `${task.value?.title || '作业'}.zip`
    a.click()
  } catch {
    Message.error('下载失败')
  } finally {
    downloading.value = false
  }
}
</script>

<style scoped>
.task-stats-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.stats-content {
  flex: 1;
  overflow-y: auto;
  padding: 0 16px 16px;
}

.stats-row {
  margin-bottom: 16px;
}

.list-card {
  margin-bottom: 0;
}

.list-card :deep(.arco-card-body) {
  padding: 12px;
}

.table-container {
  overflow: auto;
}

.student-info {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin-bottom: 16px;
  padding: 12px;
  background: var(--color-fill-1);
  border-radius: 4px;
  font-size: 13px;
}

@media (max-width: 768px) {
  .stats-content {
    padding: 0 8px 8px;
  }
  
  :deep(.arco-page-header) {
    padding: 8px 12px;
  }
  
  :deep(.arco-page-header-title) {
    font-size: 16px;
  }
  
  :deep(.arco-statistic-title) {
    font-size: 12px;
  }
  
  :deep(.arco-statistic-value) {
    font-size: 20px;
  }
  
  .student-info {
    flex-direction: column;
    gap: 8px;
  }
}
</style>
