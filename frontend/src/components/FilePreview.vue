<template>
  <a-modal 
    v-model:visible="visible" 
    :title="fileName" 
    width="90vw"
    :body-style="{ padding: 0, height: '80vh', overflow: 'hidden' }"
    :footer="false"
    unmount-on-close
  >
    <div class="preview-container">
      <!-- 加载中 -->
      <div v-if="loading" class="preview-loading">
        <a-spin size="32" />
        <div style="margin-top: 12px">加载中...</div>
      </div>
      
      <!-- 图片预览 -->
      <div v-else-if="previewType === 'image'" class="preview-image">
        <img :src="blobUrl" :alt="fileName" />
      </div>
      
      <!-- PDF预览 -->
      <iframe v-else-if="previewType === 'pdf'" :src="blobUrl" class="preview-iframe" />
      
      <!-- 视频预览 -->
      <video v-else-if="previewType === 'video'" :src="blobUrl" controls class="preview-video" />
      
      <!-- 音频预览 -->
      <div v-else-if="previewType === 'audio'" class="preview-audio">
        <icon-music :size="64" style="color: var(--color-text-3)" />
        <audio :src="blobUrl" controls style="margin-top: 20px; width: 100%; max-width: 400px" />
      </div>
      
      <!-- 文本/代码预览 -->
      <div v-else-if="previewType === 'text'" class="preview-text">
        <pre>{{ textContent }}</pre>
      </div>
      
      <!-- Markdown预览 -->
      <div v-else-if="previewType === 'markdown'" class="preview-markdown" v-html="markdownHtml" />
      
      <!-- Office文档预览提示 -->
      <div v-else-if="previewType === 'office'" class="preview-office-hint">
        <icon-file :size="64" style="color: var(--color-text-3)" />
        <div style="margin-top: 16px; font-size: 16px">{{ fileName }}</div>
        <div style="margin-top: 8px; color: var(--color-text-3)">
          Office文档请下载后使用本地软件打开
        </div>
        <a-button type="primary" style="margin-top: 20px" @click="downloadFile">
          <template #icon><icon-download /></template>
          下载文件
        </a-button>
      </div>
      
      <!-- 不支持预览 -->
      <div v-else class="preview-unsupported">
        <icon-file :size="64" style="color: var(--color-text-3)" />
        <div style="margin-top: 16px; font-size: 16px">{{ fileName }}</div>
        <div style="margin-top: 8px; color: var(--color-text-3)">
          该文件格式暂不支持在线预览
        </div>
        <a-button type="primary" style="margin-top: 20px" @click="downloadFile">
          <template #icon><icon-download /></template>
          下载文件
        </a-button>
      </div>
    </div>
  </a-modal>
</template>

<script setup lang="ts">
import { ref, computed, watch, onUnmounted } from 'vue'
import api from '../api/index'

const props = defineProps<{
  modelValue: boolean
  fileUrl: string
  fileName: string
}>()

const emit = defineEmits(['update:modelValue', 'download'])

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val)
})

const loading = ref(false)
const textContent = ref('')
const markdownHtml = ref('')
const blobUrl = ref('')

// 文件类型映射
const imageExts = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg', '.ico']
const videoExts = ['.mp4', '.webm', '.ogg', '.mov', '.avi']
const audioExts = ['.mp3', '.wav', '.ogg', '.flac', '.aac', '.m4a']
const textExts = ['.txt', '.json', '.xml', '.html', '.css', '.js', '.ts', '.py', '.java', '.c', '.cpp', '.h', '.go', '.rs', '.sql', '.sh', '.bat', '.yml', '.yaml', '.ini', '.conf', '.log', '.csv']
const officeExts = ['.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx']
const pdfExts = ['.pdf']
const mdExts = ['.md', '.markdown']

const fileExt = computed(() => {
  const name = props.fileName.toLowerCase()
  const idx = name.lastIndexOf('.')
  return idx > -1 ? name.slice(idx) : ''
})

