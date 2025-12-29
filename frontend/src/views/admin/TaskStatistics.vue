<template>
  <div class="task-statistics-page">
    <div class="page-header">
      <a-button type="text" size="small" @click="$router.back()"><icon-left /> 返回</a-button>
      <span class="title">{{ task?.title }} - 提交统计</span>
      <a-space>
        <a-button size="small" @click="showReminderModal = true" :disabled="stats.not_submitted_count === 0">
          <icon-email /> 发送提醒 ({{ stats.not_submitted_count }})
        </a-button>
        <a-dropdown trigger="hover" @select="handleDownload">
          <a-button type="primary" size="small">
            <icon-download /> 批量下载 <icon-down />
          </a-button>
          <template #content>
            <a-doption v-for="mode in packageModes" :key="mode.key" :value="mode.key">
              <div class="download-option">
                <div class="option-name">{{ mode.name }}</div>
                <div class="option-desc">{{ mode.description }}</div>
              </div>
            </a-doption>
          </template>
        </a-dropdown>
      </a-space>
    </div>
    <div class="main-container">
      <a-spin :loading="loading" class="main-spin">
        <div class="three-cols">
          <!-- 左栏：学生名单 -->
          <div class="col col-left">
            <div class="panel full">
              <div class="panel-title">
                名单
                <span class="count-info">{{ stats.submitted_count }}/{{ stats.total_count }}</span>
              </div>
              <div class="panel-tabs">
                <a-radio-group v-model="activeTab" type="button" size="small">
                  <a-radio value="submitted">已提交 ({{ stats.submitted_count }})</a-radio>
                  <a-radio value="not_submitted">未提交 ({{ stats.not_submitted_count }})</a-radio>
                </a-radio-group>
              </div>
              <div class="panel-body scroll">
                <template v-if="activeTab === 'submitted'">
                  <div v-if="stats.submitted?.length === 0" class="empty">
                    <icon-empty :size="32" />
                    <div>暂无提交</div>
                  </div>
                  <div
                    v-for="item in stats.submitted"
                    :key="item.user_id"
                    class="student-row"
                    :class="{ active: selectedStudent?.user_id === item.user_id }"
                    @click="selectStudent(item)"
                  >
                    <a-avatar :size="32" class="avatar">{{ item.name?.charAt(0) }}</a-avatar>
                    <div class="student-info">
                      <div class="student-name">{{ item.name }}</div>
                      <div class="student-meta">{{ item.student_id }} · {{ item.class_name }}</div>
                    </div>
                    <div class="student-status">
                      <a-tag v-if="item.is_late" color="orange" size="mini">迟交</a-tag>
                      <a-tag v-else color="green" size="mini">已交</a-tag>
                      <span class="file-count">{{ item.submission_count }}个文件</span>
                    </div>
                  </div>
                </template>
                <template v-else>
                  <div v-if="stats.not_submitted?.length === 0" class="empty">
                    <icon-check-circle :size="32" style="color: rgb(var(--success-6))" />
                    <div>全部已提交</div>
                  </div>
                  <div
                    v-for="item in stats.not_submitted"
                    :key="item.id"
                    class="student-row"
                    :class="{ active: selectedStudent?.id === item.id }"
                    @click="selectNotSubmittedStudent(item)"
                  >
                    <a-avatar :size="32" class="avatar">{{ item.name?.charAt(0) }}</a-avatar>
                    <div class="student-info">
                      <div class="student-name">{{ item.name }}</div>
                      <div class="student-meta">{{ item.student_id }} · {{ item.class_name }}</div>
                    </div>
                    <a-tag color="red" size="mini">未交</a-tag>
                  </div>
                </template>
              </div>
            </div>
          </div>

          <!-- 中栏：学生的文件列表 -->
          <div class="col col-mid">
            <div class="panel full">
              <div class="panel-title">
                {{ selectedStudent ? selectedStudent.name + ' 的文件' : '文件列表' }}
              </div>
              <div class="panel-body scroll">
                <div v-if="!selectedStudent" class="empty">
                  <icon-user :size="32" />
                  <div>请从左侧选择学生</div>
                </div>
                <div v-else-if="!selectedStudent.submissions?.length" class="empty">
                <icon-empty :size="32" />
                <div>该学生暂无提交</div>
              </div>
              <div
                v-for="sub in selectedStudent?.submissions || []"
                :key="sub.id"
                class="file-row"
                :class="{ active: selectedFile?.id === sub.id, rejected: sub.status === 'rejected' }"
                @click="selectFile(sub)"
              >
                <icon-file class="file-icon" />
                <div class="file-info">
                  <div class="file-name">{{ sub.renamed_filename }}</div>
                  <div class="file-meta">
                    <a-tag v-if="sub.slot_name" color="arcoblue" size="mini">{{ sub.slot_name }}</a-tag>
                    <a-tag v-if="sub.status === 'rejected'" color="red" size="mini">已打回</a-tag>
                    {{ formatDate(sub.submitted_at) }}
                  </div>
                </div>
                <a-space size="mini">
                  <a-button type="text" size="mini" @click.stop="downloadFile(sub)"><icon-download /></a-button>
                  <a-button v-if="sub.status !== 'rejected'" type="text" size="mini" status="warning" @click.stop="openRejectModal(sub)">
                    <icon-undo />
                  </a-button>
                  <a-popconfirm content="确定删除此文件？" @ok="deleteFile(sub)">
                    <a-button type="text" size="mini" status="danger" @click.stop><icon-delete /></a-button>
                  </a-popconfirm>
                </a-space>
              </div>
            </div>
          </div>
        </div>

        <!-- 右栏：预览区 -->
        <div class="col col-right">
          <div class="panel full">
            <div class="panel-title">
              预览区
              <a-button v-if="selectedFile" type="text" size="mini" @click="downloadFile(selectedFile)">
                <icon-download /> 下载
              </a-button>
            </div>
            <div class="panel-body preview-body">
              <div v-if="!selectedFile" class="empty">
                <icon-eye :size="48" />
                <div>点击文件后显示预览</div>
              </div>
              <div v-else class="preview-scroll">
                <div v-if="previewLoading" class="loading"><a-spin /></div>
                <!-- 图片预览 -->
                <img v-else-if="previewType === 'image'" :src="previewUrl" class="preview-img" />
                <!-- PDF预览 -->
                <iframe v-else-if="previewType === 'pdf'" :src="previewUrl" class="preview-frame" />
                <!-- 视频预览 -->
                <video v-else-if="previewType === 'video'" :src="previewUrl" controls class="preview-video" />
                <!-- 音频预览 -->
                <div v-else-if="previewType === 'audio'" class="preview-audio">
                  <icon-music :size="48" />
                  <audio :src="previewUrl" controls />
                </div>
                <!-- 文本/代码预览 -->
                <pre v-else-if="previewType === 'text'" class="preview-text">{{ textContent }}</pre>
                <!-- Markdown预览 -->
                <div v-else-if="previewType === 'markdown'" class="preview-markdown" v-html="markdownHtml"></div>
                <!-- Office文件预览 -->
                <iframe v-else-if="previewType === 'office'" :src="officePreviewUrl" class="preview-frame" />
                <!-- 压缩包预览 -->
                <iframe v-else-if="previewType === 'archive'" :src="officePreviewUrl" class="preview-frame" />
                <!-- 其他二进制文件 -->
                <div v-else class="binary-preview">
                  <icon-file :size="48" />
                  <div class="binary-info">
                    <div class="binary-name">{{ selectedFile.renamed_filename }}</div>
                    <div class="binary-size">{{ formatFileSize(selectedFile.file_size) }}</div>
                    <div class="binary-type">{{ getFileTypeDesc(selectedFile.renamed_filename) }}</div>
                  </div>
                  <a-button type="primary" @click="downloadFile(selectedFile)">
                    <template #icon><icon-download /></template>下载文件
                  </a-button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </a-spin>
    </div>
    
    <!-- 发送提醒邮件弹窗 -->
    <a-modal v-model:visible="showReminderModal" title="发送提醒邮件" width="500px" @before-ok="sendReminder">
      <a-form layout="vertical">
        <a-alert type="info" style="margin-bottom: 16px">
          将向 {{ stats.not_submitted_count }} 名未提交学生发送提醒邮件
        </a-alert>
        <a-form-item label="选择邮件模板">
          <a-select v-model="reminderForm.template_id" placeholder="选择模板（可选，不选则使用默认模板）" allow-clear>
            <a-option v-for="tpl in emailTemplates" :key="tpl.id" :value="tpl.id">{{ tpl.name }}</a-option>
          </a-select>
        </a-form-item>
        <a-form-item label="发送对象">
          <a-radio-group v-model="reminderForm.target">
            <a-radio value="not_submitted">未提交学生 ({{ stats.not_submitted_count }})</a-radio>
            <a-radio value="submitted">已提交学生 ({{ stats.submitted_count }})</a-radio>
            <a-radio value="all">全部学生 ({{ stats.total_count }})</a-radio>
          </a-radio-group>
        </a-form-item>
      </a-form>
    </a-modal>
    
    <!-- 打回确认弹窗 -->
    <a-modal v-model:visible="showRejectModal" title="打回作业" width="450px" @before-ok="confirmReject">
      <a-form layout="vertical">
        <div class="reject-file-info">
          <icon-file /> {{ rejectingFile?.renamed_filename }}
        </div>
        <a-form-item label="打回理由（可选）">
          <a-textarea v-model="rejectReason" placeholder="请输入打回理由，将通过邮件通知学生" :auto-size="{ minRows: 2, maxRows: 4 }" />
        </a-form-item>
        <a-alert type="info">
          <template #icon><icon-email /></template>
          打回后将发送邮件通知学生重新提交
        </a-alert>
      </a-form>
    </a-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, reactive } from 'vue'
