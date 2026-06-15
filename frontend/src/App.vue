<template>
  <router-view />
</template>

<script setup lang="ts">
// 根组件，由路由控制页面切换
</script>

<style>
/* 全局重置，Apple 风格以 SF Pro 字体栈为基础 */
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html, body, #app {
  height: 100%;
  font-family: "SF Pro Text", "SF Pro Display", system-ui, -apple-system,
    BlinkMacSystemFont, "Segoe UI", Roboto, "Inter", sans-serif;
  font-size: 17px;
  color: #1d1d1f;
  background-color: #f5f5f7;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}
</style>
