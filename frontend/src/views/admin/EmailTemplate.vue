<template>
  <div class="email-template-page">
    <a-row :gutter="16" class="full-height">
      <!-- 左侧：模板列表 -->
      <a-col :span="8" class="full-height">
        <a-card title="邮件模板" class="template-list-card">
          <template #extra>
            <a-button type="primary" size="small" @click="createTemplate">
              <template #icon><icon-plus /></template>
              新建
            </a-button>
          </template>
          <div class="template-list-wrapper">
            <a-spin :loading="loading" style="width: 100%; height: 100%;">
              <div v-if="templates.length === 0" class="empty-list">
                <icon-email :size="48" />
                <div>暂无模板</div>
                <a-button type="primary" @click="createTemplate">创建空白模板</a-button>
                <div class="preset-section">
                  <div class="preset-title">或选择预设模板：</div>
                  <div class="preset-buttons">
                    <a-button v-for="preset in presetTemplates" :key="preset.name" @click="usePreset(preset)">
                      {{ preset.name }}
                    </a-button>
                  </div>
                </div>
              </div>
              <template v-else>
                <div
                  v-for="tpl in templates"
                  :key="tpl.id"
                  class="template-item"
                  :class="{ active: selectedTemplate?.id === tpl.id }"
                  @click="selectTemplate(tpl)"
                >
                  <div class="template-icon">
                    <icon-email />
                  </div>
                  <div class="template-info">
                    <div class="template-name">{{ tpl.name }}</div>
                    <div class="template-subject">{{ tpl.subject }}</div>
                  </div>
                  <a-dropdown trigger="click" @click.stop>
                    <a-button type="text" size="mini"><icon-more /></a-button>
                    <template #content>
                      <a-doption @click="editTemplate(tpl)"><icon-edit /> 编辑</a-doption>
                      <a-doption @click="duplicateTemplate(tpl)"><icon-copy /> 复制</a-doption>
                      <a-doption class="danger" @click="deleteTemplate(tpl)"><icon-delete /> 删除</a-doption>
                    </template>
                  </a-dropdown>
                </div>
              </template>
            </a-spin>
          </div>
        </a-card>
      </a-col>
      
      <!-- 右侧：编辑器和预览 -->
      <a-col :span="16" class="full-height">
        <a-card v-if="!selectedTemplate && !isCreating" class="editor-card">
          <div class="empty-editor">
            <icon-file-image :size="64" />
            <div class="empty-title">选择或创建模板</div>
            <div class="empty-desc">从左侧选择一个模板进行编辑，或创建新模板</div>
          </div>
        </a-card>
        
        <a-card v-else :title="isCreating ? '新建模板' : '编辑模板'" class="editor-card">
          <template #extra>
            <a-space>
              <a-button @click="cancelEdit">取消</a-button>
              <a-button @click="testSend" :loading="testSending">测试发送</a-button>
              <a-button type="primary" :loading="saving" @click="saveTemplate">保存</a-button>
            </a-space>
          </template>
          
          <a-tabs default-active-key="edit">
            <a-tab-pane key="edit" title="编辑">
              <a-form :model="form" layout="vertical">
                <a-row :gutter="16">
                  <a-col :span="8">
                    <a-form-item label="模板名称" required>
                      <a-input v-model="form.name" placeholder="如：作业提醒、截止通知" />
                    </a-form-item>
                  </a-col>
                  <a-col :span="8">
                    <a-form-item label="使用场景">
                      <a-select v-model="form.scene" placeholder="选择使用场景">
                        <a-option value="submit_success">提交成功通知</a-option>
                        <a-option value="reminder">提醒未提交</a-option>
                        <a-option value="deadline_change">截止时间变更</a-option>
                        <a-option value="rejection">作业打回通知</a-option>
                        <a-option value="custom">自定义</a-option>
                      </a-select>
                    </a-form-item>
                  </a-col>
                  <a-col :span="8">
                    <a-form-item label="设为默认">
                      <a-switch v-model="form.is_default" />
                      <template #help>
                        <span style="font-size: 12px; color: var(--color-text-3)">该场景的默认模板</span>
                      </template>
                    </a-form-item>
                  </a-col>
                </a-row>
                <a-form-item label="邮件标题" required>
                  <a-input v-model="form.subject" placeholder="支持变量，如：{task_name} 提交提醒" />
                </a-form-item>
                <a-form-item label="邮件正文" required>
                  <a-textarea v-model="form.body" :auto-size="{ minRows: 12 }" placeholder="输入邮件内容，支持变量替换" />
                </a-form-item>
                <div class="variable-help">
                  <div class="help-title">可用变量（点击插入）：</div>
                  <a-space wrap>
                    <a-tag v-for="v in availableVariables" :key="v.name" color="arcoblue" class="var-tag" @click="insertVariable(v.name)">
                      {{ v.label }} <code>{{ '{' + v.name + '}' }}</code>
                    </a-tag>
                  </a-space>
                </div>
              </a-form>
            </a-tab-pane>
            
            <a-tab-pane key="preview" title="预览">
              <div class="email-preview">
                <div class="preview-header">
                  <div class="preview-row">
                    <span class="label">收件人：</span>
                    <span>student@example.com</span>
                  </div>
                  <div class="preview-row">
                    <span class="label">主题：</span>
                    <span>{{ previewSubject }}</span>
                  </div>
                </div>
                <div v-if="isHtmlBody" class="preview-body-html">
                  <iframe :srcdoc="previewBody" class="preview-iframe"></iframe>
                </div>
                <div v-else class="preview-body" v-html="previewBodyText"></div>
              </div>
            </a-tab-pane>
          </a-tabs>
        </a-card>
      </a-col>
    </a-row>
    
    <!-- 发送邮件弹框 -->
    <a-modal v-model:visible="showSendModal" title="发送邮件" width="600px" @before-ok="sendEmail">
      <a-form :model="sendForm" layout="vertical">
        <a-form-item label="选择模板" required>
          <a-select v-model="sendForm.template_id" placeholder="选择邮件模板">
            <a-option v-for="tpl in templates" :key="tpl.id" :value="tpl.id">{{ tpl.name }}</a-option>
          </a-select>
        </a-form-item>
        <a-form-item label="选择任务" required>
          <a-select v-model="sendForm.task_id" placeholder="选择关联任务">
            <a-option v-for="task in tasks" :key="task.id" :value="task.id">{{ task.title }}</a-option>
          </a-select>
        </a-form-item>
        <a-form-item label="发送对象" required>
          <a-radio-group v-model="sendForm.target">
            <a-radio value="not_submitted">未提交学生</a-radio>
            <a-radio value="submitted">已提交学生</a-radio>
            <a-radio value="all">全部学生</a-radio>
          </a-radio-group>
        </a-form-item>
      </a-form>
    </a-modal>
    
    <!-- 测试发送弹框 -->
    <a-modal v-model:visible="showTestModal" title="测试发送邮件" width="500px" @before-ok="confirmTestSend">
      <a-form :model="testForm" layout="vertical">
        <a-alert type="info" style="margin-bottom: 16px">
          测试发送将使用示例数据替换变量，发送到指定邮箱
        </a-alert>
        <a-form-item label="收件邮箱" required>
          <a-input v-model="testForm.email" placeholder="请输入测试收件邮箱" />
        </a-form-item>
        <a-form-item label="关联任务（用于获取任务信息）">
          <a-select v-model="testForm.task_id" placeholder="选择任务（可选）" allow-clear>
            <a-option v-for="task in tasks" :key="task.id" :value="task.id">{{ task.title }}</a-option>
          </a-select>
        </a-form-item>
      </a-form>
    </a-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import adminApi from '../../api/admin'
