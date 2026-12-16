const THEME_STORAGE_KEY = 'dyagent-color-theme';
const SYSTEM_DARK_MODE = '(prefers-color-scheme: dark)';
const THEME_ICONS = {
  light: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42"/>',
  dark: '<path d="M21 13.2A9.2 9.2 0 0 1 10.8 3 9.2 9.2 0 1 0 21 13.2Z"/>',
};

function readThemePreference() {
  try {
    const value = localStorage.getItem(THEME_STORAGE_KEY);
    return value === 'light' || value === 'dark' ? value : null;
  } catch {
    return null;
  }
}

function saveThemePreference(theme) {
  try {
    localStorage.setItem(THEME_STORAGE_KEY, theme);
  } catch {
    // 瀏覽器不允許儲存時，仍保留本頁的切換功能。
  }
}

function renderThemeToggle(button, theme) {
  const nextTheme = theme === 'dark' ? 'light' : 'dark';
  const label = nextTheme === 'dark' ? '切換為暗色模式' : '切換為亮色模式';
  button.setAttribute('aria-label', label);
  button.title = label;
  button.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">${THEME_ICONS[nextTheme]}</svg>`;
}

function mountThemeToggle(onToggle) {
  const navbar = document.querySelector('.navbar, .topbar-actions');
  if (!navbar) return null;
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'theme-toggle';
  button.addEventListener('click', onToggle);
  navbar.append(button);
  return button;
}

export function initializeTheme() {
  // 目的：套用手動偏好或跟隨裝置設定，並同步導覽列的切換按鈕。
  // 為什麼：偏好屬於瀏覽器，不依賴登入狀態或頁面資料是否載入。
  const systemTheme = window.matchMedia(SYSTEM_DARK_MODE);
  let preference = readThemePreference();
  let button = null;
  const currentTheme = () => preference ?? (systemTheme.matches ? 'dark' : 'light');
  const applyTheme = () => {
    document.documentElement.dataset.theme = preference ?? 'system';
    if (button) renderThemeToggle(button, currentTheme());
  };
  applyTheme();
  const mount = () => {
    button = mountThemeToggle(() => {
      preference = currentTheme() === 'dark' ? 'light' : 'dark';
      saveThemePreference(preference);
      applyTheme();
    });
    applyTheme();
  };
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mount, { once: true });
  } else {
    mount();
  }
  systemTheme.addEventListener('change', applyTheme);
  window.addEventListener('storage', (event) => {
    if (event.key !== THEME_STORAGE_KEY && event.key !== null) return;
    preference = readThemePreference();
    applyTheme();
  });
}
