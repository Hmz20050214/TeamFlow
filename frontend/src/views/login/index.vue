<template>
  <div class="login-page">
    <div class="login-card">
      <div class="login-header">
        <h1>TeamFlow</h1>
        <p>智能团队任务协作平台</p>
      </div>
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" @keyup.enter="handleLogin">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" placeholder="请输入用户名" size="large" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="form.password" type="password" placeholder="请输入密码" size="large" show-password />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" size="large" :loading="loading" class="login-btn" @click="handleLogin">
            登录
          </el-button>
        </el-form-item>
      </el-form>
      <div class="login-footer">
        还没有账号？<router-link to="/register">立即注册</router-link>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, type FormInstance } from "element-plus";
import { loginApi } from "@/api/auth";
import { useUserStore } from "@/stores/user";

const router = useRouter();
const userStore = useUserStore();
const formRef = ref<FormInstance>();
const loading = ref(false);

const form = reactive({
  username: "",
  password: "",
});

const rules = {
  username: [{ required: true, message: "请输入用户名", trigger: "blur" }],
  password: [{ required: true, message: "请输入密码", trigger: "blur" }],
};

async function handleLogin() {
  if (!formRef.value) return;
  try {
    await formRef.value.validate();
  } catch {
    ElMessage.warning("请填写完整的登录信息");
    return;
  }
  loading.value = true;
  try {
    const res = await loginApi(form);
    userStore.setToken(res.data.access_token, res.data.refresh_token);
    userStore.setUserInfo(res.data.user);
    ElMessage.success("登录成功");
    router.push("/dashboard");
  } catch (err: any) {
    ElMessage.error(err?.message || "登录失败，请检查用户名和密码");
  } finally {
    loading.value = false;
  }
}
</script>

<style lang="scss" scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #f5f5f7;
}

.login-card {
  width: 400px;
  padding: 48px 40px;
  background: #ffffff;
  border-radius: 18px;
  border: 1px solid #e0e0e0;

  .login-header {
    text-align: center;
    margin-bottom: 32px;

    h1 {
      font-size: 40px;
      font-weight: 600;
      color: #1d1d1f;
      letter-spacing: -0.28px;
    }

    p {
      font-size: 17px;
      color: #7a7a7a;
      margin-top: 8px;
    }
  }

  .login-btn {
    width: 100%;
    border-radius: 9999px;
    height: 44px;
    font-size: 17px;
  }

  .login-footer {
    text-align: center;
    font-size: 14px;
    color: #7a7a7a;

    a {
      color: #0066cc;
      text-decoration: none;
    }
  }
}
</style>