import taskApi from '../../api/task'
import { Message, Modal } from '@arco-design/web-vue'

const loading = ref(false)
const saving = ref(false)
const testSending = ref(false)
const templates = ref<any[]>([])
const tasks = ref<any[]>([])
const selectedTemplate = ref<any>(null)
const isCreating = ref(false)
const showSendModal = ref(false)
const showTestModal = ref(false)

const form = reactive({
  name: '',
  subject: '',
  body: '',
  scene: 'custom',
  is_default: false
})

const sendForm = reactive({
  template_id: null as number | null,
  task_id: null as number | null,
  target: 'not_submitted'
})

const testForm = reactive({
  email: '',
  task_id: null as number | null
})

const availableVariables = [
  { name: 'student_name', label: '学生姓名' },
  { name: 'student_id', label: '学号' },
  { name: 'class_name', label: '班级' },
  { name: 'task_name', label: '任务名称' },
  { name: 'deadline', label: '截止时间' },
  { name: 'submit_time', label: '提交时间' },
  { name: 'file_count', label: '文件数量' },
  { name: 'task_url', label: '任务链接' },
  { name: 'site_url', label: '网站地址' }
]

const sceneLabels: Record<string, string> = {
  submit_success: '提交成功',
  reminder: '提醒未提交',
  deadline_change: '截止变更',
  rejection: '作业打回',
  custom: '自定义'
}

