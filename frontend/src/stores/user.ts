import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '../api/auth'

interface User {
  id: number
  username: string
  email: string
  role: 'student' | 'admin'
  student_id?: string
  name?: string
  class_id?: number
  class_name?: string
  custom_fields?: Record<string, any>
  password_changed?: boolean
  allow_quick_login?: boolean
  profile_completed?: boolean
  can_manage?: boolean
}

export const useUserStore = defineStore('user', () => {
  const user = ref<User | null>(null)
  const token = ref<string | null>(localStorage.getItem('token'))

  const isLoggedIn = computed(() => !!token.value)
  const isAdmin = computed(() => user.value?.role === 'admin')

  async function login(username: string, password: string) {
    const response = await api.login(username, password)
    token.value = response.token
    user.value = response.user
    localStorage.setItem('token', response.token)
    return response
  }

  async function register(data: {
    username: string
    password: string
    email: string
    student_id: string
    name: string
    class_id: number
    custom_fields?: Record<string, any>
  }) {
    const response = await api.register(data)
    token.value = response.token
    user.value = response.user
    localStorage.setItem('token', response.token)
    return response
  }

  async function fetchUser() {
    if (!token.value) return
    try {
      const response = await api.getMe()
      user.value = response
    } catch (error) {
      logout()
    }
  }

  function logout() {
    user.value = null
    token.value = null
    localStorage.removeItem('token')
  }

  function setUser(userData: User) {
    user.value = userData
  }

  return {
    user,
    token,
    isLoggedIn,
    isAdmin,
    login,
    register,
    fetchUser,
    logout,
    setUser
  }
})
