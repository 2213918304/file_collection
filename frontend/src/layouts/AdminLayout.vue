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
        :default-open-keys="['task', 'user', 'system']"
        :auto-open="true"
        :auto-open-selected="true"
        @menu-item-click="handleMenuClick"
      >
        <a-menu-item key="Dashboard">
          <template #icon><icon-dashboard /></template>
          工作台
        </a-menu-item>
        <a-sub-menu key="task">
          <template #icon><icon-file /></template>
          <template #title>任务管理</template>
          <a-menu-item key="TaskManage">任务列表</a-menu-item>
        </a-sub-menu>
        <a-sub-menu key="user">
          <template #icon><icon-user /></template>
          <template #title>用户管理</template>
          <a-menu-item key="ClassManage">班级管理</a-menu-item>
          <a-menu-item key="StudentManage">学生管理</a-menu-item>
        </a-sub-menu>
        <a-sub-menu key="system">
          <template #icon><icon-settings /></template>
          <template #title>系统设置</template>
          <a-menu-item key="EmailTemplate">邮件模板</a-menu-item>
          <a-menu-item key="CustomFields">自定义字段</a-menu-item>
          <a-menu-item key="NamingTemplates">命名模板</a-menu-item>
          <a-menu-item key="Settings">系统配置</a-menu-item>
        </a-sub-menu>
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
            <a-breadcrumb-item v-for="item in breadcrumbs" :key="item">
              {{ item }}
            </a-breadcrumb-item>
          </a-breadcrumb>
        </a-space>
        <a-space :size="16">
          <a-dropdown trigger="click">
            <a-space style="cursor: pointer">
              <a-avatar :size="32">
                <icon-user />
              </a-avatar>
              <span>{{ userStore.user?.name || '管理员' }}</span>
              <icon-down />
            </a-space>
            <template #content>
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
  </a-layout>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '../stores/user'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const collapsed = ref(false)

const currentRoute = computed(() => route.name as string)

const breadcrumbMap: Record<string, string[]> = {
  Dashboard: ['工作台'],
  TaskManage: ['任务管理', '任务列表'],
  TaskStatistics: ['任务管理', '任务统计'],
  ClassManage: ['用户管理', '班级管理'],
  StudentManage: ['用户管理', '学生管理'],
  EmailTemplate: ['系统设置', '邮件模板'],
  CustomFields: ['系统设置', '自定义字段'],
  NamingTemplates: ['系统设置', '命名模板'],
  Settings: ['系统设置', '系统配置']
}

const breadcrumbs = computed(() => breadcrumbMap[currentRoute.value] || [])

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
}
</style>
