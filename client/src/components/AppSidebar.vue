<template>
  <a class="skip-link" href="#main-content" @click="skipToMain">{{ t('nav.skipToContent') }}</a>

  <div class="mobile-bar">
    <button
      ref="menuButton"
      type="button"
      class="menu-button"
      aria-controls="app-sidebar"
      :aria-expanded="open ? 'true' : 'false'"
      :aria-label="t('nav.menu')"
      @click="openDrawer"
    >
      <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
        <path d="M3 5H17M3 10H17M3 15H17" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" />
      </svg>
    </button>
    <span class="mobile-title">{{ t('nav.companyName') }}</span>
  </div>

  <div class="backdrop" :class="{ visible: open }" aria-hidden="true" @click="closeDrawer"></div>

  <aside id="app-sidebar" class="sidebar" :class="{ open }">
    <div class="sidebar-header">
      <div class="logo">
        <span class="logo-name">{{ t('nav.companyName') }}</span>
        <span class="logo-subtitle">{{ t('nav.subtitle') }}</span>
      </div>
      <button
        ref="closeButton"
        type="button"
        class="close-button"
        :aria-label="t('nav.closeMenu')"
        @click="closeDrawer"
      >
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
          <path d="M5 5L15 15M15 5L5 15" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" />
        </svg>
      </button>
    </div>

    <nav class="sidebar-nav" :aria-label="t('nav.primary')">
      <div v-for="group in groups" :key="group.id" class="nav-group">
        <h2 :id="`nav-group-${group.id}`" class="nav-group-title">{{ t(group.labelKey) }}</h2>
        <ul class="nav-list" :aria-labelledby="`nav-group-${group.id}`">
          <li v-for="item in group.items" :key="item.to">
            <router-link :to="item.to" class="nav-link" @click="closeDrawer">
              <svg class="nav-icon" width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
                <path
                  v-for="d in item.paths"
                  :key="d"
                  :d="d"
                  stroke="currentColor"
                  stroke-width="1.75"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                />
              </svg>
              <span>{{ t(item.labelKey) }}</span>
            </router-link>
          </li>
        </ul>
      </div>
    </nav>

    <div class="sidebar-footer">
      <LanguageSwitcher />
      <ProfileMenu
        @show-profile-details="emit('show-profile-details')"
        @show-tasks="emit('show-tasks')"
      />
    </div>
  </aside>
</template>

<script setup>
import { ref, watch, nextTick, onBeforeUnmount } from 'vue'
import { useI18n } from '../composables/useI18n'
import LanguageSwitcher from './LanguageSwitcher.vue'
import ProfileMenu from './ProfileMenu.vue'

const emit = defineEmits(['show-profile-details', 'show-tasks'])
const { t } = useI18n()

const open = ref(false)
const menuButton = ref(null)
const closeButton = ref(null)

const groups = [
  {
    id: 'operations',
    labelKey: 'nav.groupOperations',
    items: [
      { to: '/', labelKey: 'nav.overview', paths: ['M3 3H9V9H3V3Z', 'M11 3H17V9H11V3Z', 'M3 11H9V17H3V11Z', 'M11 11H17V17H11V11Z'] },
      { to: '/inventory', labelKey: 'nav.inventory', paths: ['M3 6.5L10 3L17 6.5L10 10L3 6.5Z', 'M3 6.5V13.5L10 17V10', 'M17 6.5V13.5L10 17'] },
      { to: '/orders', labelKey: 'nav.orders', paths: ['M5 3H15V17H5V3Z', 'M8 7H12', 'M8 10H12', 'M8 13H10'] },
      { to: '/restocking', labelKey: 'nav.restocking', paths: ['M16 10A6 6 0 1 1 13.5 5.1', 'M16 3V6H13'] }
    ]
  },
  {
    id: 'insights',
    labelKey: 'nav.groupInsights',
    items: [
      { to: '/demand', labelKey: 'nav.demandForecast', paths: ['M3 16L8 10L11 13L17 5', 'M13 5H17V9'] },
      { to: '/spending', labelKey: 'nav.finance', paths: ['M3 6H17V16H3V6Z', 'M3 9H17', 'M6 13H9'] },
      { to: '/reports', labelKey: 'nav.reports', paths: ['M4 17V10', 'M10 17V4', 'M16 17V8'] }
    ]
  }
]

const openDrawer = async () => {
  open.value = true
  await nextTick()
  closeButton.value?.focus()
}

const closeDrawer = () => {
  open.value = false
}

const onKeydown = (event) => {
  if (event.key === 'Escape' && open.value) {
    closeDrawer()
    menuButton.value?.focus()
  }
}