// 预设模板
const presetTemplates = [
  {
    name: '作业提交提醒',
    subject: '【作业提醒】{task_name} 即将截止',
    body: `<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f7fa; margin: 0; padding: 20px; }
.container { max-width: 600px; margin: 0 auto; background: #fff; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 12px rgba(0,0,0,0.1); }
.header { background: linear-gradient(135deg, #165DFF 0%, #0FC6C2 100%); padding: 32px; text-align: center; }
.header h1 { color: #fff; margin: 0; font-size: 24px; font-weight: 500; }
.header p { color: rgba(255,255,255,0.9); margin: 8px 0 0; font-size: 14px; }
.content { padding: 32px; }
.greeting { font-size: 16px; color: #1D2129; margin-bottom: 20px; }
.info-card { background: #F7F8FA; border-radius: 8px; padding: 20px; margin: 20px 0; }
.info-row { display: flex; margin-bottom: 12px; }
.info-row:last-child { margin-bottom: 0; }
.info-label { width: 80px; color: #86909C; font-size: 14px; }
.info-value { color: #1D2129; font-size: 14px; font-weight: 500; }
.deadline-alert { background: #FFF7E8; border-left: 4px solid #FF7D00; padding: 16px; border-radius: 4px; margin: 20px 0; }
.deadline-alert strong { color: #FF7D00; }
.btn { display: inline-block; background: #165DFF; color: #fff; padding: 12px 32px; border-radius: 6px; text-decoration: none; font-size: 14px; margin-top: 20px; }
.footer { background: #F7F8FA; padding: 20px; text-align: center; color: #86909C; font-size: 12px; }
</style>
</head>
<body>
<div class="container">
<div class="header">
<h1>📚 作业提交提醒</h1>
<p>文件收集系统</p>
</div>
<div class="content">
<p class="greeting">亲爱的 {student_name} 同学：</p>
<p>您有一项作业即将截止，请及时提交！</p>
<div class="info-card">
<div class="info-row"><span class="info-label">任务名称</span><span class="info-value">{task_name}</span></div>
<div class="info-row"><span class="info-label">截止时间</span><span class="info-value">{deadline}</span></div>
<div class="info-row"><span class="info-label">提交状态</span><span class="info-value">{submit_status}</span></div>
</div>
<div class="deadline-alert">
<strong>⏰ 温馨提示：</strong>请在截止时间前完成提交，逾期将无法补交。
</div>
<p>如有疑问，请联系任课老师。</p>
</div>
<div class="footer">
此邮件由系统自动发送，请勿直接回复
</div>
</div>
</body>
</html>`
  },
  {
    name: '提交成功通知',
    subject: '【提交成功】{task_name} 已收到您的作业',
    body: `<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f7fa; margin: 0; padding: 20px; }
.container { max-width: 600px; margin: 0 auto; background: #fff; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 12px rgba(0,0,0,0.1); }
.header { background: linear-gradient(135deg, #00B42A 0%, #23C343 100%); padding: 32px; text-align: center; }
.header h1 { color: #fff; margin: 0; font-size: 24px; font-weight: 500; }
.success-icon { font-size: 48px; margin-bottom: 12px; }
.content { padding: 32px; }
.greeting { font-size: 16px; color: #1D2129; margin-bottom: 20px; }
.info-card { background: #E8FFEA; border-radius: 8px; padding: 20px; margin: 20px 0; border: 1px solid #AFF0B5; }
.info-row { display: flex; margin-bottom: 12px; }
.info-row:last-child { margin-bottom: 0; }
.info-label { width: 80px; color: #86909C; font-size: 14px; }
.info-value { color: #1D2129; font-size: 14px; font-weight: 500; }
.footer { background: #F7F8FA; padding: 20px; text-align: center; color: #86909C; font-size: 12px; }
</style>
</head>
<body>
<div class="container">
<div class="header">
<div class="success-icon">✅</div>
<h1>提交成功</h1>
</div>
<div class="content">
<p class="greeting">亲爱的 {student_name} 同学：</p>
<p>恭喜！您的作业已成功提交。</p>
<div class="info-card">
<div class="info-row"><span class="info-label">任务名称</span><span class="info-value">{task_name}</span></div>
<div class="info-row"><span class="info-label">学号</span><span class="info-value">{student_id}</span></div>
<div class="info-row"><span class="info-label">班级</span><span class="info-value">{class_name}</span></div>
</div>
<p>如需修改，请在截止时间前重新提交即可覆盖原文件。</p>
</div>
<div class="footer">
此邮件由系统自动发送，请勿直接回复
</div>
</div>
</body>
</html>`
  },
  {
    name: '截止时间变更通知',
    subject: '【通知】{task_name} 截止时间已变更',
    body: `<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f7fa; margin: 0; padding: 20px; }
.container { max-width: 600px; margin: 0 auto; background: #fff; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 12px rgba(0,0,0,0.1); }
.header { background: linear-gradient(135deg, #722ED1 0%, #F759AB 100%); padding: 32px; text-align: center; }
.header h1 { color: #fff; margin: 0; font-size: 24px; font-weight: 500; }
.content { padding: 32px; }
.greeting { font-size: 16px; color: #1D2129; margin-bottom: 20px; }
.notice-box { background: #F5E8FF; border-radius: 8px; padding: 20px; margin: 20px 0; text-align: center; }
.notice-box .label { color: #86909C; font-size: 12px; margin-bottom: 8px; }
.notice-box .time { color: #722ED1; font-size: 24px; font-weight: 600; }
.footer { background: #F7F8FA; padding: 20px; text-align: center; color: #86909C; font-size: 12px; }
</style>
</head>
<body>
<div class="container">
<div class="header">
<h1>📅 截止时间变更通知</h1>
</div>
<div class="content">
<p class="greeting">亲爱的 {student_name} 同学：</p>
<p>任务 <strong>{task_name}</strong> 的截止时间已变更，请注意新的截止时间：</p>
<div class="notice-box">
<div class="label">新截止时间</div>
<div class="time">{deadline}</div>
</div>
<p>请合理安排时间，按时完成提交。</p>
</div>
<div class="footer">
此邮件由系统自动发送，请勿直接回复
</div>
</div>
</body>
</html>`
  }
]