import { useRoute } from 'vue-router'
import api from '../../api/index'
import adminApi from '../../api/admin'
import { Message } from '@arco-design/web-vue'

const route = useRoute()
const taskId = Number(route.params.id)
const loading = ref(false)
const task = ref<any>(null)
const stats = ref<any>({ submitted: [], not_submitted: [], total_count: 0, submitted_count: 0, not_submitted_count: 0 })
const packageModes = ref<any[]>([])
const activeTab = ref('submitted')
const selectedStudent = ref<any>(null)
const selectedFile = ref<any>(null)
const previewLoading = ref(false)
const previewUrl = ref('')
const textContent = ref('')
const markdownHtml = ref('')
const officePreviewUrl = ref('')

// 提醒邮件相关
const showReminderModal = ref(false)
const emailTemplates = ref<any[]>([])
const reminderForm = reactive({
  template_id: null as number | null,
  target: 'not_submitted'
})

// 打回相关
const showRejectModal = ref(false)
const rejectingFile = ref<any>(null)
const rejectReason = ref('')

// 文件类型分类
const imgExts = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg', '.ico', '.tiff', '.tif']
const vidExts = ['.mp4', '.webm', '.ogg', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.m4v']
const audExts = ['.mp3', '.wav', '.ogg', '.flac', '.aac', '.m4a', '.wma']
const txtExts = ['.txt', '.json', '.xml', '.html', '.css', '.js', '.ts', '.py', '.java', '.sql', '.c', '.cpp', '.h', '.sh', '.yml', '.yaml', '.log', '.csv', '.ini', '.conf', '.env', '.gitignore', '.vue', '.jsx', '.tsx', '.go', '.rs', '.php', '.rb', '.swift', '.kt']
const mdExts = ['.md', '.markdown']
const pdfExts = ['.pdf']
const officeExts = ['.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx']
const archiveExts = ['.zip', '.rar', '.7z', '.tar', '.gz', '.bz2', '.xz', '.tar.gz', '.tar.bz2']

const previewType = computed(() => {
  if (!selectedFile.value) return ''
  const ext = getExt(selectedFile.value.renamed_filename)
  if (imgExts.includes(ext)) return 'image'
  if (vidExts.includes(ext)) return 'video'
  if (audExts.includes(ext)) return 'audio'
  if (pdfExts.includes(ext)) return 'pdf'
  if (mdExts.includes(ext)) return 'markdown'
  if (txtExts.includes(ext)) return 'text'
  if (officeExts.includes(ext)) return 'office'
  if (archiveExts.includes(ext)) return 'archive'
  return 'binary'
})

function getExt(n: string) {
  const i = n?.toLowerCase().lastIndexOf('.')
  return i > -1 ? n.slice(i).toLowerCase() : ''
}

function formatDate(d: string) {
  return d ? new Date(d).toLocaleString('zh-CN') : '-'
}

function formatFileSize(bytes: number) {
  if (!bytes) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  let i = 0
  while (bytes >= 1024 && i < units.length - 1) {
    bytes /= 1024
    i++
  }
  return bytes.toFixed(i > 0 ? 1 : 0) + ' ' + units[i]
}

function getFileTypeDesc(filename: string) {
  const ext = getExt(filename)
  const typeMap: Record<string, string> = {
    '.exe': '可执行文件', '.dll': '动态链接库', '.so': '共享库',
    '.dmg': 'macOS安装包', '.pkg': '安装包', '.deb': 'Debian包',
    '.rpm': 'RPM包', '.apk': 'Android应用', '.ipa': 'iOS应用',
    '.iso': '光盘镜像', '.img': '磁盘镜像',
    '.psd': 'Photoshop文件', '.ai': 'Illustrator文件', '.sketch': 'Sketch文件',
    '.fig': 'Figma文件', '.xd': 'Adobe XD文件',
    '.dwg': 'CAD图纸', '.dxf': 'CAD交换格式',
    '.obj': '3D模型', '.fbx': '3D模型', '.blend': 'Blender文件',
    '.ttf': '字体文件', '.otf': '字体文件', '.woff': 'Web字体',
    '.db': '数据库文件', '.sqlite': 'SQLite数据库',
  }
  return typeMap[ext] || '二进制文件'
}

// 简单的Markdown转HTML（基础支持）
function parseMarkdown(md: string): string {
  return md
    .replace(/^### (.*$)/gim, '<h3>$1</h3>')
    .replace(/^## (.*$)/gim, '<h2>$1</h2>')
    .replace(/^# (.*$)/gim, '<h1>$1</h1>')
    .replace(/\*\*(.*)\*\*/gim, '<strong>$1</strong>')
    .replace(/\*(.*)\*/gim, '<em>$1</em>')
    .replace(/`([^`]+)`/gim, '<code>$1</code>')
    .replace(/```[\s\S]*?```/gim, (match) => {
      const code = match.replace(/```\w*\n?/g, '').replace(/```/g, '')
      return `<pre><code>${code}</code></pre>`
    })
    .replace(/^\- (.*$)/gim, '<li>$1</li>')
    .replace(/^\d+\. (.*$)/gim, '<li>$1</li>')
    .replace(/\n/gim, '<br>')
}

onMounted(async () => {
  loading.value = true
  try {
    const [taskData, statsData, modesData, templatesData] = await Promise.all([
      api.get(`/tasks/${taskId}`),
      api.get(`/tasks/${taskId}/statistics`),
      api.get(`/tasks/${taskId}/package-modes`),
      adminApi.getEmailTemplates()
    ])
    task.value = taskData
    stats.value = statsData
    packageModes.value = modesData
    emailTemplates.value = templatesData
  } finally {
    loading.value = false
  }
})

onUnmounted(() => {
  if (previewUrl.value?.startsWith('blob:')) URL.revokeObjectURL(previewUrl.value)
})

function selectStudent(item: any) {
  selectedStudent.value = item
  selectedFile.value = null
  previewUrl.value = ''
  textContent.value = ''
  markdownHtml.value = ''
  officePreviewUrl.value = ''
}

function selectNotSubmittedStudent(item: any) {
  selectedStudent.value = { ...item, submissions: [] }
  selectedFile.value = null
  previewUrl.value = ''
  textContent.value = ''
  markdownHtml.value = ''
  officePreviewUrl.value = ''
}

async function selectFile(sub: any) {
  selectedFile.value = sub
  previewLoading.value = true
  textContent.value = ''
  markdownHtml.value = ''
  officePreviewUrl.value = ''
  if (previewUrl.value?.startsWith('blob:')) URL.revokeObjectURL(previewUrl.value)
  previewUrl.value = ''
  
  const ext = getExt(sub.renamed_filename)
  
  try {
    const blob = await api.get(`/submissions/${sub.id}/preview`, { responseType: 'blob' }) as Blob
    if (blob && blob.size > 0) {
      // 检查返回的是否是HTML（Office/压缩包转换后的结果）
      const contentType = blob.type || ''
      const isHtmlResponse = contentType.includes('text/html')
      
      if (isHtmlResponse && (officeExts.includes(ext) || archiveExts.includes(ext))) {
        // Office 或压缩包返回的 HTML，用 iframe 显示
        previewUrl.value = URL.createObjectURL(blob)
        officePreviewUrl.value = previewUrl.value
      } else if (mdExts.includes(ext)) {
        const text = await blob.text()
        textContent.value = text
        markdownHtml.value = parseMarkdown(text)
        previewUrl.value = 'markdown'
      } else if (txtExts.includes(ext)) {
        textContent.value = await blob.text()
        previewUrl.value = 'text'
      } else {
        previewUrl.value = URL.createObjectURL(blob)
      }
    } else {
      Message.warning('文件内容为空')
    }
  } catch (e: any) {
    console.error('预览失败:', e)
    Message.error('预览加载失败')
  } finally {
    previewLoading.value = false
  }
}

async function downloadFile(sub: any) {
  try {
    const blob = await api.get(`/submissions/${sub.id}/download`, { responseType: 'blob' }) as Blob
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = sub.renamed_filename
    a.click()
  } catch {
    Message.error('下载失败')
  }
}

async function downloadAll() {
  await handleDownload('by_student')
}

async function handleDownload(mode: string) {
  try {
    Message.loading({ content: '正在打包...', id: 'download' })
    const blob = await api.get(`/tasks/${taskId}/download?mode=${mode}`, { responseType: 'blob' }) as Blob
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `${task.value?.title || '作业'}_${mode}.zip`
    a.click()
    Message.success({ content: '下载成功', id: 'download' })
  } catch {
    Message.error({ content: '下载失败', id: 'download' })
  }
}

async function sendReminder(done: (closed: boolean) => void) {
  try {
    const result = await api.post('/notifications/send', {
      task_id: taskId,
      template_id: reminderForm.template_id,
      target: reminderForm.target
    })
    
    if (result.sent > 0) {
      Message.success(`成功发送 ${result.sent} 封邮件${result.failed > 0 ? `，${result.failed} 封失败` : ''}`)
    } else if (result.message) {
      Message.info(result.message)
    } else {
      Message.warning('没有发送任何邮件')
    }
    done(true)
  } catch (e: any) {
    Message.error(e.error?.message || '发送失败')
    done(false)
  }
}

// 打开打回弹窗
function openRejectModal(sub: any) {
  rejectingFile.value = sub
  rejectReason.value = ''
  showRejectModal.value = true
}

// 确认打回
async function confirmReject(done: (closed: boolean) => void) {
  if (!rejectingFile.value) {
    done(false)
    return
  }
  
  try {
    await api.post(`/submissions/${rejectingFile.value.id}/reject`, {
      reason: rejectReason.value || ''
    })
    rejectingFile.value.status = 'rejected'
    Message.success('已打回')
    done(true)
  } catch (e: any) {
    Message.error(e.error?.message || '操作失败')
    done(false)
  }
}

// 删除提交
async function deleteFile(sub: any) {
  try {
    await api.delete(`/submissions/admin/${sub.id}`)
    // 从列表中移除
    if (selectedStudent.value?.submissions) {
      selectedStudent.value.submissions = selectedStudent.value.submissions.filter((s: any) => s.id !== sub.id)
    }
    // 如果删除的是当前预览的文件，清空预览
    if (selectedFile.value?.id === sub.id) {
      selectedFile.value = null
      previewUrl.value = ''
    }
    Message.success('已删除')
  } catch (e: any) {
    Message.error(e.error?.message || '删除失败')
  }
}
</script>

<style scoped>
.task-statistics-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.page-header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding-bottom: 12px;
  flex-shrink: 0;
}
.title {
  font-size: 16px;
  font-weight: 500;
  flex: 1;
}
.download-option {
  padding: 4px 0;
}
.option-name {
  font-size: 13px;
  font-weight: 500;
}
.option-desc {
  font-size: 11px;
  color: var(--color-text-3);
  margin-top: 2px;
}
.main-container {
  flex: 1;
  min-height: 0;
  position: relative;
}
.main-spin {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
}
.main-spin :deep(.arco-spin) {
  height: 100%;
}
.three-cols {
  display: flex;
  gap: 12px;
  width: 100%;
  height: 100%;
}
.col {
  display: flex;
  flex-direction: column;
  height: 100%;
}
.col-left {
  width: 280px;
  flex-shrink: 0;
}
.col-mid {
  width: 260px;
  flex-shrink: 0;
}
.col-right {
  flex: 1;
  min-width: 0;
}
.panel {
  background: var(--color-bg-1);
  border: 1px solid var(--color-border);
  border-radius: 6px;
}
.panel.full {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}
.panel-title {
  padding: 10px 12px;
  font-size: 13px;
  font-weight: 500;
  border-bottom: 1px solid var(--color-border-2);
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.count-info {
  font-size: 12px;
  color: var(--color-text-3);
  font-weight: normal;
}
.panel-tabs {
  padding: 8px 12px;
  border-bottom: 1px solid var(--color-border-2);
  flex-shrink: 0;
}
.panel-body {
  padding: 8px;
}
.panel-body.scroll {
  flex: 1;
  overflow-y: auto;
  min-height: 0;
}
.panel-body.preview-body {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: var(--color-fill-1);
  margin: 8px;
  border-radius: 4px;
  overflow: hidden;
  position: relative;
  min-height: 0;
}
.preview-scroll {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  overflow: auto;
}
.empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  height: 100%;
  min-height: 120px;
  color: var(--color-text-4);
  font-size: 12px;
  text-align: center;
}
.student-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px;
  border: 1px solid var(--color-border-2);
  border-radius: 4px;
  cursor: pointer;
  margin-bottom: 6px;
}
.student-row:hover {
  background: var(--color-fill-2);
}
.student-row.active {
  background: rgb(var(--primary-1));
  border-color: rgb(var(--primary-6));
}
.avatar {
  background: rgb(var(--primary-6));
  color: #fff;
  flex-shrink: 0;
}
.student-info {
  flex: 1;
  min-width: 0;
}
.student-name {
  font-size: 13px;
  font-weight: 500;
  word-break: break-all;
}
.student-meta {
  font-size: 11px;
  color: var(--color-text-3);
  margin-top: 2px;
}
.student-status {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;
}
.file-count {
  font-size: 10px;
  color: var(--color-text-4);
}
.file-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px;
  border: 1px solid var(--color-border-2);
  border-radius: 4px;
  cursor: pointer;
  margin-bottom: 6px;
}
.file-row:hover {
  background: var(--color-fill-2);
}
.file-row.active {
  background: rgb(var(--primary-1));
  border-color: rgb(var(--primary-6));
}
.file-row.rejected {
  opacity: 0.6;
  background: rgb(var(--danger-1));
}
.file-icon {
  font-size: 20px;
  color: var(--color-text-3);
  flex-shrink: 0;
}
.file-info {
  flex: 1;
  min-width: 0;
}
.file-name {
  font-size: 12px;
  word-break: break-all;
  line-height: 1.4;
}
.file-meta {
  font-size: 11px;
  color: var(--color-text-3);
  margin-top: 2px;
}
.loading {
  display: flex;
  align-items: center;
  justify-content: center;
}
.preview-img {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
}
.preview-frame {
  width: 100%;
  height: 100%;
  border: none;
  position: absolute;
  top: 0;
  left: 0;
}
.preview-video {
  max-width: 100%;
  max-height: 100%;
}
.preview-audio {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  color: var(--color-text-3);
}
.preview-text {
  width: 100%;
  height: 100%;
  margin: 0;
  padding: 12px;
  overflow: auto;
  background: #1e1e1e;
  color: #d4d4d4;
  font-size: 12px;
  white-space: pre-wrap;
  font-family: monospace;
}
.preview-markdown {
  width: 100%;
  height: 100%;
  padding: 16px;
  overflow: auto;
  background: #fff;
  font-size: 14px;
  line-height: 1.6;
  align-self: flex-start;
}
.preview-markdown h1, .preview-markdown h2, .preview-markdown h3 {
  margin: 16px 0 8px;
  font-weight: 600;
}
.preview-markdown code {
  background: #f5f5f5;
  padding: 2px 6px;
  border-radius: 3px;
  font-family: monospace;
}
.preview-markdown pre {
  background: #1e1e1e;
  color: #d4d4d4;
  padding: 12px;
  border-radius: 4px;
  overflow-x: auto;
}
.preview-markdown pre code {
  background: none;
  padding: 0;
}
.archive-preview, .binary-preview {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  padding: 24px;
  text-align: center;
}
.archive-header {
  display: flex;
  align-items: center;
  gap: 12px;
}
.archive-info, .binary-info {
  text-align: left;
}
.archive-name, .binary-name {
  font-size: 14px;
  font-weight: 500;
  word-break: break-all;
}
.archive-size, .binary-size {
  font-size: 12px;
  color: var(--color-text-3);
  margin-top: 4px;
}
.binary-type {
  font-size: 11px;
  color: var(--color-text-4);
  margin-top: 2px;
}
.archive-hint {
  font-size: 12px;
  color: var(--color-text-3);
}
.reject-file-info {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px;
  background: var(--color-fill-2);
  border-radius: 4px;
  margin-bottom: 16px;
  font-size: 13px;
  word-break: break-all;
}
</style>
