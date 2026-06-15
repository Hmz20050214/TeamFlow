<template>
  <div class="register-page">
    <div class="register-card">
      <div class="register-header">
        <h1>创建账号</h1>
        <p>加入 TeamFlow，开启高效协作</p>
      </div>
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" @keyup.enter="handleRegister">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" placeholder="请输入用户名" size="large" />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="form.email" placeholder="请输入邮箱" size="large" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="form.password" type="password" placeholder="至少6位字符" size="large" show-password />
        </el-form-item>
        <el-form-item label="确认密码" prop="confirm_password">
          <el-input v-model="form.confirm_password" type="password" placeholder="再次输入密码" size="large" show-password />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" size="large" :loading="loading" class="register-btn" @click="handleRegister">
            注册
          </el-button>
        </el-form-item>
      </el-form>
      <div class="register-footer">
        已有账号？<router-link to="/login">立即登录</router-link>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, type FormInstance } from "element-plus";
import { registerApi } from "@/api/auth";
import { useUserStore } from "@/stores/user";

const router = useRouter();
const userStore = useUserStore();
const formRef = ref<FormInstance>();
const loading = ref(false);

const form = reactive({
  username: "",
  email: "",
  password: "",
  confirm_password: "",
});

const validateConfirmPassword = (_rule: any, value: string, callback: any) => {
  if (value !== form.password) {
    callback(new Error("两次输入的密码不一致"));
  } else {
    callback();
  }
};

const rules = {
  username: [{ required: true, message: "请输入用户名", trigger: "blur" }],
  email: [
    { required: true, message: "请输入邮箱", trigger: "blur" },
    { type: "email", message: "邮箱格式不正确", trigger: "blur" },
  ],
  password: [
    { required: true, message: "请输入密码", trigger: "blur" },
    { min: 6, message: "密码至少6位", trigger: "blur" },
  ],
  confirm_password: [
    { required: true, message: "请再次输入密码", trigger: "blur" },
    { validator: validateConfirmPassword, trigger: "blur" },
  ],
};

async function handleRegister() {
  if (!formRef.value) return;
  try {
    await formRef.value.validate();
  } catch {
    ElMessage.warning("请正确填写所有注册信息");
    return;
  }
  loading.value = true;
  try {
    const res = await registerApi(form);
    userStore.setToken(res.data.access_token, res.data.refresh_token);
    userStore.setUserInfo(res.data.user);
    ElMessage.success("注册成功");
    router.push("/dashboard");
  } catch (err: any) {
    ElMessage.error(err?.message || "注册失败，请稍后重试");
  } finally {
    loading.value = false;
  }
}
</script>

<style lang="scss" scoped>
.register-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #f5f5f7;
}

.register-card {
  width: 420px;
  padding: 48px 40px;
  background: #ffffff;
  border-radius: 18px;
  border: 1px solid #e0e0e0;

  .register-header {
    text-align: center;
    margin-bottom: 32px;

    h1 {
      font-size: 34px;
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

  .register-btn {
    width: 100%;
    border-radius: 9999px;
    height: 44px;
    font-size: 17px;
  }

  .register-footer {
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
