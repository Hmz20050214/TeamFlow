"""
WebSocket 实时协作服务
基于 python-socketio，按项目ID划分房间，精准广播
支持心跳检测、任务变更同步、在线状态感知
"""
import logging
import socketio
from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger("teamflow.ws")

# 创建 Async Socket.IO 服务器
sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    ping_interval=25,      # 心跳间隔 25 秒
    ping_timeout=10,       # 心跳超时 10 秒
    logger=False,
)

# 在线用户追踪：{user_id: {sid, username, current_project}}
online_users: dict[int, dict] = {}


# ---------- 事件处理器 ----------

@sio.event
async def connect(sid, environ, auth):
    """客户端连接：验证 token 并记录在线"""
    token = auth.get("token") if auth else None
    if not token:
        raise socketio.exceptions.ConnectionRefusedError("缺少认证令牌")
    # 令牌验证简化处理；生产环境应解密 JWT
    logger.info(f"WebSocket 连接: {sid}")
    await sio.save_session(sid, {"authenticated": True})


@sio.event
async def disconnect(sid):
    """客户端断开：清除在线状态并广播"""
    # 查找并移除在线用户
    for user_id, info in list(online_users.items()):
        if info.get("sid") == sid:
            project_id = info.get("current_project")
            if project_id:
                await sio.emit("user_offline", {
                    "user_id": user_id,
                    "username": info.get("username", ""),
                }, room=f"project_{project_id}", skip_sid=sid)
            del online_users[user_id]
            break
    logger.info(f"WebSocket 断开: {sid}")


@sio.event
async def join_project(sid, data: dict):
    """加入项目房间，接收该项目的实时事件"""
    project_id = data.get("project_id")
    user_id = data.get("user_id")
    username = data.get("username", "")

    if not project_id or not user_id:
        return {"error": "缺少 project_id 或 user_id"}

    room = f"project_{project_id}"
    sio.enter_room(sid, room)

    # 记录在线状态
    online_users[user_id] = {"sid": sid, "username": username, "current_project": project_id}

    # 通知房间内其他用户
    await sio.emit("user_online", {
        "user_id": user_id,
        "username": username,
    }, room=room, skip_sid=sid)

    # 返回当前在线用户列表
    room_members = [
        {"user_id": uid, "username": info["username"]}
        for uid, info in online_users.items()
        if info.get("current_project") == project_id
    ]
    return {"room": room, "online_members": room_members}


@sio.event
async def leave_project(sid, data: dict):
    """离开项目房间"""
    project_id = data.get("project_id")
    user_id = data.get("user_id")
    if project_id:
        sio.leave_room(sid, f"project_{project_id}")
        await sio.emit("user_offline", {"user_id": user_id}, room=f"project_{project_id}", skip_sid=sid)
    if user_id and user_id in online_users:
        del online_users[user_id]


@sio.event
async def task_updated(sid, data: dict):
    """任务变更事件：通知房间内所有成员"""
    project_id = data.get("project_id")
    if project_id:
        await sio.emit("task_changed", {
            "action": data.get("action", "updated"),
            "task_id": data.get("task_id"),
            "user_id": data.get("user_id"),
            "changes": data.get("changes", {}),
        }, room=f"project_{project_id}", skip_sid=sid)


@sio.event
async def editing_task(sid, data: dict):
    """任务编辑态提示：通知其他人谁正在编辑哪个任务"""
    project_id = data.get("project_id")
    if project_id:
        await sio.emit("task_editing", {
            "task_id": data.get("task_id"),
            "user_id": data.get("user_id"),
            "username": data.get("username", ""),
        }, room=f"project_{project_id}", skip_sid=sid)


@sio.event
async def comment_added(sid, data: dict):
    """评论新增事件"""
    project_id = data.get("project_id")
    if project_id:
        await sio.emit("new_comment", {
            "task_id": data.get("task_id"),
            "comment": data.get("comment"),
            "user_id": data.get("user_id"),
        }, room=f"project_{project_id}", skip_sid=sid)


# ---------- 工具函数 ----------

def get_sio() -> socketio.AsyncServer:
    """获取 Socket.IO 实例"""
    return sio


async def broadcast_to_project(project_id: int, event: str, data: dict, skip_sid: str = None):
    """向项目房间广播事件"""
    await sio.emit(event, data, room=f"project_{project_id}", skip_sid=skip_sid)
