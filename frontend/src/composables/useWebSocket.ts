/**
 * WebSocket 实时协作 composable
 * 心跳检测、断线自动重连、按项目ID加入房间
 */
import { ref, onUnmounted } from "vue";
import { io, Socket } from "socket.io-client";

const WS_URL = import.meta.env.VITE_WS_URL || "http://127.0.0.1:8000";

export function useWebSocket(projectId?: number) {
  const socket = ref<Socket | null>(null);
  const isConnected = ref(false);
  const onlineUsers = ref<{ user_id: number; username: string }[]>([]);

  function connect() {
    if (socket.value?.connected) return;

    const token = localStorage.getItem("access_token");
    socket.value = io(WS_URL, {
      path: "/ws/socket.io",
      auth: { token },
      transports: ["websocket", "polling"],
      reconnection: true,
      reconnectionAttempts: Infinity,
      reconnectionDelay: 1000,
      reconnectionDelayMax: 10000,
    });

    socket.value.on("connect", () => {
      isConnected.value = true;
      console.log("[WS] 已连接:", socket.value?.id);

      // 加入项目房间
      if (projectId) {
        const userId = parseUserId();
        socket.value?.emit("join_project", {
          project_id: projectId,
          user_id: userId,
          username: localStorage.getItem("username") || "",
        });
      }
    });

    socket.value.on("disconnect", (reason) => {
      isConnected.value = false;
      console.log("[WS] 断开:", reason);
    });

    socket.value.on("connect_error", (err) => {
      console.error("[WS] 连接错误:", err.message);
    });

    // --- 业务事件 ---
    socket.value.on("user_online", (data) => {
      if (!onlineUsers.value.find((u) => u.user_id === data.user_id)) {
        onlineUsers.value.push(data);
      }
    });

    socket.value.on("user_offline", (data) => {
      onlineUsers.value = onlineUsers.value.filter((u) => u.user_id !== data.user_id);
    });

    socket.value.on("task_changed", (data) => {
      // 由调用方监听此事件来刷新页面数据
      window.dispatchEvent(new CustomEvent("ws:task_changed", { detail: data }));
    });

    socket.value.on("task_editing", (data) => {
      window.dispatchEvent(new CustomEvent("ws:task_editing", { detail: data }));
    });
  }

  function disconnect() {
    if (socket.value) {
      if (projectId) {
        socket.value.emit("leave_project", {
          project_id: projectId,
          user_id: parseUserId(),
        });
      }
      socket.value.disconnect();
      socket.value = null;
      isConnected.value = false;
    }
  }

  function emitTaskChange(taskId: number, action: string, changes: any = {}) {
    socket.value?.emit("task_updated", {
      project_id: projectId,
      task_id: taskId,
      user_id: parseUserId(),
      action,
      changes,
    });
  }

  function emitEditing(taskId: number) {
    socket.value?.emit("editing_task", {
      project_id: projectId,
      task_id: taskId,
      user_id: parseUserId(),
      username: localStorage.getItem("username") || "",
    });
  }

  function parseUserId(): number {
    try {
      const token = localStorage.getItem("access_token");
      if (token) {
        const payload = JSON.parse(atob(token.split(".")[1]));
        return parseInt(payload.sub) || 0;
      }
    } catch {}
    return 0;
  }

  onUnmounted(() => disconnect());

  return {
    socket,
    isConnected,
    onlineUsers,
    connect,
    disconnect,
    emitTaskChange,
    emitEditing,
  };
}