const previewType = computed(() => {
  const ext = fileExt.value
  if (imageExts.includes(ext)) return 'image'
  if (videoExts.includes(ext)) return 'video'
  if (audioExts.includes(ext)) return 'audio'
  if (pdfExts.includes(ext)) return 'pdf'
  if (textExts.includes(ext)) return 'text'
  if (mdExts.includes(ext)) return 'markdown'
  if (officeExts.includes(ext)) return 'office'
  return 'unsupported'
})

watch(() => props.modelValue, async (val) => {
  if (val && props.fileUrl) {
    await loadPreview()
  } else {
    // 清理
    if (blobUrl.value) {
      URL.revokeObjectURL(blobUrl.value)
      blobUrl.value = ''
    }
    textContent.value = ''
    markdownHtml.value = ''
  }
})

onUnmounted(() => {
  if (blobUrl.value) {
    URL.revokeObjectURL(blobUrl.value)
  }
})

async function loadPreview() {
  loading.value = true
  
  try {
    // 使用preview接口获取文件
    const previewPath = props.fileUrl.replace('/download', '/preview')
    const response = await api.get(previewPath, { responseType: 'blob' })
    const blob = response as Blob
    
    if (previewType.value === 'text' || previewType.value === 'markdown') {
      // 文本文件读取内容
      const text = await blob.text()
      if (previewType.value === 'markdown') {
        markdownHtml.value = parseMarkdown(text)
      } else {
        textContent.value = text
      }
      blobUrl.value = 'loaded'
    } else {
      // 其他文件创建Blob URL
      blobUrl.value = URL.createObjectURL(blob)
    }
  } catch (error) {
    console.error('Preview load error:', error)
  } finally {
    loading.value = false
  }
}

// 简单的Markdown解析
function parseMarkdown(md: string): string {
  return md
    .replace(/^### (.*$)/gim, '<h3>$1</h3>')
    .replace(/^## (.*$)/gim, '<h2>$1</h2>')
    .replace(/^# (.*$)/gim, '<h1>$1</h1>')
    .replace(/\*\*(.*)\*\*/gim, '<strong>$1</strong>')
    .replace(/\*(.*)\*/gim, '<em>$1</em>')
    .replace(/`([^`]+)`/gim, '<code>$1</code>')
    .replace(/```([\s\S]*?)```/gim, '<pre><code>$1</code></pre>')
    .replace(/\n/gim, '<br>')
}

function downloadFile() {
  emit('download')
}
</script>

<style scoped>
.preview-container {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--color-bg-2);
}

.preview-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  color: var(--color-text-2);
}

.preview-image {
  max-width: 100%;
  max-height: 100%;
  overflow: auto;
  padding: 16px;
}

.preview-image img {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
}

.preview-iframe {
  width: 100%;
  height: 100%;
  border: none;
}

.preview-video {
  max-width: 100%;
  max-height: 100%;
}

.preview-audio {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 40px;
}

.preview-text {
  width: 100%;
  height: 100%;
  overflow: auto;
  padding: 16px;
  background: var(--color-bg-1);
}

.preview-text pre {
  margin: 0;
  white-space: pre-wrap;
  word-wrap: break-word;
  font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
  font-size: 13px;
  line-height: 1.6;
}

.preview-markdown {
  width: 100%;
  height: 100%;
  overflow: auto;
  padding: 24px 32px;
  background: var(--color-bg-1);
  line-height: 1.8;
}

.preview-markdown :deep(h1),
.preview-markdown :deep(h2),
.preview-markdown :deep(h3) {
  margin: 16px 0 8px;
}

.preview-markdown :deep(code) {
  background: var(--color-fill-2);
  padding: 2px 6px;
  border-radius: 4px;
  font-family: monospace;
}

.preview-markdown :deep(pre) {
  background: var(--color-fill-2);
  padding: 12px;
  border-radius: 4px;
  overflow-x: auto;
}

.preview-office-hint,
.preview-unsupported {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 40px;
  text-align: center;
}
</style>
