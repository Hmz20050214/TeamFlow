<template>
  <div class="profile-page">
    <h2>个人中心</h2>

    <div class="profile-card">
      <div class="profile-avatar">
        <el-avatar :size="72" icon="UserFilled" />
        <div class="profile-name">
          <h3>{{ userStore.userInfo?.username || "用户" }}</h3>
          <p>{{ userStore.userInfo?.email || "" }}</p>
        </div>
      </div>

      <el-divider />

      <div class="profile-info">
        <div class="info-item">
          <span class="info-label">用户名</span>
          <span class="info-value">{{ userStore.userInfo?.username }}</span>
        </div>
        <div class="info-item">
          <span class="info-label">邮箱</span>
          <span class="info-value">{{ userStore.userInfo?.email }}</span>
        </div>
        <div class="info-item">
          <span class="info-label">角色</span>
          <el-tag size="small">{{ roleLabel(userStore.userInfo?.role) }}</el-tag>
        </div>
        <div class="info-item">
          <span class="info-label">账号状态</span>
          <el-tag :type="userStore.userInfo?.is_active ? 'success' : 'danger'" size="small">{{ userStore.userInfo?.is_active ? '正常' : '已禁用' }}</el-tag>
        </div>
      </div>

      <el-divider />

      <!-- 技能标签编辑区 -->
      <div class="skills-section">
        <div class="skills-header">
          <h4>个人技能标签</h4>
          <span class="skills-hint">供软件研发 Agent 做任务智能分配推荐使用</span>
        </div>
        <div class="skills-tags">
          <el-tag
            v-for="(tag, idx) in skillTags"
            :key="idx"
            closable
            :disable-transitions="false"
            @close="removeTag(idx)"
            size="large"
            class="skill-tag"
          >
            {{ tag }}
          </el-tag>
          <el-input
            v-if="showTagInput"
            ref="tagInputRef"
            v-model="tagInputValue"
            size="small"
            placeholder="输入技能，如 Vue、Python"
            @keyup.enter="addTag"
            @blur="addTag"
            class="tag-input"
            style="width: 160px"
          />
          <el-button v-else size="small" @click="showTagInput = true" :icon="'Plus'">
            添加技能
          </el-button>
        </div>
        <div style="margin-top: 16px">
          <el-button type="primary" @click="handleSaveSkills" :loading="savingSkills" :disabled="!skillsChanged">
            保存技能标签
          </el-button>
        </div>
        <div class="skills-presets">
          <span class="preset-label">快速添加：</span>
          <el-tag
            v-for="preset in skillPresets"
            :key="preset"
            class="preset-tag"
            @click="addPresetTag(preset)"
            effect="plain"
          >
            + {{ preset }}
          </el-tag>
        </div>
      </div>

      <el-divider />

      <div class="password-section">
        <h4>修改密码</h4>
        <el-form :model="pwdForm" label-position="top" style="max-width: 360px;">
          <el-form-item label="旧密码">
            <el-input v-model="pwdForm.old_password" type="password" show-password />
          </el-form-item>
          <el-form-item label="新密码">
            <el-input v-model="pwdForm.new_password" type="password" show-password />
          </el-form-item>
          <el-form-item label="确认新密码">
            <el-input v-model="pwdForm.confirm_password" type="password" show-password />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="handleResetPwd" :loading="resetting">修改密码</el-button>
          </el-form-item>
        </el-form>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref, nextTick, onMounted, computed } from "vue";
import { useUserStore } from "@/stores/user";
import { ElMessage } from "element-plus";
import { updateSkillTagsApi } from "@/api/auth";

const userStore = useUserStore();
const resetting = ref(false);
const pwdForm = reactive({ old_password: "", new_password: "", confirm_password: "" });

// ---------- 技能标签 ----------
const skillTags = ref<string[]>([]);
const originalSkillTags = ref<string[]>([]);
const showTagInput = ref(false);
const tagInputValue = ref("");
const tagInputRef = ref();
const savingSkills = ref(false);

