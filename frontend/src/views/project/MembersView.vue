<template>
  <div class="members-page">
    <div class="page-header">
      <h2>成员管理</h2>
      <el-button type="primary" @click="showInvite = true"><el-icon><Plus /></el-icon> 邀请成员</el-button>
    </div>

    <el-table :data="members" v-loading="loading" stripe>
      <el-table-column label="用户" min-width="200">
        <template #default="{ row }">
          <div class="member-cell">
            <el-avatar :size="32" icon="UserFilled" />
            <div>
              <div class="member-name">{{ row.username }}</div>
              <div class="member-email">{{ row.email }}</div>
            </div>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="角色" width="150">
        <template #default="{ row }">
          <el-select :model-value="(row as any).role" @change="(val: any) => handleRoleChange({...(row as any), role: val})" size="small">
            <el-option label="管理员" value="admin" />
            <el-option label="成员" value="member" />
            <el-option label="访客" value="guest" />
          </el-select>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="100">
        <template #default="{ row }">
          <el-button link type="danger" @click="handleRemove(row as MemberInfo)">移除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 邀请成员弹窗 -->
    <el-dialog v-model="showInvite" title="邀请成员" width="400px">
      <el-form :model="inviteForm" label-position="top">
        <el-form-item label="用户 ID" required>
          <el-input-number v-model="inviteForm.user_id" :min="1" placeholder="输入用户ID" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="角色">
          <el-radio-group v-model="inviteForm.role">
            <el-radio-button value="admin">管理员</el-radio-button>
            <el-radio-button value="member">成员</el-radio-button>
            <el-radio-button value="guest">访客</el-radio-button>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showInvite = false">取消</el-button>
        <el-button type="primary" @click="handleInvite" :loading="inviting">邀请</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from "vue";
import { useRoute } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { Plus } from "@element-plus/icons-vue";
import { getMembersApi, addMemberApi, removeMemberApi } from "@/api/project";
import type { MemberInfo } from "@/api/project";

const route = useRoute();
const projectId = Number(route.params.projectId);
const members = ref<MemberInfo[]>([]);
const loading = ref(false);
const showInvite = ref(false);
const inviting = ref(false);
const inviteForm = reactive({ user_id: 1, role: "member" });

async function loadMembers() {
  loading.value = true;
  try { const res = await getMembersApi(projectId); members.value = res.data; }
  catch { } finally { loading.value = false; }
}

async function handleInvite() {
  inviting.value = true;
  try {
    await addMemberApi(projectId, inviteForm);
    ElMessage.success("邀请成功");
    showInvite.value = false;
    await loadMembers();
  } catch { } finally { inviting.value = false; }
}

async function handleRoleChange(row: any) {
  await addMemberApi(projectId, { user_id: row.user_id, role: row.role });
  ElMessage.success("角色已更新");
}

async function handleRemove(row: any) {
  await ElMessageBox.confirm(`确定移除成员「${row.username}」吗？`, "确认移除", { type: "warning" });
  await removeMemberApi(projectId, row.user_id);
  ElMessage.success("成员已移除");
  await loadMembers();
}

onMounted(loadMembers);
</script>

<style lang="scss" scoped>
.members-page { max-width: 900px; }
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;
  h2 { font-size: 28px; font-weight: 600; color: #1d1d1f; }
}
.member-cell { display: flex; align-items: center; gap: 10px;
  .member-name { font-size: 15px; font-weight: 500; }
  .member-email { font-size: 12px; color: #7a7a7a; }
}
</style>
