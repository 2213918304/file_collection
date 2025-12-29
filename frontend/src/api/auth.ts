import api from './index'

export default {
  login(username: string, password: string) {
    return api.post('/auth/login', { username, password })
  },

  register(data: {
    username: string
    password: string
    email: string
    student_id: string
    name: string
    class_id: number
    custom_fields?: Record<string, any>
  }) {
    return api.post('/auth/register', data)
  },

  getMe() {
    return api.get('/auth/me')
  },

  // 快捷登录相关
  searchStudents(keyword: string) {
    return api.get('/auth/search-students', { params: { keyword } })
  },

  quickLogin(studentId: number) {
    return api.post('/auth/quick-login', { student_id: studentId })
  },

  changePassword(newPassword: string) {
    return api.post('/auth/change-password', { new_password: newPassword })
  }
}
