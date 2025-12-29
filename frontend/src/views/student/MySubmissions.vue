<template>
  <a-card title="我的提交">
    <a-spin :loading="loading">
      <a-table
        :columns="columns"
        :data="submissions"
        :pagination="{ pageSize: 10, showTotal: true }"
      >
        <template #is_late="{ record }">
          <a-tag :color="record.is_late ? 'orange' : 'green'" size="small">
            {{ record.is_late ? '迟交' : '按时' }}
          </a-tag>
        </template>
        <template #submitted_at="{ record }">
          {{ formatDate(record.submitted_at) }}
        </template>
        <template #actions="{ record }">
          <a-button type="text" size="small" @click="downloadFile(record)">
            <template #icon><icon-download /></template>
            下载
          </a-button>
        </template>
      </a-table>
      <a-empty v-if="submissions.length === 0" description="暂无提交记录" />
    </a-spin>
  </a-card>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import submissionApi from '../../api/submission'

const loading = ref(false)
const submissions = ref<any[]>([])

const columns = [
  { title: '任务', dataIndex: 'task.title' },
  { title: '文件名', dataIndex: 'renamed_filename', ellipsis: true },
  { title: '状态', slotName: 'is_late', width: 80 },
  { title: '提交时间', slotName: 'submitted_at', width: 160 },
  { title: '操作', slotName: 'actions', width: 80 }
]

onMounted(async () => {
  loading.value = true
  try {
    submissions.value = await submissionApi.getMySubmissions()
  } finally {
    loading.value = false
  }
})

function formatDate(date: string) {
  return new Date(date).toLocaleString('zh-CN')
}

async function downloadFile(record: any) {
  const blob = await submissionApi.download(record.id)
  const url = URL.createObjectURL(blob as Blob)
  const a = document.createElement('a')
  a.href = url
  a.download = record.renamed_filename
  a.click()
  URL.revokeObjectURL(url)
}
</script>