watch(open, (isOpen) => {
  if (isOpen) document.addEventListener('keydown', onKeydown)
  else document.removeEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => document.removeEventListener('keydown', onKeydown))

// The main element is not natively focusable: focus it so the next Tab continues inside the content.
const skipToMain = (event) => {
  const main = document.getElementById('main-content')
  if (!main) return
  event.preventDefault()
  main.focus()
  main.scrollIntoView()
}
</script>

<style scoped>
.skip-link {
  position: fixed;
  top: var(--space-2);
  left: var(--space-2);
  z-index: 300;
  padding: var(--space-2) var(--space-4);
  background: var(--color-surface);
  color: var(--color-primary);
  border: 1px solid var(--color-primary);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  font-weight: 600;
  text-decoration: none;
  transform: translateY(-200%);
}

.skip-link:focus {
  transform: translateY(0);
}

.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  z-index: 200;
}

.sidebar-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-2);
  padding: var(--space-6) var(--space-4) var(--space-4);
}

.logo {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  min-width: 0;
}

.logo-name {
  font-size: var(--text-lg);
  font-weight: 700;
  line-height: 1.25;
  letter-spacing: -0.025em;
  color: var(--color-text-strong);
}

.logo-subtitle {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
}

.sidebar-nav {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 0 var(--space-3) var(--space-4);
}

.nav-group + .nav-group {
  margin-top: var(--space-6);
}

.nav-group-title {
  padding: 0 var(--space-3);
  margin-bottom: var(--space-2);
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--color-text-muted);
}

.nav-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.nav-link {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  color: var(--color-text-secondary);
  font-size: var(--text-sm);
  font-weight: 500;
  text-decoration: none;
  transition: background-color 150ms ease, color 150ms ease;
}

.nav-icon {
  flex-shrink: 0;
}

.nav-link:hover {
  background: var(--color-surface-hover);
  color: var(--color-text-strong);
}

.nav-link.router-link-exact-active {
  background: var(--color-primary-soft);
  color: var(--color-primary);
  font-weight: 600;
}

.nav-link.router-link-exact-active::before {
  content: '';
  position: absolute;
  left: 0;
  top: var(--space-2);
  bottom: var(--space-2);
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--color-primary);
}

.nav-link:focus-visible,
.menu-button:focus-visible,
.close-button:focus-visible,
.skip-link:focus-visible {
  outline: 2px solid var(--color-focus);
  outline-offset: 2px;
}

.sidebar-footer {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-4);
  border-top: 1px solid var(--color-border);
}

/* Dropdowns of the shared components open upward and stay inside the sidebar width. */
.sidebar-footer :deep(.language-button),
.sidebar-footer :deep(.profile-button) {
  width: 100%;
}

.sidebar-footer :deep(.language-label),
.sidebar-footer :deep(.profile-name) {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-align: left;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sidebar-footer :deep(.dropdown-menu) {
  top: auto;
  bottom: calc(100% + var(--space-2));
  left: 0;
  right: 0;
  min-width: 0;
}

/* Chevron points up when closed since the menu opens upward. */
.sidebar-footer :deep(.chevron) {
  transform: rotate(180deg);
}

.sidebar-footer :deep(.chevron-open) {
  transform: none;
}

.close-button,
.menu-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  flex-shrink: 0;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  color: var(--color-text-secondary);
  cursor: pointer;
}

.close-button:hover,
.menu-button:hover {
  background: var(--color-surface-hover);
}

.close-button,
.mobile-bar,
.backdrop {
  display: none;
}

@media (max-width: 767px) {
  .mobile-bar {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    padding: var(--space-3) var(--space-4);
    background: var(--color-surface);
    border-bottom: 1px solid var(--color-border);
  }

  .mobile-title {
    font-size: var(--text-md);
    font-weight: 700;
    color: var(--color-text-strong);
  }

  .close-button {
    display: inline-flex;
  }

  .sidebar {
    position: fixed;
    top: 0;
    left: 0;
    bottom: 0;
    width: min(var(--sidebar-width), 85vw);
    height: auto;
    box-shadow: var(--shadow-md);
    transform: translateX(-100%);
    visibility: hidden;
    transition: transform var(--drawer-duration) ease, visibility 0s linear var(--drawer-duration);
  }

  .sidebar.open {
    transform: translateX(0);
    visibility: visible;
    transition: transform var(--drawer-duration) ease;
  }

  .backdrop {
    display: block;
    position: fixed;
    inset: 0;
    z-index: 150;
    background: rgba(15, 23, 42, 0.5);
    opacity: 0;
    pointer-events: none;
    transition: opacity var(--drawer-duration) ease;
  }

  .backdrop.visible {
    opacity: 1;
    pointer-events: auto;
  }
}

@media (prefers-reduced-motion: reduce) {
  .sidebar,
  .sidebar.open,
  .backdrop,
  .nav-link {
    transition: none;
  }
}
</style>
