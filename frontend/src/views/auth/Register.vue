<template>
  <div class="register-container">
    <div class="register-box">
      <div class="register-header">
        <h2>文件收集系统</h2>
        <p>学生注册</p>
      </div>
      <a-form :model="form" layout="vertical" @submit="handleSubmit">
        <a-form-item field="student_id" label="学号" :rules="[{ required: true, message: '请输入学号' }]">
          <a-input v-model="form.student_id" placeholder="请输入学号" size="large" />
        </a-form-item>
        <a-form-item field="name" label="姓名" :rules="[{ required: true, message: '请输入姓名' }]">
          <a-input v-model="form.name" placeholder="请输入姓名" size="large" />
        </a-form-item>
        <a-form-item field="email" label="邮箱" :rules="[{ required: true, message: '请输入邮箱' }]">
          <a-input v-model="form.email" placeholder="请输入邮箱" size="large" />
        </a-form-item>
        <a-form-item field="class_id" label="班级" :rules="[{ required: true, message: '请选择班级' }]">
          <a-select v-model="form.class_id" placeholder="请选择班级" size="large">
            <a-option v-for="c in classes" :key="c.id" :value="c.id">{{ c.name }}</a-option>
          </a-select>
        </a-form-item>
        <a-form-item field="password" label="密码" :rules="[{ required: true, message: '请输入密码' }]">
          <a-input-password v-model="form.password" placeholder="请输入密码" size="large" />
        </a-form-item>
        <a-form-item>
          <a-button type="primary" html-type="submit" long size="large" :loading="loading">
            注册
          </a-button>
        </a-form-item>
      </a-form>
      <div class="register-footer">
        <span>已有账号？</span>
        <a-link @click="$router.push('/login')">立即登录</a-link>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import authApi from '../../api/auth'
import adminApi from '../../api/admin'
import { Message } from '@arco-design/web-vue'

const router = useRouter()
const loading = ref(false)
const classes = ref<any[]>([])

const form = reactive({
  student_id: '',
  name: '',
  email: '',
  class_id: undefined as number | undefined,
  password: ''
})

onMounted(async () => {
  try {
    classes.value = await adminApi.getClasses()
  } catch (error) {
    console.error('Failed to load classes')
  }
})

async function handleSubmit() {
  if (!form.student_id || !form.name || !form.email || !form.class_id || !form.password) {
    Message.warning('请填写完整信息')
    return
  }
  
  loading.value = true
  try {
    // 使用学号作为用户名
    await authApi.register({
      ...form,
      username: form.student_id
    })
    Message.success('注册成功，请登录')
    router.push('/login')
  } catch (error: any) {
    Message.error(error.error?.message || '注册失败')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.register-container {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  background: var(--color-fill-2);
  padding: 16px;
}

.register-box {
  width: 360px;
  max-width: 100%;
  padding: 32px;
  background: var(--color-bg-2);
  border-radius: 4px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}

.register-header {
  text-align: center;
  margin-bottom: 24px;
}

.register-header h2 {
  margin: 0 0 8px;
  font-size: 24px;
  font-weight: 500;
  color: var(--color-text-1);
}

.register-header p {
  margin: 0;
  color: var(--color-text-3);
}

.register-footer {
  text-align: center;
  margin-top: 16px;
  color: var(--color-text-3);
}

@media (max-width: 480px) {
  .register-box {
    padding: 24px 16px;
  }
  
  .register-header h2 {
    font-size: 20px;
  }
  
  :deep(.arco-form-item-label) {
    font-size: 13px;
  }
}
</style>
