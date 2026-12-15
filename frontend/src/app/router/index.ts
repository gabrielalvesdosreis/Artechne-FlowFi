import { createRouter, createWebHistory } from 'vue-router'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'dashboards',
      component: () => import('@/modules/dashboards/views/DashboardsView.vue'),
    },
    {
      path: '/lancamentos',
      name: 'transactions',
      component: () => import('@/modules/finance/views/TransactionsView.vue'),
    },
    {
      path: '/contas',
      name: 'accounts',
      component: () => import('@/modules/finance/views/AccountsView.vue'),
    },
    {
      path: '/categorias',
      name: 'categories',
      component: () => import('@/modules/finance/views/CategoriesView.vue'),
    },
    {
      path: '/backups',
      name: 'backups',
      component: () => import('@/modules/backups/views/BackupsView.vue'),
    },
  ],
})
