import api from './index'

export default {
  getTasks(classId?: number) {
    return api.get('/tasks', { params: { class_id: classId } })
  },

  getTask(id: number) {
    return api.get(`/tasks/${id}`)
  },

  createTask(data: any) {
    return api.post('/tasks', data)
  },

  updateTask(id: number, data: any) {
    return api.put(`/tasks/${id}`, data)
  },

  deleteTask(id: number) {
    return api.delete(`/tasks/${id}`)
  },

  getStatistics(id: number) {
    return api.get(`/tasks/${id}/statistics`)
  },

  getTaskStatistics(id: number) {
    return api.get(`/tasks/${id}/statistics`)
  },

  getSubmissions(id: number, params?: { class_id?: number; status?: string }) {
    return api.get(`/tasks/${id}/submissions`, { params })
  },

  downloadAll(id: number) {
    return api.get(`/tasks/${id}/download`, { responseType: 'blob' })
  },

  downloadSubmission(taskId: number, submissionId: number) {
    return api.get(`/submissions/${submissionId}/download`, { responseType: 'blob' })
  },

  previewSubmission(submissionId: number) {
    return api.get(`/submissions/${submissionId}/preview`, { responseType: 'blob' })
  },

  downloadAllSubmissions(taskId: number, mode?: string) {
    return api.get(`/tasks/${taskId}/download`, { 
      params: { mode },
      responseType: 'blob' 
    })
  },

  // Manager-specific methods - 获取自己创建的任务
  getMyManagedTasks() {
    return api.get('/tasks', { params: { mode: 'manage' } })
  }
}
