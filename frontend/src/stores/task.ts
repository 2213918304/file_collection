import { defineStore } from 'pinia'
import { ref } from 'vue'
import taskApi from '../api/task'

interface Task {
  id: number
  title: string
  description?: string
  deadline: string
  naming_rule: string
  allowed_formats: string[]
  max_file_size: number
  created_by?: number
  created_at: string
  is_overdue: boolean
  classes?: { id: number; name: string }[]
  class_ids?: number[]
}

export const useTaskStore = defineStore('task', () => {
  const tasks = ref<Task[]>([])
  const currentTask = ref<Task | null>(null)
  const loading = ref(false)

  async function fetchTasks(classId?: number) {
    loading.value = true
    try {
      tasks.value = await taskApi.getTasks(classId)
    } finally {
      loading.value = false
    }
  }

  async function fetchTask(id: number) {
    loading.value = true
    try {
      currentTask.value = await taskApi.getTask(id)
    } finally {
      loading.value = false
    }
  }

  async function createTask(data: Partial<Task>) {
    const task = await taskApi.createTask(data)
    tasks.value.unshift(task)
    return task
  }

  async function updateTask(id: number, data: Partial<Task>) {
    const task = await taskApi.updateTask(id, data)
    const index = tasks.value.findIndex(t => t.id === id)
    if (index !== -1) {
      tasks.value[index] = task
    }
    return task
  }

  async function deleteTask(id: number) {
    await taskApi.deleteTask(id)
    tasks.value = tasks.value.filter(t => t.id !== id)
  }

  return {
    tasks,
    currentTask,
    loading,
    fetchTasks,
    fetchTask,
    createTask,
    updateTask,
    deleteTask
  }
})
