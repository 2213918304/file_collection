<template>
  <div class="login-container">
    <div class="login-box">
      <div class="login-header">
        <h2>文件收集系统</h2>
        <p>欢迎使用</p>
      </div>
      
      <a-tabs v-model:active-key="loginMode">
        <a-tab-pane key="quick" title="快捷登录">
          <a-form :model="quickForm" layout="vertical" @submit="handleQuickLogin">
            <a-form-item field="keyword" label="学号或姓名">
              <a-input v-model="quickForm.keyword" placeholder="请输入学号或姓名" size="large">
                <template #prefix><icon-user /></template>
              </a-input>
            </a-form-item>
            <a-form-item v-if="matchedStudents.length > 1" label="选择身份">
              <a-select v-model="quickForm.selectedId" placeholder="找到多个匹配，请选择" size="large">
                <a-option v-for="s in matchedStudents" :key="s.id" :value="s.id">
                  {{ s.name }} ({{ s.student_id }}) - {{ s.class_name }}
                </a-option>
              </a-select>
            </a-form-item>
            <a-form-item>
              <a-button type="primary" html-type="submit" long size="large" :loading="loading">
                快捷进入
              </a-button>
            </a-form-item>
          </a-form>
        </a-tab-pane>
        
        <a-tab-pane key="password" title="密码登录">
          <a-form :model="form" layout="vertical" @submit="handleSubmit">
            <a-form-item field="username" label="用户名/学号">
              <a-input v-model="form.username" placeholder="请输入用户名或学号" size="large">
                <template #prefix><icon-user /></template>
              </a-input>
            </a-form-item>
            <a-form-item field="password" label="密码">
              <a-input-password v-model="form.password" placeholder="请输入密码" size="large">
                <template #prefix><icon-lock /></template>
              </a-input-password>
            </a-form-item>
            <a-form-item>
              <a-button type="primary" html-type="submit" long size="large" :loading="loading">
                登录
              </a-button>
            </a-form-item>
          </a-form>
        </a-tab-pane>
      </a-tabs>
      
      <div class="login-footer">
        <span>还没有账号？</span>
        <a-link @click="$router.push('/register')">立即注册</a-link>
      </div>
    </div>
    
    <!-- 首次登录修改密码弹窗 -->
    <a-modal v-model:visible="showChangePassword" title="首次登录请修改密码" :closable="false" :mask-closable="false">
      <a-alert type="warning" style="margin-bottom: 16px">
        您正在使用默认密码，为了账户安全请修改密码
      </a-alert>
      <a-form :model="passwordForm" layout="vertical">
        <a-form-item label="新密码" required>
          <a-input-password v-model="passwordForm.newPassword" placeholder="请输入新密码" />
        </a-form-item>
        <a-form-item label="确认密码" required>
          <a-input-password v-model="passwordForm.confirmPassword" placeholder="请再次输入新密码" />
        </a-form-item>
      </a-form>
      <template #footer>
        <a-button @click="skipChangePassword">暂时跳过</a-button>
        <a-button type="primary" @click="changePassword" :loading="changingPassword">确认修改</a-button>
      </template>
    </a-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../../stores/user'
import authApi from '../../api/auth'
import { Message } from '@arco-design/web-vue'

const router = useRouter()
const userStore = useUserStore()
const loading = ref(false)
const loginMode = ref('quick')
const matchedStudents = ref<any[]>([])
const showChangePassword = ref(false)
const changingPassword = ref(false)

const form = reactive({
  username: '',
  password: ''
})

const quickForm = reactive({
  keyword: '',
  selectedId: undefined as number | undefined
})

const passwordForm = reactive({
  newPassword: '',
  confirmPassword: ''
})

// 监听关键词变化，搜索匹配的学生
let searchTimeout: any = null
watch(() => quickForm.keyword, (val) => {
  clearTimeout(searchTimeout)
  if (val && val.length >= 2) {
    searchTimeout = setTimeout(async () => {
      try {
        matchedStudents.value = await authApi.searchStudents(val)
        if (matchedStudents.value.length === 1) {
          quickForm.selectedId = matchedStudents.value[0].id
        }
      } catch (error) {
        matchedStudents.value = []
      }
    }, 300)
  } else {
    matchedStudents.value = []
  }
})

