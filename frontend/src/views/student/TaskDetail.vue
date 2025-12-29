<template>
  <div class="task-detail-page">
    <div class="page-header">
      <a-button type="text" size="small" @click="$router.back()"><icon-left /> 返回</a-button>
      <span class="title">{{ task?.title }}</span>
      <a-tag :color="task?.is_overdue ? 'red' : 'green'" size="small">{{ task?.is_overdue ? '已截止' : '进行中' }}</a-tag>
    </div>
    <div class="main-container">
      <a-spin :loading="loading" class="main-spin">
        <div class="three-cols">
          <div class="col col-left">
          <div class="panel">
            <div class="panel-title">任务信息</div>
            <div class="panel-body">
              <div class="info-line"><span class="label">任务描述</span><span>{{ task?.description || '无' }}</span></div>
              <div class="info-line"><span class="label">截止时间</span><span>{{ formatDate(task?.deadline) }}</span></div>
              <div class="info-line"><span class="label">允许格式</span><span>{{ task?.allowed_formats?.join(', ') || '所有格式' }}</span></div>
              <div class="info-line"><span class="label">文件大小限制</span><span>{{ (task?.max_file_size || 0) / 1024 / 1024 }} MB</span></div>
            </div>
          </div>
          <div class="panel" style="margin-top: 12px;">
            <div class="panel-title">提交作业</div>
            <div class="panel-body">
              <!-- 多文件模式：每个槽位单独选择文件 -->
              <template v-if="task?.file_mode === 'multi' && task?.file_slots?.length">
                <div class="multi-slot-upload">
                  <div v-for="slot in task.file_slots" :key="slot.name" class="slot-upload-item">
                    <div class="slot-header">
                      <span class="slot-name">{{ slot.name }}</span>
                      <a-tag v-if="slot.required" color="red" size="mini">必填</a-tag>
                      <a-tag v-if="getSlotSubmission(slot.name)" color="green" size="mini">已提交</a-tag>
                    </div>
                    <div class="slot-formats">格式：{{ slot.allowed_formats?.join(', ') || '所有格式' }}</div>
                    <div class="slot-file-row">
                      <a-button size="small" @click="triggerSlotUpload(slot.name)">
                        <template #icon><icon-upload /></template>选择文件
                      </a-button>
                      <span v-if="pendingFiles[slot.name]" class="selected-file">
                        <icon-file /> {{ pendingFiles[slot.name].name }}
                        <icon-close class="remove-file" @click="removeSlotFile(slot.name)" />
                      </span>
                      <span v-else class="no-file">未选择</span>
                    </div>
                  </div>
                </div>
                <input ref="slotFileInput" type="file" hidden @change="handleSlotFileSelect" />
                <a-button type="primary" long :loading="uploading" :disabled="!canSubmitMulti" style="margin-top: 12px" @click="handleMultiSubmit">
                  <template #icon><icon-upload /></template>确认提交 ({{ Object.keys(pendingFiles).length }} 个文件)
                </a-button>
                <div class="hint center">
                  <template v-if="!canSubmitMulti && missingRequiredSlots.length > 0">
                    请选择必填文件：{{ missingRequiredSlots.join('、') }}
                  </template>
                  <template v-else-if="Object.keys(pendingFiles).length === 0">
                    请选择要提交的文件
                  </template>
                  <template v-else>
                    已选择 {{ Object.keys(pendingFiles).length }} 个文件，点击提交
                  </template>
                </div>
              </template>
              
              <!-- 单文件模式 -->
              <template v-else>
                <div class="upload-box" @click="triggerUpload">
                  <icon-upload :size="24" />
                  <div>点击选择或拖拽文件到此处</div>
                  <div class="hint">支持格式: {{ currentAllowedFormats?.join(', ') || '所有格式' }}</div>
                </div>
                <input ref="fileInput" type="file" hidden @change="handleFileSelect" />
                <a-button type="primary" long :loading="uploading" :disabled="!canSubmit" style="margin-top: 12px" @click="handleSubmit">
                  <template #icon><icon-upload /></template>确认提交
                </a-button>
                <div class="hint center">
                  <template v-if="!pendingFile">请先选择要提交的文件</template>
                  <template v-else>将提交: {{ pendingFile.name }}</template>
                </div>
              </template>
              
              <!-- 被打回提示 -->
              <div v-if="rejectedSubmissions.length > 0" class="rejected-box">
                <icon-exclamation-circle style="color: rgb(var(--danger-6))" />
                <div class="rejected-info">
                  <span>有 {{ rejectedSubmissions.length }} 个文件被打回，请重新提交</span>
                  <div class="rejected-files">
                    <span v-for="sub in rejectedSubmissions" :key="sub.id" class="rejected-file">
                      {{ sub.slot_name || sub.renamed_filename }}
                    </span>
                  </div>
                </div>
              </div>
              
              <div v-if="normalSubmissions.length > 0" class="success-box">
                <icon-check-circle style="color: rgb(var(--success-6))" />
                <span>已成功提交 {{ normalSubmissions.length }} 个文件</span>
                <a-link @click="selectFile(normalSubmissions[0])">查看</a-link>
              </div>
            </div>
          </div>
        </div>
        <div class="col col-mid">
          <div class="panel full">
            <div class="panel-title">已提交文件</div>
            <div class="panel-body scroll">
              <div v-if="submissions.length === 0" class="empty">
                <icon-empty :size="40" />
                <div>加入提交了多个文档</div>
                <div>在这里点击选择</div>
              </div>
              <div v-for="sub in submissions" :key="sub.id" class="file-row" :class="{ active: selectedSub?.id === sub.id, rejected: sub.status === 'rejected' }" @click="selectFile(sub)">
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
                  <a-popconfirm content="确定删除?" @ok="deleteFile(sub)">
                    <a-button type="text" size="mini" status="danger" @click.stop><icon-delete /></a-button>
                  </a-popconfirm>
                </a-space>
              </div>
            </div>
          </div>
        </div>
        <div class="col col-right">
          <div class="panel full">
            <div class="panel-title">内容预览</div>
            <div class="panel-body preview-body">
              <div v-if="!selectedSub" class="empty">
                <icon-eye :size="48" />
                <div>点击上传的文件后显示内容预览区域</div>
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
                    <div class="binary-name">{{ selectedSub.renamed_filename }}</div>
                    <div class="binary-size">{{ formatFileSize(selectedSub.file_size) }}</div>
                    <div class="binary-type">{{ getFileTypeDesc(selectedSub.renamed_filename) }}</div>
                  </div>
                  <a-button type="primary" @click="downloadFile(selectedSub)">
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
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import taskApi from '../../api/task'
import submissionApi from '../../api/submission'
import api from '../../api/index'
import { Message } from '@arco-design/web-vue'

