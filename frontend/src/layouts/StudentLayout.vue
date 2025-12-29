<template>
  <a-layout class="layout">
    <a-layout-sider
      v-model:collapsed="collapsed"
      :width="220"
      :collapsed-width="48"
      breakpoint="lg"
      collapsible
      @collapse="onCollapse"
    >
      <div class="logo">
        <icon-folder :size="24" style="color: rgb(var(--primary-6))" />
        <h1 v-if="!collapsed">文件收集</h1>
      </div>
      <a-menu
        :selected-keys="[currentRoute]"
        @menu-item-click="handleMenuClick"
      >
        <a-menu-item key="StudentTasks">
          <template #icon><icon-file /></template>
          任务列表
        </a-menu-item>
        <a-menu-item key="MySubmissions">
          <template #icon><icon-upload /></template>
          我的提交
        </a-menu-item>
        <a-menu-item key="StudentSettings">
          <template #icon><icon-settings /></template>
          个人设置
        </a-menu-item>
        <!-- 有管理权限的学生显示管理菜单 -->
        <template v-if="userStore.user?.can_manage">
          <a-divider style="margin: 8px 0" />
          <a-sub-menu key="manage">
            <template #icon><icon-apps /></template>
            <template #title>任务管理</template>
            <a-menu-item key="ManagerTasks">
              <template #icon><icon-list /></template>
              我的任务
            </a-menu-item>
            <a-menu-item key="ManagerCreateTask">
              <template #icon><icon-plus /></template>
              发布任务
            </a-menu-item>
            <a-menu-item key="ManagerNamingTemplates">
              <template #icon><icon-code /></template>
              命名模板
            </a-menu-item>
          </a-sub-menu>
        </template>
      </a-menu>
    </a-layout-sider>
    <a-layout>
      <a-layout-header class="header">
        <a-space>
          <a-button type="text" @click="collapsed = !collapsed">
            <template #icon>
              <icon-menu-unfold v-if="collapsed" />
              <icon-menu-fold v-else />
            </template>
          </a-button>
          <a-breadcrumb>
            <a-breadcrumb-item>
              <icon-home />
            </a-breadcrumb-item>
            <a-breadcrumb-item>{{ currentPageTitle }}</a-breadcrumb-item>
          </a-breadcrumb>
        </a-space>
        <a-space :size="16">
          <a-dropdown trigger="click">
            <a-space style="cursor: pointer">
              <a-avatar :size="32">
                <icon-user />
              </a-avatar>
              <span>{{ userStore.user?.name || userStore.user?.username }}</span>
              <icon-down />
            </a-space>
            <template #content>
              <a-doption disabled>
                <icon-idcard /> 学号: {{ userStore.user?.student_id }}
              </a-doption>
              <a-doption disabled>
                <icon-email /> {{ userStore.user?.email }}
              </a-doption>
              <a-divider style="margin: 4px 0" />
              <a-doption @click="router.push({ name: 'StudentSettings' })">
                <icon-settings /> 个人设置
              </a-doption>
              <a-doption @click="handleLogout">
                <icon-export /> 退出登录
              </a-doption>
            </template>
          </a-dropdown>
        </a-space>
      </a-layout-header>
      <a-layout-content class="content">
        <router-view />
      </a-layout-content>
      <a-layout-footer class="footer">
        文件收集系统 © 2026 By LuoZe
      </a-layout-footer>
    </a-layout>
    
    <!-- 首次登录完善信息弹框 -->
    <a-modal
      v-model:visible="showProfileModal"
      title="完善个人信息"
      :closable="false"
      :mask-closable="false"
      :footer="false"
      width="500px"
    >
      <div class="profile-modal">
        <div class="profile-tip">
          <icon-info-circle style="color: rgb(var(--primary-6))" />
          <span>首次登录请完善以下信息，以便正常使用系统功能</span>
        </div>
        <a-form :model="profileForm" layout="vertical">
          <a-form-item v-if="!userStore.user?.class_id" field="class_id" label="班级" required>
            <a-select v-model="profileForm.class_id" placeholder="请选择班级">
              <a-option v-for="c in classes" :key="c.id" :value="c.id">{{ c.name }}</a-option>
            </a-select>
          </a-form-item>
          <a-form-item v-if="!userStore.user?.email" field="email" label="邮箱" required>
            <a-input v-model="profileForm.email" placeholder="请输入邮箱" />
          </a-form-item>
          <a-form-item v-for="field in requiredCustomFields" :key="field.name" :field="field.name" :label="field.label" required>
            <a-input v-if="field.field_type === 'text'" v-model="profileForm.custom_fields[field.name]" :placeholder="field.placeholder || `请输入${field.label}`" />
            <a-select v-else-if="field.field_type === 'select'" v-model="profileForm.custom_fields[field.name]" :placeholder="`请选择${field.label}`">
              <a-option v-for="opt in field.options" :key="opt" :value="opt">{{ opt }}</a-option>
            </a-select>
          </a-form-item>
          <a-form-item>
            <a-button type="primary" long :loading="profileSubmitting" @click="submitProfile">
              保存并继续
            </a-button>
          </a-form-item>
        </a-form>
      </div>
    </a-modal>
  </a-layout>
</template>

