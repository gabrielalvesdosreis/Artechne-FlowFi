import { createRouter, createWebHistory } from 'vue-router'

const SinglePageWorkspace = () => import('@/app/views/SinglePageWorkspace.vue')

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'workspace',
      component: SinglePageWorkspace,
      meta: { section: 'overview' },
    },
    {
      path: '/planejamento',
      name: 'planning',
      component: SinglePageWorkspace,
      meta: { section: 'planning' },
    },
    {
      path: '/cartoes',
      name: 'cards',
      component: SinglePageWorkspace,
      meta: { section: 'cards' },
    },
    {
      path: '/lancamentos',
      name: 'transactions',
      component: SinglePageWorkspace,
      meta: { section: 'transactions' },
    },
    {
      path: '/contas',
      name: 'accounts',
      component: SinglePageWorkspace,
      meta: { section: 'overview', drawer: 'accounts' },
    },
    {
      path: '/categorias',
      name: 'categories',
      component: SinglePageWorkspace,
      meta: { section: 'overview', drawer: 'categories' },
    },
    {
      path: '/backups',
      name: 'backups',
      component: SinglePageWorkspace,
      meta: { section: 'overview', drawer: 'backups' },
    },
  ],
})