const route = useRoute()
const taskId = Number(route.params.id)
const loading = ref(false)
const uploading = ref(false)
const task = ref<any>(null)
const submissions = ref<any[]>([])
const pendingFile = ref<File | null>(null)
const fileInput = ref<HTMLInputElement | null>(null)
const slotFileInput = ref<HTMLInputElement | null>(null)
const selectedSub = ref<any>(null)
const selectedSlot = ref('')
const currentUploadSlot = ref('')  // 当前正在选择文件的槽位
const pendingFiles = ref<Record<string, File>>({})  // 多文件模式：槽位名 -> 文件
const previewLoading = ref(false)
const previewUrl = ref('')
const textContent = ref('')
const markdownHtml = ref('')
const officePreviewUrl = ref('')

// 文件类型分类
const imgExts = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg', '.ico', '.tiff', '.tif']
const vidExts = ['.mp4', '.webm', '.ogg', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.m4v']
const audExts = ['.mp3', '.wav', '.ogg', '.flac', '.aac', '.m4a', '.wma']
const txtExts = ['.txt', '.json', '.xml', '.html', '.css', '.js', '.ts', '.py', '.java', '.sql', '.c', '.cpp', '.h', '.sh', '.yml', '.yaml', '.log', '.csv', '.ini', '.conf', '.env', '.gitignore', '.vue', '.jsx', '.tsx', '.go', '.rs', '.php', '.rb', '.swift', '.kt']
const mdExts = ['.md', '.markdown']
const pdfExts = ['.pdf']
const officeExts = ['.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx']
const archiveExts = ['.zip', '.rar', '.7z', '.tar', '.gz', '.bz2', '.xz', '.tar.gz', '.tar.bz2']

// 当前允许的格式（根据槽位或任务设置）
const currentAllowedFormats = computed(() => {
  if (task.value?.file_mode === 'multi' && selectedSlot.value) {
    const slot = task.value.file_slots?.find((s: any) => s.name === selectedSlot.value)
    if (slot?.allowed_formats?.length) return slot.allowed_formats
  }
  return task.value?.allowed_formats || []
})

// 是否可以提交（单文件模式）
const canSubmit = computed(() => {
  if (!pendingFile.value) return false
  return true
})

// 缺少的必填槽位
const missingRequiredSlots = computed(() => {
  if (task.value?.file_mode !== 'multi' || !task.value?.file_slots?.length) return []
  return task.value.file_slots
    .filter((slot: any) => slot.required && !pendingFiles.value[slot.name] && !getSlotSubmission(slot.name))
    .map((slot: any) => slot.name)
})

// 是否可以提交（多文件模式）
const canSubmitMulti = computed(() => {
  // 必须有至少一个待上传文件
  if (Object.keys(pendingFiles.value).length === 0) return false
  // 所有必填槽位必须有文件（待上传或已提交）
  return missingRequiredSlots.value.length === 0
})

// 被打回的提交
const rejectedSubmissions = computed(() => {
  return submissions.value.filter(s => s.status === 'rejected')
})

// 正常的提交（未被打回）
const normalSubmissions = computed(() => {
  return submissions.value.filter(s => s.status !== 'rejected')
})

// 获取槽位的提交记录
function getSlotSubmission(slotName: string) {
  return submissions.value.find(s => s.slot_name === slotName)
}

const previewType = computed(() => {
  if (!selectedSub.value) return ''
  const ext = getExt(selectedSub.value.renamed_filename)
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

// 简单的Markdown转HTML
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
    task.value = await taskApi.getTask(taskId)
    const all = await submissionApi.getMySubmissions()
    submissions.value = all.filter((s: any) => s.task_id === taskId)
  } finally {
    loading.value = false
  }
})

