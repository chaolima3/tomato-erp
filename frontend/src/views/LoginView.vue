<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus/es/components/message/index'
import { useAuthStore } from '../stores/auth'
import { setLocale } from '../i18n'

const { t } = useI18n()
const auth = useAuthStore()
const router = useRouter()
const loading = ref(false)
const remembered = localStorage.getItem('tomato_username') || ''
const remember = ref(!!remembered)
const form = ref({ username: remembered, password: '' })

async function submit() {
  if (loading.value) return   // Enter 键与表单 submit 会同时触发，导致失败计数算两次
  if (!form.value.username || !form.value.password) {
    ElMessage.warning(t('login.fillBoth'))
    return
  }
  loading.value = true
  try {
    await auth.login(form.value.username, form.value.password)
    if (remember.value) localStorage.setItem('tomato_username', form.value.username)
    else localStorage.removeItem('tomato_username')
    router.push(auth.isAdmin ? '/dashboard' : '/myday')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('login.loginFailed'))
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-page">
    <div class="orb orb-a"></div>
    <div class="orb orb-b"></div>
    <div class="orb orb-c"></div>
    <span class="float-tomato t1">🍅</span>
    <span class="float-tomato t2">🌿</span>
    <span class="float-tomato t3">🍅</span>

    <div class="login-shell">
      <section class="hero">
        <div class="brand">
          <span class="brand-mark">🍅</span>
          <div>
            <div class="brand-name">{{ $t('login.brand') }}</div>
            <div class="brand-sub">{{ $t('login.brandSub') }}</div>
          </div>
        </div>

        <h1>{{ $t('login.heroTitle1') }}<br /><em>{{ $t('login.heroTitle2') }}</em></h1>
        <p class="hero-sub">
          {{ $t('login.heroSub') }}
        </p>

        <ul class="feature-list">
          <li><span class="fi">📒</span> {{ $t('login.feature1') }}</li>
          <li><span class="fi">✅</span> {{ $t('login.feature2') }}</li>
          <li><span class="fi">🌡️</span> {{ $t('login.feature3') }}</li>
          <li><span class="fi">🐛</span> {{ $t('login.feature4') }}</li>
          <li><span class="fi">📈</span> {{ $t('login.feature5') }}</li>
        </ul>

        <div class="hero-foot">
          <span class="pill">{{ $t('login.pill1') }}</span>
          <span class="pill">{{ $t('login.pill2') }}</span>
          <span class="pill">{{ $t('login.pill3') }}</span>
        </div>
      </section>

      <section class="login-card">
        <div class="mobile-brand">🍅</div>
        <div class="card-head" style="display:flex;align-items:center;justify-content:space-between;gap:10px">
          <div>
            <h2>{{ $t('login.welcome') }}</h2>
            <p>{{ $t('login.welcomeSub') }}</p>
          </div>
          <el-select :model-value="$i18n.locale" size="small" style="width: 96px" aria-label="Language" @change="setLocale">
            <el-option value="zh" :label="$t('app.langZh')" />
            <el-option value="en" label="English" />
          </el-select>
        </div>

        <el-form class="login-form" @submit.prevent="submit">
          <el-form-item>
            <el-input v-model="form.username" size="large" :placeholder="$t('login.username')" autocomplete="username">
              <template #prefix>
                <svg viewBox="0 0 24 24" class="input-icon" aria-hidden="true">
                  <path d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm0 2c-4.42 0-8 2.24-8 5v1h16v-1c0-2.76-3.58-5-8-5Z" />
                </svg>
              </template>
            </el-input>
          </el-form-item>

          <el-form-item>
            <el-input v-model="form.password" type="password" show-password size="large" :placeholder="$t('login.password')"
                      autocomplete="current-password" @keyup.enter="submit">
              <template #prefix>
                <svg viewBox="0 0 24 24" class="input-icon" aria-hidden="true">
                  <path d="M17 9V7a5 5 0 0 0-10 0v2H5v12h14V9h-2Zm-8-2a3 3 0 0 1 6 0v2H9V7Zm4 9.73V18h-2v-1.27a2 2 0 1 1 2 0Z" />
                </svg>
              </template>
            </el-input>
          </el-form-item>

          <div class="remember-row">
            <el-checkbox v-model="remember">{{ $t('login.remember') }}</el-checkbox>
          </div>

          <el-button class="login-btn" type="primary" size="large" :loading="loading" native-type="submit">
            {{ loading ? $t('login.loggingIn') : $t('login.loginBtn') }}
          </el-button>
        </el-form>

        <div class="login-foot">
          {{ $t('login.foot') }}
        </div>
        <div class="security-note">
          <span>🔒</span> {{ $t('login.security') }}
        </div>
        <div class="setup-note">
          <strong>{{ $t('login.demoTitle') }}</strong> {{ $t('login.demoHint') }}
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.login-page {
  position: relative;
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px 24px;
  overflow: hidden;
  background:
    radial-gradient(1200px 700px at 8% 12%, #d7f0df 0%, transparent 58%),
    radial-gradient(900px 600px at 92% 88%, #e8f5e0 0%, transparent 60%),
    linear-gradient(145deg, #eef7ea 0%, #f8fbf5 48%, #eaf4e6 100%);
}

.orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(8px);
  pointer-events: none;
}
.orb-a { width: 420px; height: 420px; left: -120px; top: -120px; background: rgba(22, 163, 74, .12); }
.orb-b { width: 360px; height: 360px; right: -100px; bottom: -110px; background: rgba(217, 119, 6, .10); }
.orb-c { width: 220px; height: 220px; right: 24%; top: 8%; background: rgba(134, 239, 172, .18); }

.float-tomato {
  position: absolute;
  font-size: 34px;
  opacity: .55;
  filter: drop-shadow(0 10px 14px rgba(20, 83, 45, .12));
  animation: float 7s ease-in-out infinite;
  pointer-events: none;
}
.t1 { left: 9%; bottom: 16%; }
.t2 { right: 10%; top: 14%; font-size: 28px; animation-delay: -2s; }
.t3 { left: 42%; top: 7%; font-size: 22px; opacity: .35; animation-delay: -4s; }
@keyframes float {
  0%, 100% { transform: translateY(0) rotate(-3deg); }
  50% { transform: translateY(-14px) rotate(3deg); }
}

.login-shell {
  position: relative;
  z-index: 1;
  width: min(1080px, 100%);
  display: grid;
  grid-template-columns: 1.15fr .85fr;
  gap: 56px;
  align-items: center;
}

.hero { color: #17351f; padding-left: 8px; }
.brand { display: flex; align-items: center; gap: 12px; margin-bottom: 34px; }
.brand-mark {
  width: 52px; height: 52px; border-radius: 16px;
  display: grid; place-items: center; font-size: 28px;
  background: rgba(255, 255, 255, .78);
  border: 1px solid rgba(22, 163, 74, .18);
  box-shadow: 0 12px 28px rgba(22, 101, 52, .10);
}
.brand-name { font-size: 18px; font-weight: 800; letter-spacing: .5px; }
.brand-sub { font-size: 12px; color: #5b7a62; letter-spacing: 2px; margin-top: 2px; }

.hero h1 {
  font-size: clamp(32px, 4vw, 48px);
  line-height: 1.18;
  letter-spacing: -1px;
  font-weight: 800;
  margin: 0 0 18px;
}
.hero h1 em { font-style: normal; color: #15803d; position: relative; }
.hero h1 em::after {
  content: ''; position: absolute; left: 0; right: 0; bottom: 3px; height: 10px;
  background: rgba(134, 239, 172, .40); border-radius: 6px; z-index: -1;
}
.hero-sub { font-size: 15px; line-height: 1.8; color: #4b6a53; max-width: 460px; margin-bottom: 26px; }

.feature-list { list-style: none; padding: 0; margin: 0 0 30px; display: grid; gap: 10px; }
.feature-list li {
  display: flex; align-items: center; gap: 10px;
  font-size: 14px; color: #31543a;
  background: rgba(255, 255, 255, .52);
  border: 1px solid rgba(22, 163, 74, .10);
  border-radius: 12px;
  padding: 9px 13px;
  backdrop-filter: blur(6px);
}
.feature-list .fi { font-size: 16px; width: 20px; text-align: center; }

.hero-foot { display: flex; gap: 8px; flex-wrap: wrap; }
.pill {
  font-size: 11px; color: #3f6b4c;
  background: rgba(255, 255, 255, .62);
  border: 1px solid rgba(22, 163, 74, .14);
  border-radius: 999px; padding: 5px 11px;
}

.login-card {
  width: 100%;
  max-width: 420px;
  justify-self: end;
  background: rgba(255, 255, 255, .86);
  border: 1px solid rgba(255, 255, 255, .75);
  border-radius: 26px;
  padding: 38px 34px 30px;
  box-shadow:
    0 30px 70px rgba(22, 101, 52, .13),
    0 2px 8px rgba(22, 101, 52, .05);
  backdrop-filter: blur(18px);
}
.mobile-brand { display: none; }
.card-head h2 { font-size: 26px; font-weight: 800; letter-spacing: -.5px; margin: 0 0 6px; }
.card-head p { font-size: 13px; color: #6b7f70; margin: 0 0 26px; }

.login-form :deep(.el-form-item) { margin-bottom: 16px; }
.login-form :deep(.el-input__wrapper) {
  height: 50px;
  border-radius: 13px;
  background: #f6faf5;
  box-shadow: inset 0 0 0 1px #e1ebe0;
  padding: 0 14px;
  transition: box-shadow .2s, background .2s;
}
.login-form :deep(.el-input__wrapper:hover) { box-shadow: inset 0 0 0 1px #b8d8bd; }
.login-form :deep(.el-input__wrapper.is-focus) {
  background: #fff;
  box-shadow: inset 0 0 0 1.5px #16a34a, 0 0 0 4px rgba(22, 163, 74, .10);
}
.login-form :deep(.el-input__inner) { font-size: 15px; color: #17351f; }
.input-icon { width: 18px; height: 18px; fill: #8aa392; flex-shrink: 0; }

.login-btn {
  width: 100%;
  height: 50px;
  margin-top: 6px;
  border: none;
  border-radius: 13px;
  font-size: 16px;
  font-weight: 700;
  letter-spacing: 2px;
  background: linear-gradient(135deg, #16a34a 0%, #15803d 100%);
  box-shadow: 0 12px 24px rgba(21, 128, 61, .22);
}
.login-btn:hover { background: linear-gradient(135deg, #17ad50 0%, #166f38 100%); }
.remember-row { margin: -2px 0 12px; }

.login-foot { margin-top: 18px; text-align: center; font-size: 12px; color: #7b8f80; line-height: 1.6; }
.security-note {
  margin-top: 14px; padding: 9px 12px;
  display: flex; align-items: center; justify-content: center; gap: 6px;
  font-size: 11px; color: #5d7a64;
  background: #f2f8f0; border-radius: 10px;
}
.setup-note {
  margin-top: 10px; text-align: center; font-size: 11px; color: #9bac9f; line-height: 1.6;
}
.setup-note code {
  font-family: inherit; background: #eef5ec; color: #55705c;
  border-radius: 4px; padding: 1px 5px;
}

@media (max-width: 900px) {
  .login-shell { grid-template-columns: 1fr; gap: 22px; max-width: 440px; }
  .hero { display: none; }
  .mobile-brand {
    display: grid; place-items: center;
    width: 58px; height: 58px; border-radius: 18px; margin: 0 auto 16px;
    font-size: 32px; background: #f0f8ed;
    border: 1px solid rgba(22, 163, 74, .14);
  }
  .login-card { justify-self: center; padding: 32px 24px 26px; }
  .card-head { text-align: center; }
  .card-head p { margin-bottom: 22px; }
}
@media (max-width: 480px) {
  .login-page { padding: 18px 14px; }
  .login-card { border-radius: 22px; padding: 28px 18px 22px; }
}
@media (prefers-reduced-motion: reduce) {
  .float-tomato { animation: none; }
}
</style>