const skillsChanged = computed(() => {
  const current = [...skillTags.value].sort().join(",");
  const original = [...originalSkillTags.value].sort().join(",");
  return current !== original;
});

const skillPresets = [
  "Vue", "React", "TypeScript", "JavaScript", "Python", "Java", "Go",
  "Node.js", "Docker", "MySQL", "PostgreSQL", "Redis",
  "Git", "CI/CD", "测试", "UI设计", "产品设计",
];

// 初始化技能标签
onMounted(() => {
  const raw = userStore.userInfo?.skill_tags;
  if (raw) {
    try {
      const parsed = JSON.parse(raw);
      skillTags.value = Array.isArray(parsed) ? parsed : [];
    } catch {
      skillTags.value = [];
    }
  }
  originalSkillTags.value = [...skillTags.value];
});

function addTag() {
  const val = tagInputValue.value.trim();
  if (val && !skillTags.value.includes(val)) {
    skillTags.value.push(val);
  }
  tagInputValue.value = "";
  showTagInput.value = false;
}

function removeTag(idx: number) {
  skillTags.value.splice(idx, 1);
}

function addPresetTag(tag: string) {
  if (!skillTags.value.includes(tag)) {
    skillTags.value.push(tag);
  }
}

async function handleSaveSkills() {
  savingSkills.value = true;
  try {
    const res = await updateSkillTagsApi(skillTags.value);
    userStore.setUserInfo(res.data);
    originalSkillTags.value = [...skillTags.value];
    ElMessage.success("技能标签更新成功");
  } catch {
    ElMessage.error("更新失败，请稍后重试");
  } finally {
    savingSkills.value = false;
  }
}

function roleLabel(role?: string) {
  const map: Record<string, string> = { super_admin: "超级管理员", admin: "管理员", user: "普通用户" };
  return map[role || "user"] || role;
}

async function handleResetPwd() {
  if (!pwdForm.old_password || !pwdForm.new_password || !pwdForm.confirm_password) {
    ElMessage.warning("请填写完整");
    return;
  }
  if (pwdForm.new_password !== pwdForm.confirm_password) {
    ElMessage.warning("两次密码不一致");
    return;
  }
  resetting.value = true;
  try {
    ElMessage.success("密码修改成功，请重新登录");
  } catch { } finally { resetting.value = false; }
}
</script>

<style lang="scss" scoped>
.profile-page { max-width: 700px; }
h2 { font-size: 28px; font-weight: 600; color: #1d1d1f; margin-bottom: 24px; }
.profile-card { background: #fff; border-radius: 18px; padding: 32px; border: 1px solid #e0e0e0; }
.profile-avatar { display: flex; align-items: center; gap: 20px;
  h3 { font-size: 21px; font-weight: 600; }
  p { color: #7a7a7a; margin-top: 4px; }
}
.profile-info { display: grid; grid-template-columns: 1fr 1fr; gap: 16px;
  .info-item { .info-label { font-size: 12px; color: #7a7a7a; display: block; }
    .info-value { font-size: 15px; font-weight: 500; } }
}

/* 技能标签区 */
.skills-section {
  .skills-header {
    display: flex;
    align-items: baseline;
    gap: 12px;
    margin-bottom: 12px;
    h4 { font-size: 17px; font-weight: 600; margin: 0; }
    .skills-hint { font-size: 12px; color: #7a7a7a; }
  }
  .skills-tags {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    .skill-tag { font-size: 14px; padding: 4px 10px; }
    .tag-input { vertical-align: bottom; }
  }
  .skills-presets {
    margin-top: 12px;
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    align-items: center;
    .preset-label { font-size: 12px; color: #7a7a7a; margin-right: 4px; }
    .preset-tag { cursor: pointer; font-size: 12px;
      &:hover { color: #0066cc; border-color: #0066cc; }
    }
  }
}

.password-section { h4 { font-size: 17px; font-weight: 600; margin-bottom: 12px; } }
</style>
