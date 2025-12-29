<template>
  <div class="settings-page">
    <a-row :gutter="16">
      <!-- 个人信息 -->
      <a-col :span="12">
        <a-card title="个人信息">
          <a-form :model="profileForm" layout="vertical">
            <a-form-item label="姓名">
              <a-input v-model="profileForm.name" placeholder="请输入姓名" />
            </a-form-item>
            <a-form-item label="学号">
              <a-input v-model="profileForm.student_id" disabled />
            </a-form-item>
            <a-form-item label="班级">
              <a-select v-model="profileForm.class_id" placeholder="请选择班级">
                <a-option v-for="c in classes" :key="c.id" :value="c.id">{{ c.name }}</a-option>
              </a-select>
            </a-form-item>
            <a-form-item label="邮箱">
              <a-input v-model="profileForm.email" placeholder="请输入邮箱" />
            </a-form-item>
            <a-form-item v-for="field in customFields" :key="field.name" :label="field.label">
              <a-input v-if="field.field_type === 'text'" v-model="profileForm.custom_fields[field.name]" :placeholder="field.placeholder" />
              <a-select v-else-if="field.field_type === 'select'" v-model="profileForm.custom_fields[field.name]" :placeholder="`请选择${field.label}`">
                <a-option v-for="opt in field.options" :key="opt" :value="opt">{{ opt }}</a-option>
              </a-select>
            </a-form-item>
            <a-form-item>
              <a-button type="primary" :loading="profileSaving" @click="saveProfile">保存信息</a-button>
            </a-form-item>
          </a-form>
        </a-card>
      </a-col>
      
      <!-- 安全设置 -->
      <a-col :span="12">
        <a-card title="安全设置" style="margin-bottom: 16px">
          <a-form layout="vertical">
            <a-form-item label="快捷登录">
              <a-switch v-model="allowQuickLogin" @change="handleQuickLoginChange" />
              <template #help>
                <span v-if="allowQuickLogin">开启后可通过学号快速登录，无需密码</span>
                <span v-else>关闭后必须使用密码登录</span>
              </template>
            </a-form-item>
          </a-form>
        </a-card>
        
        <a-card title="修改密码">
          <a-form :model="passwordForm" layout="vertical">
            <a-form-item v-if="!allowQuickLogin && userStore.user?.password_changed" label="原密码">
              <a-input-password v-model="passwordForm.old_password" placeholder="请输入原密码" />
            </a-form-item>
            <a-form-item label="新密码">
              <a-input-password v-model="passwordForm.new_password" placeholder="请输入新密码（至少6位）" />
            </a-form-item>
            <a-form-item label="确认密码">
              <a-input-password v-model="passwordForm.confirm_password" placeholder="请再次输入新密码" />
            </a-form-item>
            <a-form-item>
              <a-button type="primary" :loading="passwordSaving" @click="changePassword">修改密码</a-button>
            </a-form-item>
          </a-form>
        </a-card>
      </a-col>
    </a-row>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useUserStore } from '../../stores/user'
import api from '../../api/index'
import adminApi from '../../api/admin'
import { Message } from '@arco-design/web-vue'

const userStore = useUserStore()
const classes = ref<any[]>([])
const customFields = ref<any[]>([])
const profileSaving = ref(false)
const passwordSaving = ref(false)
const allowQuickLogin = ref(true)

const profileForm = reactive({
  name: '',
  student_id: '',
  class_id: null as number | null,
  email: '',
  custom_fields: {} as Record<string, string>
})

const passwordForm = reactive({
  old_password: '',
  new_password: '',
  confirm_password: ''
})

onMounted(async () => {
  // 加载数据
  const [classesData, fieldsData] = await Promise.all([
    adminApi.getClasses(),
    adminApi.getCustomFields()
  ])
  classes.value = classesData
  customFields.value = fieldsData
  
  // 填充当前用户信息
  const user = userStore.user
  if (user) {
    profileForm.name = user.name || ''
    profileForm.student_id = user.student_id || ''
    profileForm.class_id = user.class_id
    profileForm.email = user.email || ''
    profileForm.custom_fields = { ...(user.custom_fields || {}) }
    allowQuickLogin.value = user.allow_quick_login !== false
  }
})

async function saveProfile() {
  profileSaving.value = true
  try {
    const updatedUser = await api.post('/auth/update-profile', {
      name: profileForm.name,
      class_id: profileForm.class_id,
      email: profileForm.email,
      custom_fields: profileForm.custom_fields
    })
    userStore.setUser(updatedUser)
    Message.success('保存成功')
  } catch (e: any) {
    Message.error(e.error?.message || '保存失败')
  } finally {
    profileSaving.value = false
  }
}

async function handleQuickLoginChange(value: boolean) {
  // 如果要禁用快捷登录，检查是否已设置密码
  if (!value && !userStore.user?.password_changed) {
    Message.warning('请先设置密码后再禁用快捷登录')
    allowQuickLogin.value = true
    return
  }
  
  try {
    const updatedUser = await api.post('/auth/update-settings', {
      allow_quick_login: value
    })
    userStore.setUser(updatedUser)
    Message.success(value ? '已开启快捷登录' : '已关闭快捷登录')
  } catch (e: any) {
    Message.error(e.error?.message || '设置失败')
    allowQuickLogin.value = !value
  }
}

async function changePassword() {
  if (!passwordForm.new_password || passwordForm.new_password.length < 6) {
    Message.warning('密码长度至少6位')
    return
  }
  if (passwordForm.new_password !== passwordForm.confirm_password) {
    Message.warning('两次输入的密码不一致')
    return
  }
  
  passwordSaving.value = true
  try {
    await api.post('/auth/change-password', {
      old_password: passwordForm.old_password,
      new_password: passwordForm.new_password
    })
    Message.success('密码修改成功')
    passwordForm.old_password = ''
    passwordForm.new_password = ''
    passwordForm.confirm_password = ''
    // 更新用户状态
    userStore.user!.password_changed = true
  } catch (e: any) {
    Message.error(e.error?.message || '修改失败')
  } finally {
    passwordSaving.value = false
  }
}
</script>

<style scoped>
.settings-page {
  height: 100%;
  overflow: auto;
}
</style>
