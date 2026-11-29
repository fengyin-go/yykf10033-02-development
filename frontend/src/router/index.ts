import { createRouter, createWebHistory } from 'vue-router'

import Overview from '@/views/Overview.vue'
import ReleaseBoardView from '@/views/ReleaseBoardView.vue'
import ReleaseIndexView from '@/views/ReleaseIndexView.vue'
import WorkbenchView from '@/views/WorkbenchView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'overview', component: Overview },
    { path: '/release', name: 'release-index', component: ReleaseIndexView },
    { path: '/release/:contractId', name: 'release-board', component: ReleaseBoardView, props: true },
    { path: '/:moduleKey', name: 'module', component: WorkbenchView, props: true },
  ],
})

export default router
