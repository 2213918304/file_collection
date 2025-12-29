<template>
  <a-card title="系统配置">
    <a-form :model="form" layout="vertical" style="max-width: 700px">
      <a-typography-title :heading="6">网站设置</a-typography-title>
      <a-row :gutter="16">
        <a-col :span="24">
          <a-form-item label="网站地址">
            <a-input v-model="form.site_url" placeholder="https://your-domain.com">
              <template #prepend>URL</template>
            </a-input>
            <template #help>
              <span style="font-size: 12px; color: var(--color-text-3)">用于邮件中的链接跳转，如 https://example.com（不要以 / 结尾）</span>
            </template>
          </a-form-item>
        </a-col>
      </a-row>
      
      <a-divider />
      
      <a-typography-title :heading="6">邮件服务器</a-typography-title>
      <a-row :gutter="16">
        <a-col :span="12">
          <a-form-item label="SMTP 服务器">
            <a-input v-model="form.smtp_host" placeholder="smtp.example.com" />
          </a-form-item>
        </a-col>
        <a-col :span="12">
          <a-form-item label="SMTP 端口">
            <a-input-number v-model="form.smtp_port" :min="1" :max="65535" style="width: 100%" />
            <template #help>
              <span style="font-size: 12px; color: var(--color-text-3)">SSL: 465, STARTTLS: 587</span>
            </template>
          </a-form-item>
        </a-col>
        <a-col :span="12">
          <a-form-item label="SMTP 用户名">
            <a-input v-model="form.smtp_user" placeholder="your@email.com" />
          </a-form-item>
        </a-col>
        <a-col :span="12">
          <a-form-item label="SMTP 密码/授权码">
            <a-input-password v-model="form.smtp_password" placeholder="邮箱授权码" />
          </a-form-item>
        </a-col>
      </a-row>
      
      <a-divider />
      
      <a-typography-title :heading="6">邮件通知设置</a-typography-title>
      <a-row :gutter="16">
        <a-col :span="8">
          <a-form-item label="启用邮件功能">
            <a-switch v-model="form.email_enabled" />
            <template #help>
              <span style="font-size: 12px; color: var(--color-text-3)">总开关，关闭后所有邮件功能停用</span>
            </template>
          </a-form-item>
        </a-col>
        <a-col :span="8">
          <a-form-item label="提交成功通知">
            <a-switch v-model="form.email_submit_notification" :disabled="!form.email_enabled" />
            <template #help>
              <span style="font-size: 12px; color: var(--color-text-3)">学生提交作业后发送确认邮件</span>
            </template>
          </a-form-item>
        </a-col>
        <a-col :span="8">
          <a-form-item label="截止提醒">
            <a-switch v-model="form.email_reminder_enabled" :disabled="!form.email_enabled" />
            <template #help>
              <span style="font-size: 12px; color: var(--color-text-3)">允许发送截止时间提醒邮件</span>
            </template>
          </a-form-item>
        </a-col>
      </a-row>
      
      <a-divider />
      
      <a-typography-title :heading="6">文件上传</a-typography-title>
      <a-row :gutter="16">
        <a-col :span="12">
          <a-form-item label="默认最大文件大小 (MB)">
            <a-input-number v-model="form.max_file_size_mb" :min="1" :max="100" style="width: 100%" />
          </a-form-item>
        </a-col>
        <a-col :span="12">
          <a-form-item label="默认命名规则">
            <a-input v-model="form.default_naming_rule" placeholder="{class}_{student_id}_{name}" />
          </a-form-item>
        </a-col>
      </a-row>
      
      <a-form-item>
        <a-space>
          <a-button type="primary" :loading="saving" @click="saveSettings">保存设置</a-button>
          <a-button :loading="testing" @click="testEmail">测试邮件连接</a-button>
        </a-space>
      </a-form-item>
    </a-form>
  </a-card>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import adminApi from '../../api/admin'
import { Message } from '@arco-design/web-vue'

const saving = ref(false)
const testing = ref(false)
const form = reactive({
  site_url: '',
  smtp_host: '',
  smtp_port: 465,
  smtp_user: '',
  smtp_password: '',
  email_enabled: true,
  email_submit_notification: true,
  email_reminder_enabled: true,
  max_file_size_mb: 10,
  default_naming_rule: '{class}_{student_id}_{name}'
})

onMounted(async () => {
  try {
    const settings = await adminApi.getSettings()
    if (settings.site_url) form.site_url = settings.site_url
    if (settings.smtp_host) form.smtp_host = settings.smtp_host
    if (settings.smtp_port) form.smtp_port = parseInt(settings.smtp_port)
    if (settings.smtp_user) form.smtp_user = settings.smtp_user
    if (settings.max_file_size) form.max_file_size_mb = parseInt(settings.max_file_size) / 1024 / 1024
    if (settings.default_naming_rule) form.default_naming_rule = settings.default_naming_rule
    // 邮件通知设置
    form.email_enabled = settings.email_enabled !== 'false'
    form.email_submit_notification = settings.email_submit_notification !== 'false'
    form.email_reminder_enabled = settings.email_reminder_enabled !== 'false'
  } catch (error) {
    console.error('Failed to load settings')
  }
})

async function saveSettings() {
  saving.value = true
  try {
    // 去掉 site_url 末尾的斜杠
    let siteUrl = form.site_url.trim()
    if (siteUrl.endsWith('/')) {
      siteUrl = siteUrl.slice(0, -1)
    }
    
    await adminApi.updateSettings({
      site_url: siteUrl,
      smtp_host: form.smtp_host,
      smtp_port: form.smtp_port.toString(),
      smtp_user: form.smtp_user,
      smtp_password: form.smtp_password,
      max_file_size: (form.max_file_size_mb * 1024 * 1024).toString(),
      default_naming_rule: form.default_naming_rule,
      email_enabled: form.email_enabled.toString(),
      email_submit_notification: form.email_submit_notification.toString(),
      email_reminder_enabled: form.email_reminder_enabled.toString()
    })
    Message.success('保存成功')
  } catch (error: any) {
    Message.error(error.error?.message || '保存失败')
  } finally {
    saving.value = false
  }
}

async function testEmail() {
  if (!form.smtp_host || !form.smtp_user) {
    Message.warning('请先填写 SMTP 配置')
    return
  }
  
  testing.value = true
  try {
    await adminApi.testSendEmail({
      email: form.smtp_user,
      subject: '文件收集系统 - 邮件测试',
      body: '这是一封测试邮件，如果您收到此邮件，说明邮件配置正确。'
    })
    Message.success('测试邮件已发送，请检查收件箱')
  } catch (error: any) {
    Message.error(error.error?.message || '发送失败，请检查配置')
  } finally {
    testing.value = false
  }
}
</script>
