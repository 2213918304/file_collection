<template>
  <div>
    <a-row :gutter="16">
      <a-col :span="6">
        <a-card>
          <a-statistic title="进行中任务" :value="stats.active_tasks">
            <template #prefix>
              <icon-file style="color: rgb(var(--primary-6))" />
            </template>
          </a-statistic>
        </a-card>
      </a-col>
      <a-col :span="6">
        <a-card>
          <a-statistic title="总学生数" :value="stats.total_students">
            <template #prefix>
              <icon-user style="color: rgb(var(--success-6))" />
            </template>
          </a-statistic>
        </a-card>
      </a-col>
      <a-col :span="6">
        <a-card>
          <a-statistic title="今日提交" :value="stats.today_submissions">
            <template #prefix>
              <icon-upload style="color: rgb(var(--warning-6))" />
            </template>
          </a-statistic>
        </a-card>
      </a-col>
      <a-col :span="6">
        <a-card>
          <a-statistic title="班级数量" :value="stats.total_classes">
            <template #prefix>
              <icon-user-group style="color: rgb(var(--danger-6))" />
            </template>
          </a-statistic>
        </a-card>
      </a-col>
    </a-row>

    <a-row :gutter="16" style="margin-top: 16px">
      <a-col :span="12">
        <a-card title="最近任务">
          <a-table :columns="taskColumns" :data="recentTasks" :pagination="false" size="small">
            <template #title="{ record }">
              <a-link @click="$router.push(`/admin/tasks/${record.id}/statistics`)">
                {{ record.title }}
              </a-link>
            </template>
            <template #status="{ record }">
              <a-tag v-if="record.is_overdue" color="red" size="small">已截止</a-tag>
              <a-tag v-else color="green" size="small">进行中</a-tag>
            </template>
          </a-table>
        </a-card>
      </a-col>
      <a-col :span="12">
        <a-card title="最近提交">
          <a-table :columns="submissionColumns" :data="recentSubmissions" :pagination="false" size="small">
            <template #submitted_at="{ record }">
              {{ formatDate(record.submitted_at) }}
            </template>
          </a-table>
        </a-card>
      </a-col>
    </a-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import adminApi from '../../api/admin'

const stats = ref({
  active_tasks: 0,
  total_students: 0,
  today_submissions: 0,
  total_classes: 0
})

const recentTasks = ref<any[]>([])
const recentSubmissions = ref<any[]>([])

const taskColumns = [
  { title: '任务名称', slotName: 'title' },
  { title: '状态', slotName: 'status', width: 80 }
]

const submissionColumns = [
  { title: '学生', dataIndex: 'user.name', width: 100 },
  { title: '任务', dataIndex: 'task.title' },
  { title: '时间', slotName: 'submitted_at', width: 140 }
]

onMounted(async () => {
  try {
    const data = await adminApi.getDashboard()
    stats.value = data.stats || stats.value
    recentTasks.value = data.recent_tasks || []
    recentSubmissions.value = data.recent_submissions || []
  } catch (error) {
    console.error('Failed to load dashboard')
  }
})

function formatDate(date: string) {
  if (!date) return '-'
  return new Date(date).toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}
</script>