// 预览数据
const sampleData: Record<string, string> = {
  student_name: '张三',
  student_id: '2024001',
  class_name: '计算机1班',
  task_name: '实验报告提交',
  deadline: '2024-12-31 23:59',
  submit_status: '未提交'
}

const previewSubject = computed(() => {
  return replaceVariables(form.subject)
})

const isHtmlBody = computed(() => {
  return form.body.includes('<!DOCTYPE html>') || form.body.includes('<html')
})

const previewBody = computed(() => {
  return replaceVariables(form.body)
})

const previewBodyText = computed(() => {
  const text = replaceVariables(form.body)
  return text.replace(/\n/g, '<br>')
})

function replaceVariables(text: string) {
  let result = text
  for (const [key, value] of Object.entries(sampleData)) {
    result = result.replace(new RegExp(`\\{${key}\\}`, 'g'), value)
  }
  return result
}

onMounted(async () => {
  await loadData()
})

async function loadData() {
  loading.value = true
  try {
    const [tplData, taskData] = await Promise.all([
      adminApi.getEmailTemplates(),
      taskApi.getTasks()
    ])
    templates.value = tplData
    tasks.value = taskData
  } finally {
    loading.value = false
  }
}

function selectTemplate(tpl: any) {
  selectedTemplate.value = tpl
  isCreating.value = false
  Object.assign(form, {
    name: tpl.name,
    subject: tpl.subject,
    body: tpl.body,
    scene: tpl.scene || 'custom',
    is_default: tpl.is_default || false
  })
}

