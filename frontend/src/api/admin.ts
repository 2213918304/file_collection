import api from './index'

export default {
  // Dashboard
  getDashboard() {
    return api.get('/dashboard')
  },

  // Classes
  getClasses() {
    return api.get('/classes')
  },
  createClass(data: { name: string; description?: string }) {
    return api.post('/classes', data)
  },
  updateClass(id: number, data: { name: string; description?: string }) {
    return api.put(`/classes/${id}`, data)
  },
  deleteClass(id: number) {
    return api.delete(`/classes/${id}`)
  },

  // Custom Fields
  getCustomFields() {
    return api.get('/custom-fields')
  },
  createCustomField(data: { name: string; label: string; field_type?: string; options?: string[]; required?: boolean; placeholder?: string }) {
    return api.post('/custom-fields', data)
  },
  updateCustomField(id: number, data: any) {
    return api.put(`/custom-fields/${id}`, data)
  },
  deleteCustomField(id: number) {
    return api.delete(`/custom-fields/${id}`)
  },
  getAvailableVariables() {
    return api.get('/custom-fields/available-variables')
  },

  // Students
  getStudents(classId?: number) {
    return api.get('/students', { params: { class_id: classId } })
  },
  updateStudent(id: number, data: any) {
    return api.put(`/students/${id}`, data)
  },
  deleteStudent(id: number) {
    return api.delete(`/students/${id}`)
  },
  resetStudentPassword(id: number) {
    return api.post(`/students/${id}/reset-password`)
  },
  getStudentSubmissions(studentId: number) {
    return api.get(`/students/${studentId}/submissions`)
  },
  importStudents(file: File, duplicateAction: 'skip' | 'overwrite' = 'skip') {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('duplicate_action', duplicateAction)
    return api.post('/students/import', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  exportNotSubmitted(taskId: number) {
    return api.get('/students/export-not-submitted', {
      params: { task_id: taskId },
      responseType: 'blob'
    })
  },

  // Settings
  getSettings() {
    return api.get('/settings')
  },
  updateSettings(data: Record<string, string>) {
    return api.put('/settings', data)
  },

  // Email Templates
  getEmailTemplates() {
    return api.get('/notifications/templates')
  },
  createEmailTemplate(data: { name: string; subject: string; body: string; scene?: string; is_default?: boolean }) {
    return api.post('/notifications/templates', data)
  },
  updateEmailTemplate(id: number, data: { name: string; subject: string; body: string; scene?: string; is_default?: boolean }) {
    return api.put(`/notifications/templates/${id}`, data)
  },
  deleteEmailTemplate(id: number) {
    return api.delete(`/notifications/templates/${id}`)
  },

  // Notifications
  sendReminder(taskId: number, studentIds?: number[], templateId?: number) {
    return api.post('/notifications/remind', {
      task_id: taskId,
      student_ids: studentIds,
      template_id: templateId
    })
  },
  sendEmail(data: { template_id: number; task_id: number; target: string }) {
    return api.post('/notifications/send', data)
  },
  testSendEmail(data: { email: string; subject: string; body: string; task_id?: number }) {
    return api.post('/notifications/test-send', data)
  },

  // Submissions management
  downloadSubmission(id: number) {
    return api.get(`/submissions/${id}/download`, { responseType: 'blob' })
  },
  rejectSubmission(id: number) {
    return api.post(`/submissions/${id}/reject`)
  },
  deleteSubmission(id: number) {
    return api.delete(`/submissions/admin/${id}`)
  }
}