onUnmounted(() => {
  if (previewUrl.value?.startsWith('blob:')) URL.revokeObjectURL(previewUrl.value)
})

function triggerUpload() {
  fileInput.value?.click()
}

// 多文件模式：触发特定槽位的文件选择
function triggerSlotUpload(slotName: string) {
  currentUploadSlot.value = slotName
  slotFileInput.value?.click()
}

// 多文件模式：移除槽位文件
function removeSlotFile(slotName: string) {
  delete pendingFiles.value[slotName]
}

// 多文件模式：处理槽位文件选择
function handleSlotFileSelect(e: Event) {
  const input = e.target as HTMLInputElement
  if (input.files?.[0] && currentUploadSlot.value) {
    const file = input.files[0]
    const slotName = currentUploadSlot.value
    const slot = task.value?.file_slots?.find((s: any) => s.name === slotName)
    const allowed = slot?.allowed_formats?.length ? slot.allowed_formats : (task.value?.allowed_formats || [])
    const maxSize = task.value?.max_file_size || 10485760
    const ext = '.' + file.name.split('.').pop()?.toLowerCase()
    
    // 只有当 allowed 数组非空时才检查格式
    if (allowed && allowed.length > 0 && !allowed.includes(ext)) {
      Message.warning('文件格式不支持，允许的格式：' + allowed.join(', '))
      input.value = ''
      return
    }
    if (file.size > maxSize) {
      Message.warning('文件超过大小限制')
      input.value = ''
      return
    }
    pendingFiles.value[slotName] = file
  }
  input.value = ''
  currentUploadSlot.value = ''
}

function handleFileSelect(e: Event) {
  const input = e.target as HTMLInputElement
  if (input.files?.[0]) {
    const file = input.files[0]
    const allowed = currentAllowedFormats.value
    const maxSize = task.value?.max_file_size || 10485760
    const ext = '.' + file.name.split('.').pop()?.toLowerCase()
    // 只有当 allowed 数组非空时才检查格式
    if (allowed && allowed.length > 0 && !allowed.includes(ext)) {
      Message.warning('文件格式不支持，允许的格式：' + allowed.join(', '))
      return
    }
    if (file.size > maxSize) {
      Message.warning('文件超过大小限制')
      return
    }
    pendingFile.value = file
  }
  input.value = ''
}