function createTemplate() {
  selectedTemplate.value = null
  isCreating.value = true
  Object.assign(form, { name: '', subject: '', body: '', scene: 'custom', is_default: false })
}

function usePreset(preset: any) {
  selectedTemplate.value = null
  isCreating.value = true
  Object.assign(form, {
    name: preset.name,
    subject: preset.subject,
    body: preset.body,
    scene: preset.scene || 'custom',
    is_default: false
  })
}

function editTemplate(tpl: any) {
  selectTemplate(tpl)
}

function duplicateTemplate(tpl: any) {
  selectedTemplate.value = null
  isCreating.value = true
  Object.assign(form, {
    name: tpl.name + ' (副本)',
    subject: tpl.subject,
    body: tpl.body,
    scene: tpl.scene || 'custom',
    is_default: false
  })
}

function cancelEdit() {
  selectedTemplate.value = null
  isCreating.value = false
  Object.assign(form, { name: '', subject: '', body: '', scene: 'custom', is_default: false })
}

async function saveTemplate() {
  if (!form.name || !form.subject || !form.body) {
    Message.warning('请填写完整信息')
    return
  }
  
  saving.value = true
  try {
    if (isCreating.value) {
      const newTpl = await adminApi.createEmailTemplate(form)
      templates.value.push(newTpl)
      selectTemplate(newTpl)
      isCreating.value = false
      Message.success('创建成功')
    } else if (selectedTemplate.value) {
      const updated = await adminApi.updateEmailTemplate(selectedTemplate.value.id, form)
      const idx = templates.value.findIndex(t => t.id === selectedTemplate.value.id)
      if (idx >= 0) templates.value[idx] = updated
      selectedTemplate.value = updated
      Message.success('保存成功')
    }
  } catch (e: any) {
    Message.error(e.error?.message || '操作失败')
  } finally {
    saving.value = false
  }
}

function deleteTemplate(tpl: any) {
  Modal.confirm({
    title: '确认删除',
    content: `确定要删除模板"${tpl.name}"吗？`,
    onOk: async () => {
      try {
        await adminApi.deleteEmailTemplate(tpl.id)
        templates.value = templates.value.filter(t => t.id !== tpl.id)
        if (selectedTemplate.value?.id === tpl.id) {
          selectedTemplate.value = null
        }
        Message.success('删除成功')
      } catch (e: any) {
        Message.error(e.error?.message || '删除失败')
      }
    }
  })
}

function insertVariable(name: string) {
  form.body += `{${name}}`
}

function testSend() {
  if (!form.subject || !form.body) {
    Message.warning('请先填写邮件标题和内容')
    return
  }
  showTestModal.value = true
}

