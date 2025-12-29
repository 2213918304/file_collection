import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../stores/user'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'Login',
      component: () => import('../views/auth/Login.vue')
    },
    {
      path: '/register',
      name: 'Register',
      component: () => import('../views/auth/Register.vue')
    },
    {
      path: '/student',
      component: () => import('../layouts/StudentLayout.vue'),
      meta: { requiresAuth: true, role: 'student' },
      children: [
        {
          path: '',
          redirect: '/student/tasks'
        },
        {
          path: 'tasks',
          name: 'StudentTasks',
          component: () => import('../views/student/TaskList.vue')
        },
        {
          path: 'tasks/:id',
          name: 'StudentTaskDetail',
          component: () => import('../views/student/TaskDetail.vue')
        },
        {
          path: 'submissions',
          name: 'MySubmissions',
          component: () => import('../views/student/MySubmissions.vue')
        },
        {
          path: 'settings',
          name: 'StudentSettings',
          component: () => import('../views/student/Settings.vue')
        },
        // 有管理权限的学生可以访问的路由
        {
          path: 'manage/tasks',
          name: 'ManagerTasks',
          component: () => import('../views/student/ManagerTasks.vue'),
          meta: { requiresManage: true }
        },
        {
          path: 'manage/tasks/create',
          name: 'ManagerCreateTask',
          component: () => import('../views/student/ManagerCreateTask.vue'),
          meta: { requiresManage: true }
        },
        {
          path: 'manage/tasks/:id/edit',
          name: 'ManagerEditTask',
          component: () => import('../views/student/ManagerCreateTask.vue'),
          meta: { requiresManage: true }
        },
        {
          path: 'manage/tasks/:id/stats',
          name: 'ManagerTaskStats',
          component: () => import('../views/student/ManagerTaskStats.vue'),
          meta: { requiresManage: true }
        },
        {
          path: 'manage/naming-templates',
          name: 'ManagerNamingTemplates',
          component: () => import('../views/admin/NamingTemplates.vue'),
          meta: { requiresManage: true }
        }
      ]
    },
    {
      path: '/admin',
      component: () => import('../layouts/AdminLayout.vue'),
      meta: { requiresAuth: true, role: 'admin' },
      children: [
        {
          path: '',
          redirect: '/admin/dashboard'
        },
        {
          path: 'dashboard',
          name: 'Dashboard',
          component: () => import('../views/admin/Dashboard.vue')
        },
        {
          path: 'tasks',
          name: 'TaskManage',
          component: () => import('../views/admin/TaskManage.vue')
        },
        {
          path: 'tasks/:id/statistics',
          name: 'TaskStatistics',
          component: () => import('../views/admin/TaskStatistics.vue')
        },
        {
          path: 'classes',
          name: 'ClassManage',
          component: () => import('../views/admin/ClassManage.vue')
        },
        {
          path: 'students',
          name: 'StudentManage',
          component: () => import('../views/admin/StudentManage.vue')
        },
        {
          path: 'email-templates',
          name: 'EmailTemplate',
          component: () => import('../views/admin/EmailTemplate.vue')
        },
        {
          path: 'settings',
          name: 'Settings',
          component: () => import('../views/admin/Settings.vue')
        },
        {
          path: 'custom-fields',
          name: 'CustomFields',
          component: () => import('../views/admin/CustomFields.vue')
        },
        {
          path: 'naming-templates',
          name: 'NamingTemplates',
          component: () => import('../views/admin/NamingTemplates.vue')
        }
      ]
    },
    {
      path: '/',
      redirect: '/login'
    }
  ]
})

router.beforeEach(async (to, from, next) => {
  const userStore = useUserStore()
  
  // 如果有 token 但没有 user 信息，先获取用户信息
  if (userStore.token && !userStore.user) {
    try {
      await userStore.fetchUser()
    } catch (error) {
      // token 无效，清除并跳转登录
      userStore.logout()
      if (to.meta.requiresAuth) {
        return next('/login')
      }
    }
  }
  
  if (to.meta.requiresAuth && !userStore.isLoggedIn) {
    next('/login')
  } else if (to.meta.requiresManage && !userStore.user?.can_manage) {
    // 需要管理权限但没有
    next('/student')
  } else if (to.meta.role && userStore.user?.role !== to.meta.role) {
    // Redirect to appropriate dashboard based on role
    if (userStore.user?.role === 'admin') {
      next('/admin')
    } else if (userStore.user?.role === 'student') {
      next('/student')
    } else {
      next('/login')
    }
  } else {
    next()
  }
})

export default router