async function handleSubmit() {
  if (!pendingFile.value) return
  uploading.value = true
  try {
    const fd = new FormData()
    fd.append('file', pendingFile.value)
    fd.append('task_id', String(taskId))
    const result = await submissionApi.submit(fd)
    const idx = submissions.value.findIndex(x => x.id === result.id)
    if (idx >= 0) submissions.value[idx] = result
    else submissions.value.unshift(result)
    Message.success('提交成功')
    pendingFile.value = null
    selectFile(result)
  } catch (e: any) {
    Message.error(e.error?.message || '提交失败')
  } finally {
    uploading.value = false
  }
}

// 多文件模式：批量提交
async function handleMultiSubmit() {
  const files = pendingFiles.value
  const slotNames = Object.keys(files)
  if (slotNames.length === 0) return
  
  uploading.value = true
  try {
    // 使用批量上传接口
    const fd = new FormData()
    fd.append('task_id', String(taskId))
    slotNames.forEach(slotName => {
      fd.append('files', files[slotName])
      fd.append('slot_names', slotName)
    })
    
    const results = await submissionApi.submitBatch(fd)
    
    // 更新提交列表
    results.forEach((result: any) => {
      const idx = submissions.value.findIndex(x => x.id === result.id)
      if (idx >= 0) submissions.value[idx] = result
      else submissions.value.unshift(result)
    })
    
    Message.success(`成功提交 ${results.length} 个文件`)
    pendingFiles.value = {}
    if (results.length > 0) {
      selectFile(results[0])
    }
  } catch (e: any) {
    Message.error(e.error?.message || '提交失败')
  } finally {
    uploading.value = false
  }
}