<script setup lang="ts">
import { ref, computed, reactive, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '../stores/user'
import api from '../api/index'
import adminApi from '../api/admin'
import { Message } from '@arco-design/web-vue'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const collapsed = ref(false)
const showProfileModal = ref(false)
const profileSubmitting = ref(false)
const classes = ref<any[]>([])
const customFields = ref<any[]>([])

const profileForm = reactive({
  class_id: null as number | null,
  email: '',
  custom_fields: {} as Record<string, string>
})

// 需要填写的必填自定义字段（用户还没填的）
const requiredCustomFields = computed(() => {
  return customFields.value.filter(f => {
    if (!f.required) return false
    const userValue = userStore.user?.custom_fields?.[f.name]
    return !userValue
  })
})

const currentRoute = computed(() => route.name as string)

const pageTitles: Record<string, string> = {
  StudentTasks: '任务列表',
  MySubmissions: '我的提交',
  TaskDetail: '任务详情',
  StudentSettings: '个人设置',
  ManagerTasks: '我的任务',
  ManagerCreateTask: '发布任务',
  ManagerTaskStats: '任务统计',
  ManagerNamingTemplates: '命名模板'
}

const currentPageTitle = computed(() => pageTitles[currentRoute.value] || '学生端')

onMounted(async () => {
  // 加载班级和自定义字段
  try {
    const [classesData, fieldsData] = await Promise.all([
      adminApi.getClasses(),
      adminApi.getCustomFields()
    ])
    classes.value = classesData
    customFields.value = fieldsData
    
    // 检查是否需要完善信息
    checkProfileComplete()
  } catch (e) {
    console.error('加载数据失败', e)
  }
})

function checkProfileComplete() {
  const user = userStore.user
  if (!user) return
  
  // 检查必填信息是否完整
  const needClass = !user.class_id
  const needEmail = !user.email
  const needCustomFields = requiredCustomFields.value.length > 0
  
  if (needClass || needEmail || needCustomFields) {
    showProfileModal.value = true
    // 预填已有信息
    profileForm.class_id = user.class_id
    profileForm.email = user.email || ''
    profileForm.custom_fields = { ...(user.custom_fields || {}) }
  }
}

async function submitProfile() {
  // 验证
  if (!userStore.user?.class_id && !profileForm.class_id) {
    Message.warning('请选择班级')
    return
  }
  if (!userStore.user?.email && !profileForm.email) {
    Message.warning('请输入邮箱')
    return
  }
  for (const field of requiredCustomFields.value) {
    if (!profileForm.custom_fields[field.name]) {
      Message.warning(`请填写${field.label}`)
      return
    }
  }
  
  profileSubmitting.value = true
  try {
    const data: any = {}
    if (!userStore.user?.class_id && profileForm.class_id) {
      data.class_id = profileForm.class_id
    }
    if (!userStore.user?.email && profileForm.email) {
      data.email = profileForm.email
    }
    if (Object.keys(profileForm.custom_fields).length > 0) {
      data.custom_fields = {
        ...(userStore.user?.custom_fields || {}),
        ...profileForm.custom_fields
      }
    }
    
    const updatedUser = await api.post('/auth/update-profile', data)
    userStore.setUser(updatedUser)
    showProfileModal.value = false
    Message.success('信息保存成功')
  } catch (e: any) {
    Message.error(e.error?.message || '保存失败')
  } finally {
    profileSubmitting.value = false
  }
}

function onCollapse(val: boolean) {
  collapsed.value = val
}

function handleMenuClick(key: string) {
  router.push({ name: key })
}

function handleLogout() {
  userStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.layout {
  min-height: 100vh;
}

.logo {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 48px;
  padding: 0 12px;
  overflow: hidden;
}

.logo h1 {
  margin: 0 0 0 8px;
  font-size: 16px;
  font-weight: 600;
  color: var(--color-text-1);
  white-space: nowrap;
}

.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 48px;
  padding: 0 16px;
  background: var(--color-bg-2);
  border-bottom: 1px solid var(--color-border);
}

.content {
  padding: 16px;
  background: var(--color-fill-2);
  height: calc(100vh - 48px - 48px);
  overflow: auto;
}

.footer {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 48px;
  color: var(--color-text-3);
  font-size: 12px;
}

.profile-modal {
  padding: 8px 0;
}

.profile-tip {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px;
  background: rgb(var(--primary-1));
  border-radius: 4px;
  margin-bottom: 16px;
  font-size: 13px;
  color: var(--color-text-2);
}

/* Mobile responsive */
@media (max-width: 768px) {
  .header {
    padding: 0 8px;
  }
  
  .header :deep(.arco-breadcrumb) {
    display: none;
  }
  
  .header :deep(.arco-space) {
    gap: 8px !important;
  }
  
  .header span {
    max-width: 80px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  
  .content {
    padding: 8px;
    height: calc(100vh - 48px - 40px);
  }
  
  .footer {
    height: 40px;
    font-size: 11px;
  }
  
  :deep(.arco-layout-sider) {
    position: fixed !important;
    z-index: 100;
    height: 100vh;
  }
  
  :deep(.arco-layout-sider-collapsed) {
    width: 0 !important;
    min-width: 0 !important;
  }
  
  .profile-modal :deep(.arco-modal) {
    width: 90% !important;
    max-width: 400px;
  }
}
</style>
