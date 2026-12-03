import js from '@eslint/js'
import pluginVue from 'eslint-plugin-vue'
import globals from 'globals'

export default [
  {
    name: 'tomato/ignores',
    ignores: [
      'dist/**',
      'node_modules/**',
      'coverage/**',
    ],
  },

  js.configs.recommended,

  // vue3-essential：只包含「会报错或行为不符合预期」的规则，
  // 不含排版类（那部分交给 Prettier / stylelint）。
  ...pluginVue.configs['flat/essential'],

  {
    name: 'tomato/browser',
    languageOptions: {
      ecmaVersion: 2023,
      sourceType: 'module',
      globals: {
        ...globals.browser,
      },
    },
  },

  {
    name: 'tomato/rules',
    rules: {
      // ---- 真问题：开成 error ----
      'no-unused-vars': ['error', {
        args: 'after-used',
        argsIgnorePattern: '^_',
        varsIgnorePattern: '^_',
        caughtErrors: 'none',
      }],
      'no-undef': 'error',
      'no-dupe-keys': 'error',
      'no-unreachable': 'error',
      'no-constant-condition': ['error', { checkLoops: false }],
      'no-self-compare': 'error',
      'no-template-curly-in-string': 'error',
      'no-unsafe-optional-chaining': 'error',
      'require-atomic-updates': 'off',
      'eqeqeq': ['warn', 'smart'],

      // ---- Vue 专项：开成 error ----
      // 模板里用了未定义的变量（最容易在重构后出现）
      'vue/no-undef-components': 'off',        // 本项目用全局注册的 el-* 组件
      'vue/no-unused-components': 'warn',
      'vue/no-unused-vars': ['warn', { ignorePattern: '^_' }],
      'vue/multi-word-component-names': 'off', // 页面组件用单词命名
      'vue/no-mutating-props': 'error',
      'vue/no-side-effects-in-computed-properties': 'error',
      'vue/require-v-for-key': 'error',
      'vue/no-use-v-if-with-v-for': 'warn',
      'vue/no-duplicate-attributes': 'error',
      'vue/no-reserved-component-names': 'off',
      'vue/component-name-in-template-casing': 'off',
      'vue/attributes-order': 'off',
      'vue/max-attributes-per-line': 'off',
      'vue/html-self-closing': 'off',
      'vue/singleline-html-element-content-newline': 'off',
      'vue/html-indent': 'off',
      'vue/html-closing-bracket-newline': 'off',
    },
  },

  {
    name: 'tomato/config-files',
    files: ['*.config.js', 'vite.config.js'],
    languageOptions: {
      globals: { ...globals.node },
    },
  },
]