async function selectFile(sub: any) {
  selectedSub.value = sub
  previewLoading.value = true
  textContent.value = ''
  markdownHtml.value = ''
  officePreviewUrl.value = ''
  if (previewUrl.value?.startsWith('blob:')) URL.revokeObjectURL(previewUrl.value)
  previewUrl.value = ''
  
  const ext = getExt(sub.renamed_filename)
  
  try {
    const blob = await api.get('/submissions/' + sub.id + '/preview', { responseType: 'blob' }) as Blob
    if (blob && blob.size > 0) {
      // 检查返回的是否是HTML（Office/压缩包转换后的结果）
      const contentType = blob.type || ''
      const isHtmlResponse = contentType.includes('text/html')
      
      if (isHtmlResponse && (officeExts.includes(ext) || archiveExts.includes(ext))) {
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
    const blob = await taskApi.downloadSubmission(taskId, sub.id) as Blob
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = sub.renamed_filename
    a.click()
  } catch {
    Message.error('下载失败')
  }
}

async function deleteFile(sub: any) {
  try {
    await submissionApi.delete(sub.id)
    submissions.value = submissions.value.filter(x => x.id !== sub.id)
    if (selectedSub.value?.id === sub.id) {
      selectedSub.value = null
      previewUrl.value = ''
    }
    Message.success('已删除')
  } catch {
    Message.error('删除失败')
  }
}
</script>

<style scoped>
.task-detail-page {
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
  width: 300px;
  flex-shrink: 0;
  overflow-y: auto;
}
.col-mid {
  width: 250px;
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
}
.panel-body {
  padding: 12px;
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
.info-line {
  display: flex;
  font-size: 12px;
  padding: 6px 0;
  border-bottom: 1px dashed var(--color-border-2);
}
.info-line:last-child {
  border-bottom: none;
}
.info-line .label {
  width: 80px;
  flex-shrink: 0;
  color: var(--color-text-3);
}
.upload-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 20px;
  border: 2px dashed var(--color-border-2);
  border-radius: 6px;
  cursor: pointer;
  color: var(--color-text-3);
  font-size: 13px;
}
.upload-box:hover {
  border-color: rgb(var(--primary-6));
  color: rgb(var(--primary-6));
}
.slot-selector {
  margin-bottom: 12px;
  padding: 10px;
  background: var(--color-fill-1);
  border-radius: 6px;
}
.slot-label {
  font-size: 12px;
  color: var(--color-text-2);
  margin-bottom: 8px;
}
.slot-radio {
  width: 100%;
  margin-bottom: 6px;
  padding: 8px;
  border: 1px solid var(--color-border-2);
  border-radius: 4px;
}
.slot-radio:hover {
  background: var(--color-fill-2);
}
.slot-info {
  display: flex;
  align-items: center;
  gap: 6px;
}
.slot-name {
  font-weight: 500;
}
.slot-formats {
  font-size: 11px;
  color: var(--color-text-3);
  margin-left: 22px;
}
/* 多文件上传样式 */
.multi-slot-upload {
  margin-bottom: 12px;
}
.slot-upload-item {
  padding: 10px;
  background: var(--color-fill-1);
  border-radius: 6px;
  margin-bottom: 8px;
}
.slot-header {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 4px;
}
.slot-file-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 8px;
}
.selected-file {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: rgb(var(--primary-6));
  background: rgb(var(--primary-1));
  padding: 4px 8px;
  border-radius: 4px;
  word-break: break-all;
}
.selected-file .remove-file {
  cursor: pointer;
  color: var(--color-text-3);
  margin-left: 4px;
}
.selected-file .remove-file:hover {
  color: rgb(var(--danger-6));
}
.no-file {
  font-size: 12px;
  color: var(--color-text-4);
}
.hint {
  font-size: 11px;
  color: var(--color-text-4);
}
.hint.center {
  text-align: center;
  margin-top: 6px;
}
.rejected-box {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-top: 12px;
  padding: 10px 12px;
  background: rgb(var(--danger-1));
  border: 1px solid rgb(var(--danger-3));
  border-radius: 4px;
  font-size: 12px;
}
.rejected-info {
  flex: 1;
}
.rejected-files {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 4px;
}
.rejected-file {
  padding: 2px 6px;
  background: rgb(var(--danger-2));
  border-radius: 3px;
  font-size: 11px;
  color: rgb(var(--danger-6));
}
.success-box {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  margin-top: 12px;
  padding: 8px;
  background: rgb(var(--success-1));
  border-radius: 4px;
  font-size: 12px;
}
.recent-box {
  margin-top: 8px;
  padding: 8px;
  background: var(--color-fill-1);
  border-radius: 4px;
  font-size: 12px;
  color: var(--color-text-2);
}
.file-row.rejected {
  background: rgb(var(--danger-1));
  border-color: rgb(var(--danger-3));
}
.empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  height: 100%;
  min-height: 150px;
  color: var(--color-text-4);
  font-size: 12px;
  text-align: center;
}
.file-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px;
  border: 1px solid var(--color-border-2);
  border-radius: 4px;
  cursor: pointer;
  margin-bottom: 8px;
}
.file-row:hover {
  background: var(--color-fill-2);
}
.file-row.active {
  background: rgb(var(--primary-1));
  border-color: rgb(var(--primary-6));
}
.file-icon {
  font-size: 20px;
  color: var(--color-text-3);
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

/* Mobile responsive */
@media (max-width: 992px) {
  .three-cols {
    flex-direction: column;
    overflow-y: auto;
  }
  
  .col-left, .col-mid, .col-right {
    width: 100%;
    flex-shrink: 0;
  }
  
  .col-left {
    order: 1;
  }
  
  .col-mid {
    order: 3;
    max-height: 300px;
  }
  
  .col-right {
    order: 2;
    min-height: 300px;
    max-height: 400px;
  }
  
  .panel.full {
    min-height: 200px;
  }
}

@media (max-width: 768px) {
  .page-header {
    padding-bottom: 8px;
    gap: 8px;
  }
  
  .title {
    font-size: 14px;
    flex: 1;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  
  .three-cols {
    gap: 8px;
  }
  
  .panel-title {
    padding: 8px 10px;
    font-size: 12px;
  }
  
  .panel-body {
    padding: 10px;
  }
  
  .info-line {
    flex-direction: column;
    gap: 2px;
  }
  
  .info-line .label {
    width: auto;
  }
  
  .upload-box {
    padding: 16px;
  }
  
  .slot-upload-item {
    padding: 8px;
  }
  
  .slot-file-row {
    flex-wrap: wrap;
  }
  
  .selected-file {
    max-width: 100%;
  }
  
  .file-row {
    padding: 8px;
  }
  
  .col-right {
    min-height: 250px;
    max-height: 350px;
  }
}
</style>
