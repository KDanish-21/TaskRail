import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', redirect: { name: 'MyItems' } },
  { path: '/my', name: 'MyItems', component: () => import('@/pages/MyItems.vue') },
  {
    path: '/board/:project',
    name: 'Board',
    component: () => import('@/pages/Board.vue'),
    props: true,
  },
]

export default createRouter({
  // The app is mounted at /taskrail by website_route_rules, so every route is
  // relative to it.
  history: createWebHistory('/taskrail'),
  routes,
})
