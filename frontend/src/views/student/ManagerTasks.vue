<template>
  <div class="manager-tasks-page">
    <a-card title="我的任务" class="task-card">
      <template #extra>
        <a-button type="primary" @click="$router.push({ name: 'ManagerCreateTask' })">
          <template #icon><icon-plus /></template>发布任务
        </a-button>
      </template>
      
      <div class="table-container">
        <a-table 
          :columns="columns" 
          :data="tasks" 
          :loading="loading" 
          :pagination="{ pageSize: 10 }"
          :scroll="{ x: 600 }"
        >
          <template #title="{ record }">
            <a-link @click="viewStats(record)">{{ record.title }}</a-link>
          </template>
          <template #deadline="{ record }">
            <span :style="{ color: record.is_overdue ? 'rgb(var(--danger-6))' : '' }">
              {{ formatDate(record.deadline) }}
            </span>
          </template>
          <template #status="{ record }">
            <a-tag :color="record.is_overdue ? 'red' : 'green'" size="small">
              {{ record.is_overdue ? '已截止' : '进行中' }}
            </a-tag>
          </template>
          <template #operations="{ record }">
            <a-space>
              <a-button type="text" size="small" @click="viewStats(record)">
                <template #icon><icon-bar-chart /></template>统计
              </a-button>
              <a-button type="text" size="small" @click="editTask(record)">
                <template #icon><icon-edit /></template>编辑
              </a-button>
              <a-popconfirm content="确定删除？" @ok="deleteTask(record.id)">
                <a-button type="text" size="small" status="danger">
                  <template #icon><icon-delete /></template>删除
                </a-button>
              </a-popconfirm>
            </a-space>
          </template>
        </a-table>
      </div>
    </a-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import taskApi from '../../api/task'
import { Message } from '@arco-design/web-vue'

const router = useRouter()
const loading = ref(false)
const tasks = ref<any[]>([])

const columns = [
  { title: '任务名称', slotName: 'title', ellipsis: true },
  { title: '截止时间', slotName: 'deadline', width: 150 },
  { title: '状态', slotName: 'status', width: 80 },
  { title: '操作', slotName: 'operations', width: 180 }
]

function formatDate(d: string) {
  return d ? new Date(d).toLocaleString('zh-CN', {
    month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit'
  }) : '-'
}

onMounted(loadTasks)

async function loadTasks() {
  loading.value = true
  try {
    tasks.value = await taskApi.getMyManagedTasks()
  } finally {
    loading.value = false
  }
}

function viewStats(task: any) {
  router.push({ name: 'ManagerTaskStats', params: { id: task.id } })
}

function editTask(task: any) {
  router.push({ name: 'ManagerEditTask', params: { id: task.id } })
}

async function deleteTask(id: number) {
  try {
    await taskApi.deleteTask(id)
    Message.success('删除成功')
    loadTasks()
  } catch (e: any) {
    Message.error(e.error?.message || '删除失败')
  }
}
</script>

<style scoped>
.manager-tasks-page {
  height: 100%;
  overflow-y: auto;
  padding: 0;
}

.task-card {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.task-card :deep(.arco-card-body) {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.table-container {
  flex: 1;
  overflow: auto;
}

@media (max-width: 768px) {
  .task-card :deep(.arco-card-header) {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }
  
  .task-card :deep(.arco-card-header-extra) {
    width: 100%;
  }
  
  .task-card :deep(.arco-card-header-extra .arco-btn) {
    width: 100%;
  }
  
  :deep(.arco-table) {
    font-size: 12px;
  }
  
  :deep(.arco-table-th),
  :deep(.arco-table-td) {
    padding: 8px 6px !important;
  }
}
</style>
