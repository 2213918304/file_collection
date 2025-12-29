import api from './index'

export default {
  upload(taskId: number, file: File) {
    const formData = new FormData()
    formData.append('task_id', taskId.toString())
    formData.append('file', file)
    return api.post('/submissions', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },

  submit(formData: FormData) {
    return api.post('/submissions', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },

  // 批量提交多个文件（多文件模式）
  submitBatch(formData: FormData) {
    return api.post('/submissions/batch', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },

  getMySubmissions() {
    return api.get('/submissions/my')
  },

  download(id: number) {
    return api.get(`/submissions/${id}/download`, { responseType: 'blob' })
  },

  delete(id: number) {
    return api.delete(`/submissions/${id}`)
  },

  verifyPassword(password: string) {
    return api.post('/auth/verify-password', { password })
  }
}