async function confirmTestSend(done: (closed: boolean) => void) {
  if (!testForm.email) {
    Message.warning('请输入测试收件邮箱')
    done(false)
    return
  }
  
  testSending.value = true
  try {
    await adminApi.testSendEmail({
      email: testForm.email,
      subject: form.subject,
      body: form.body,
      task_id: testForm.task_id
    })
    Message.success('测试邮件已发送')
    done(true)
  } catch (e: any) {
    Message.error(e.error?.message || '发送失败')
    done(false)
  } finally {
    testSending.value = false
  }
}

async function sendEmail(done: (closed: boolean) => void) {
  if (!sendForm.template_id || !sendForm.task_id) {
    Message.warning('请选择模板和任务')
    done(false)
    return
  }
  
  try {
    await adminApi.sendEmail(sendForm)
    Message.success('邮件发送任务已提交')
    done(true)
  } catch (e: any) {
    Message.error(e.error?.message || '发送失败')
    done(false)
  }
}
</script>

<style scoped>
.email-template-page {
  height: 100%;
}
.full-height {
  height: 100%;
}
.template-list-card, .editor-card {
  height: 100%;
  display: flex;
  flex-direction: column;
}
.template-list-card :deep(.arco-card-body) {
  flex: 1;
  overflow: hidden;
  padding: 0;
}
.editor-card :deep(.arco-card-body) {
  flex: 1;
  overflow: auto;
}
.template-list-wrapper {
  height: 100%;
  overflow-y: auto;
}
.empty-list {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 400px;
  gap: 12px;
  color: var(--color-text-3);
  padding: 20px;
}
.preset-section {
  margin-top: 16px;
  text-align: center;
}
.preset-title {
  font-size: 12px;
  color: var(--color-text-3);
  margin-bottom: 12px;
}
.preset-buttons {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.template-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  cursor: pointer;
  border-bottom: 1px solid var(--color-border-2);
  transition: background 0.2s;
}
.template-item:hover {
  background: var(--color-fill-2);
}
.template-item.active {
  background: rgb(var(--primary-1));
  border-left: 3px solid rgb(var(--primary-6));
}
.template-icon {
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgb(var(--primary-1));
  border-radius: 8px;
  color: rgb(var(--primary-6));
  font-size: 20px;
}
.template-info {
  flex: 1;
  min-width: 0;
}
.template-name {
  font-weight: 500;
  font-size: 14px;
}
.template-subject {
  font-size: 12px;
  color: var(--color-text-3);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.empty-editor {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 400px;
  color: var(--color-text-3);
}
.empty-title {
  font-size: 16px;
  margin-top: 16px;
}
.empty-desc {
  font-size: 13px;
  margin-top: 8px;
}
.variable-help {
  margin-top: 12px;
  padding: 12px;
  background: var(--color-fill-1);
  border-radius: 4px;
}
.help-title {
  font-size: 12px;
  color: var(--color-text-3);
  margin-bottom: 8px;
}
.var-tag {
  cursor: pointer;
}
.var-tag code {
  margin-left: 4px;
  font-size: 11px;
  opacity: 0.8;
}
.email-preview {
  border: 1px solid var(--color-border);
  border-radius: 8px;
  overflow: hidden;
}
.preview-header {
  padding: 16px;
  background: var(--color-fill-1);
  border-bottom: 1px solid var(--color-border);
}
.preview-row {
  display: flex;
  font-size: 13px;
  margin-bottom: 8px;
}
.preview-row:last-child {
  margin-bottom: 0;
}
.preview-row .label {
  width: 60px;
  color: var(--color-text-3);
}
.preview-body {
  padding: 20px;
  min-height: 200px;
  font-size: 14px;
  line-height: 1.8;
}
.preview-body-html {
  padding: 0;
}
.preview-iframe {
  width: 100%;
  height: 500px;
  border: none;
}
.danger {
  color: rgb(var(--danger-6)) !important;
}
</style>