async function handleQuickLogin() {
  if (!quickForm.keyword) {
    Message.warning('请输入学号或姓名')
    return
  }
  
  loading.value = true
  
  try {
    // 如果还没有搜索结果，先搜索一次
    if (matchedStudents.value.length === 0 && quickForm.keyword.length >= 2) {
      matchedStudents.value = await authApi.searchStudents(quickForm.keyword)
      if (matchedStudents.value.length === 1) {
        quickForm.selectedId = matchedStudents.value[0].id
      }
    }
    
    if (matchedStudents.value.length === 0) {
      Message.warning('未找到匹配的学生，请检查输入')
      loading.value = false
      return
    }
    
    if (matchedStudents.value.length > 1 && !quickForm.selectedId) {
      Message.warning('找到多个匹配，请选择您的身份')
      loading.value = false
      return
    }
    
    const studentId = quickForm.selectedId || matchedStudents.value[0].id
    
    const response = await authApi.quickLogin(studentId)
    userStore.token = response.token
    userStore.user = response.user
    localStorage.setItem('token', response.token)
    
    Message.success('登录成功')
    
    // 检查是否需要修改密码
    if (!response.user.password_changed) {
      showChangePassword.value = true
    } else {
      router.push('/student')
    }
  } catch (error: any) {
    Message.error(error.error?.message || '登录失败')
  } finally {
    loading.value = false
  }
}

async function handleSubmit() {
  if (!form.username || !form.password) {
    Message.warning('请填写完整信息')
    return
  }
  
  loading.value = true
  try {
    await userStore.login(form.username, form.password)
    Message.success('登录成功')
    
    // 检查是否需要修改密码
    if (userStore.user && !userStore.user.password_changed) {
      showChangePassword.value = true
    } else if (userStore.user?.role === 'admin') {
      router.push('/admin')
    } else {
      router.push('/student')
    }
  } catch (error: any) {
    Message.error(error.error?.message || '登录失败')
  } finally {
    loading.value = false
  }
}

async function changePassword() {
  if (!passwordForm.newPassword) {
    Message.warning('请输入新密码')
    return
  }
  if (passwordForm.newPassword !== passwordForm.confirmPassword) {
    Message.warning('两次输入的密码不一致')
    return
  }
  if (passwordForm.newPassword.length < 6) {
    Message.warning('密码长度至少6位')
    return
  }
  
  changingPassword.value = true
  try {
    await authApi.changePassword(passwordForm.newPassword)
    Message.success('密码修改成功')
    showChangePassword.value = false
    
    if (userStore.user?.role === 'admin') {
      router.push('/admin')
    } else {
      router.push('/student')
    }
  } catch (error: any) {
    Message.error(error.error?.message || '修改失败')
  } finally {
    changingPassword.value = false
  }
}

function skipChangePassword() {
  showChangePassword.value = false
  if (userStore.user?.role === 'admin') {
    router.push('/admin')
  } else {
    router.push('/student')
  }
}
</script>

<style scoped>
.login-container {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  background: var(--color-fill-2);
  padding: 16px;
}

.login-box {
  width: 400px;
  max-width: 100%;
  padding: 32px;
  background: var(--color-bg-2);
  border-radius: 4px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}

.login-header {
  text-align: center;
  margin-bottom: 24px;
}

.login-header h2 {
  margin: 0 0 8px;
  font-size: 24px;
  font-weight: 500;
  color: var(--color-text-1);
}

.login-header p {
  margin: 0;
  color: var(--color-text-3);
}

.login-footer {
  text-align: center;
  margin-top: 16px;
  color: var(--color-text-3);
}

@media (max-width: 480px) {
  .login-box {
    padding: 24px 16px;
  }
  
  .login-header h2 {
    font-size: 20px;
  }
  
  :deep(.arco-tabs-nav-tab) {
    font-size: 14px;
  }
  
  :deep(.arco-form-item-label) {
    font-size: 13px;
  }
  
  :deep(.arco-modal) {
    width: 90% !important;
    max-width: 400px;
  }
}
</style>
