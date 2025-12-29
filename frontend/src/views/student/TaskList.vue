<template>
  <a-card title="任务列表">
    <template #extra>
      <a-space>
        <a-radio-group v-model="filterStatus" type="button" size="small">
          <a-radio value="all">全部</a-radio>
          <a-radio value="active">进行中</a-radio>
          <a-radio value="overdue">已截止</a-radio>
        </a-radio-group>
        <a-input-search v-model="searchKey" placeholder="搜索任务" allow-clear style="width: 180px" />
      </a-space>
    </template>
    
    <a-table
      :columns="columns"
      :data="filteredTasks"
      :loading="loading"
      :pagination="{ pageSize: 10, showTotal: true }"
    >
      <template #title="{ record }">
        <a-link @click="goToDetail(record.id)">{{ record.title }}</a-link>
      </template>
      <template #deadline="{ record }">
        {{ formatDate(record.deadline) }}
      </template>
      <template #status="{ record }">
        <a-tag v-if="record.is_overdue" color="red" size="small">已截止</a-tag>
        <a-tag v-else-if="isNearDeadline(record.deadline)" color="orangered" size="small">即将截止</a-tag>
        <a-tag v-else color="green" size="small">进行中</a-tag>
      </template>
      <template #operations="{ record }">
        <a-button type="primary" size="small" @click="goToDetail(record.id)">
          {{ record.is_overdue ? '查看' : '提交' }}
        </a-button>
      </template>
    </a-table>
  </a-card>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import taskApi from '../../api/task'

const router = useRouter()
const loading = ref(false)
const searchKey = ref('')
const filterStatus = ref('all')
const tasks = ref<any[]>([])

const columns = [
  { title: '任务名称', slotName: 'title' },
  { title: '描述', dataIndex: 'description', ellipsis: true },
  { title: '截止时间', slotName: 'deadline', width: 160 },
  { title: '状态', slotName: 'status', width: 100 },
  { title: '操作', slotName: 'operations', width: 100 }
]

const filteredTasks = computed(() => {
  let result = tasks.value
  
  if (filterStatus.value === 'active') {
    result = result.filter(t => !t.is_overdue)
  } else if (filterStatus.value === 'overdue') {
    result = result.filter(t => t.is_overdue)
  }
  
  if (searchKey.value) {
    result = result.filter(t => t.title.includes(searchKey.value))
  }
  
  return result
})

onMounted(async () => {
  loading.value = true
  try {
    tasks.value = await taskApi.getTasks()
  } finally {
    loading.value = false
  }
})

function formatDate(date: string) {
  return new Date(date).toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

function isNearDeadline(deadline: string) {
  const diff = new Date(deadline).getTime() - Date.now()
  return diff > 0 && diff < 24 * 60 * 60 * 1000
}

function goToDetail(id: number) {
  router.push(`/student/tasks/${id}`)
}
</script>

<style scoped>
.task-list-card {
  height: 100%;
  overflow: auto;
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
  
  :deep(.arco-radio-group) {
    width: 100%;
  }
  
  :deep(.arco-input-search) {
    width: 100% !important;
  }
  
  :deep(.arco-table) {
    font-size: 12px;
  }
  
  :deep(.arco-table-th),
  :deep(.arco-table-td) {
    padding: 8px 6px !important;
  }
  
  :deep(.arco-table-cell) {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
}
</style>
