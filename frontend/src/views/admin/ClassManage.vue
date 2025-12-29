<template>
  <a-card title="班级管理">
    <template #extra>
      <a-space>
        <a-input-search v-model="searchKey" placeholder="搜索班级" allow-clear style="width: 200px" />
        <a-button type="primary" @click="openModal()">
          <template #icon><icon-plus /></template>
          新建班级
        </a-button>
      </a-space>
    </template>
    
    <a-table
      :columns="columns"
      :data="filteredClasses"
      :loading="loading"
      :pagination="{ pageSize: 10, showTotal: true }"
    >
      <template #student_count="{ record }">
        <a-tag>{{ record.student_count || 0 }} 人</a-tag>
      </template>
      <template #operations="{ record }">
        <a-space>
          <a-button type="text" size="small" @click="openModal(record)">编辑</a-button>
          <a-popconfirm content="确定删除该班级？" @ok="deleteClass(record.id)">
            <a-button type="text" size="small" status="danger">删除</a-button>
          </a-popconfirm>
        </a-space>
      </template>
    </a-table>
  </a-card>
  
  <a-modal v-model:visible="showModal" :title="editingClass ? '编辑班级' : '新建班级'" @before-ok="handleSubmit" :ok-loading="submitting">
    <a-form :model="form" layout="vertical">
      <a-form-item field="name" label="班级名称" required>
        <a-input v-model="form.name" placeholder="请输入班级名称" />
      </a-form-item>
      <a-form-item field="description" label="描述">
        <a-textarea v-model="form.description" placeholder="请输入班级描述" :max-length="200" show-word-limit />
      </a-form-item>
    </a-form>
  </a-modal>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import adminApi from '../../api/admin'
import { Message } from '@arco-design/web-vue'

const loading = ref(false)
const submitting = ref(false)
const showModal = ref(false)
const searchKey = ref('')
const classes = ref<any[]>([])
const editingClass = ref<any>(null)

const form = reactive({ name: '', description: '' })

const columns = [
  { title: '班级名称', dataIndex: 'name' },
  { title: '描述', dataIndex: 'description', ellipsis: true },
  { title: '学生人数', slotName: 'student_count', width: 120 },
  { title: '操作', slotName: 'operations', width: 150 }
]

const filteredClasses = computed(() => {
  if (!searchKey.value) return classes.value
  return classes.value.filter(c => c.name.includes(searchKey.value))
})

onMounted(loadData)

async function loadData() {
  loading.value = true
  try {
    classes.value = await adminApi.getClasses()
  } finally {
    loading.value = false
  }
}

function openModal(cls?: any) {
  if (cls) {
    editingClass.value = cls
    form.name = cls.name
    form.description = cls.description || ''
  } else {
    editingClass.value = null
    form.name = ''
    form.description = ''
  }
  showModal.value = true
}

async function deleteClass(id: number) {
  try {
    await adminApi.deleteClass(id)
    Message.success('删除成功')
    await loadData()
  } catch (error: any) {
    Message.error(error.error?.message || '删除失败')
  }
}

async function handleSubmit(done: (closed: boolean) => void) {
  if (!form.name.trim()) {
    Message.warning('请输入班级名称')
    done(false)
    return
  }
  
  submitting.value = true
  try {
    if (editingClass.value) {
      await adminApi.updateClass(editingClass.value.id, form)
      Message.success('更新成功')
    } else {
      await adminApi.createClass(form)
      Message.success('添加成功')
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
