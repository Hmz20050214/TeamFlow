/**
 * TeamFlow 前端入口
 * Element Plus 通过 unplugin-vue-components 按需加载，
 * 此处不全局导入，大幅减小首屏体积
 */
import { createApp } from "vue";
import { createPinia } from "pinia";
import "./assets/styles/global.scss";

import App from "./App.vue";
import router from "./router";

const app = createApp(App);

app.use(createPinia());
app.use(router);

app.mount("#app");
