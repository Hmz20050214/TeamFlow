<template>
  <div class="files-page">
    <div class="page-header">
      <h2>文件管理</h2>
      <el-upload :show-file-list="false" :before-upload="handleBeforeUpload" :http-request="handleUpload">
        <el-button type="primary"><el-icon><Upload /></el-icon> 上传文件</el-button>
      </el-upload>
    </div>

    <el-table :data="files" v-loading="loading" stripe>
      <el-table-column label="文件名" min-width="250">
        <template #default="{ row }">
          <div class="file-cell">
            <el-icon :size="20"><Document /></el-icon>
            <span>{{ row.filename }}</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="大小" width="100">
        <template #default="{ row }">{{ formatFileSize(row.file_size) }}</template>
      </el-table-column>
      <el-table-column label="版本" width="80" prop="version" />
      <el-table-column label="上传时间" width="160">
        <template #default="{ row }">{{ formatDate(row.create_time) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="200">
        <template #default="{ row }">
          <el-button link type="primary" @click="handleDownload(row.id)">下载</el-button>
          <el-button link type="primary" @click="showVersions(row.id)">版本</el-button>
          <el-button link type="danger" @click="handleDelete(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 版本历史弹窗 -->
    <el-dialog v-model="showVerDialog" title="版本历史" width="500px">
      <el-table :data="versions" stripe size="small">
        <el-table-column label="版本" prop="version" width="80" />
        <el-table-column label="大小" width="100">
          <template #default="{ row }">{{ formatFileSize(row.file_size) }}</template>
        </el-table-column>
        <el-table-column label="时间" width="160">
          <template #default="{ row }">{{ formatDate(row.create_time) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="80">
          <template #default="{ row }">
            <el-button link type="primary" @click="handleRollback(row.version)">回退</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from "vue";
import { useRoute } from "vue-router";
import { ElMessage } from "element-plus";
import { Upload, Document } from "@element-plus/icons-vue";
import { getProjectFilesApi, uploadFileApi, getDownloadUrlApi, deleteFileApi, getFileVersionsApi, rollbackVersionApi, type FileInfo, type FileVersionInfo } from "@/api/file";
import { formatDate } from "@/utils";

const route = useRoute();
const projectId = Number(route.params.projectId);
const files = ref<FileInfo[]>([]);
const loading = ref(false);
const showVerDialog = ref(false);
const versions = ref<FileVersionInfo[]>([]);
const currentFileId = ref(0);

async function loadFiles() {
  loading.value = true;
  try { files.value = (await getProjectFilesApi(projectId)).data; }
  catch { } finally { loading.value = false; }
}

async function handleUpload(options: any) {
  try {
    await uploadFileApi(projectId, options.file);
    ElMessage.success("上传成功");
    await loadFiles();
  } catch { }
}

function handleBeforeUpload(file: File) { return true; }

async function handleDownload(fileId: number) {
  const res = await getDownloadUrlApi(fileId);
  window.open(res.data.url, "_blank");
}

async function handleDelete(fileId: number) {
  await deleteFileApi(fileId);
  ElMessage.success("文件已删除");
  await loadFiles();
}

async function showVersions(fileId: number) {
  currentFileId.value = fileId;
  const res = await getFileVersionsApi(fileId);
  versions.value = res.data;
  showVerDialog.value = true;
}

async function handleRollback(version: number) {
  await rollbackVersionApi(currentFileId.value, version);
  ElMessage.success(`已回退到版本 ${version}`);
  showVerDialog.value = false;
  await loadFiles();
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
  return (bytes / (1024 * 1024)).toFixed(1) + " MB";
}

onMounted(loadFiles);
</script>

<style lang="scss" scoped>
.files-page { max-width: 1000px; }
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;
  h2 { font-size: 28px; font-weight: 600; color: #1d1d1f; }
}
.file-cell { display: flex; align-items: center; gap: 8px; }
</style>
