<template>
  <div class="ai-chat-container">
    <!-- 浮动按钮 -->
    <button class="ai-chat-fab" @click="togglePanel" :class="{ active: visible }">
      <el-icon :size="24" v-if="!visible"><ChatDotRound /></el-icon>
      <el-icon :size="20" v-else><Close /></el-icon>
    </button>

    <!-- 聊天面板 -->
    <transition name="slide-up">
      <div class="ai-chat-panel" v-if="visible">
        <div class="chat-header">
          <div class="chat-header-title">
            <span class="ai-badge">AI</span>
            <span>TeamFlow 智能助手</span>
          </div>
          <div class="chat-header-domain">
            <el-select
              v-model="currentDomain"
              size="small"
              placeholder="选择领域"
              @change="onDomainChange"
              class="domain-selector"
            >
              <el-option
                v-for="opt in aiDomainOptions"
                :key="opt.key"
                :label="opt.label"
                :value="opt.key"
              />
            </el-select>
          </div>
          <span class="chat-subtitle">由豆包大模型驱动</span>
        </div>

        <div class="chat-messages" ref="messagesRef">
          <div v-if="messages.length === 0" class="chat-empty">
            <el-icon :size="40"><ChatDotRound /></el-icon>
            <p>有什么可以帮助你的？</p>
            <div class="chat-hints">
              <el-button
                v-for="hint in currentHints"
                :key="hint"
                size="small"
                plain
                @click="sendHint(hint)"
              >{{ hint }}</el-button>
            </div>
          </div>
          <div
            v-for="(msg, idx) in messages"
            :key="idx"
            class="chat-message"
            :class="msg.role"
          >
            <div class="msg-avatar" v-if="msg.role === 'assistant'">
              <span class="ai-badge small">AI</span>
            </div>
            <div class="msg-bubble" v-html="renderMarkdown(msg.content)"></div>
            <div class="msg-avatar" v-if="msg.role === 'user'">
              <el-avatar :size="28" icon="UserFilled" />
            </div>
          </div>
          <div v-if="sending" class="chat-message assistant">
            <div class="msg-avatar"><span class="ai-badge small">AI</span></div>
            <div class="msg-bubble typing"><span></span><span></span><span></span></div>
          </div>
        </div>

        <div class="chat-input-area">
          <el-input
            v-model="input"
            placeholder="输入消息..."
            @keyup.enter="sendMessage"
            :disabled="sending"
            size="large"
          >
            <template #append>
              <el-button @click="sendMessage" :disabled="!input.trim() || sending" type="primary">
                <el-icon><Promotion /></el-icon>
              </el-button>
            </template>
          </el-input>
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, nextTick } from "vue";
import { ChatDotRound, Close, Promotion } from "@element-plus/icons-vue";
import { chatApi } from "@/api/ai";
import { useAiStore } from "@/stores/modules/ai";
import type { DomainOption } from "@/types/ai";

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

const visible = ref(false);
const input = ref("");
const sending = ref(false);
const messages = ref<ChatMessage[]>([]);
const messagesRef = ref<HTMLElement>();
const currentDomain = ref("general");
const aiDomainOptions = ref<DomainOption[]>([]);

const aiStore = useAiStore();

// 不同领域的快捷提示语
const domainHints: Record<string, string[]> = {
  general: [
    "如何提升项目进度？",
    "帮我分析团队协作效率",
    "介绍一下看板功能",
    "如何创建甘特图？",
  ],
  software_dev: [
    "帮我分析当前项目的技术风险",
    "如何优化前后端协作流程？",
    "推荐一个适合中型团队的 CI/CD 方案",
    "代码审查的最佳实践是什么？",
  ],
  course_homework: [
    "课程设计报告应该包含哪些内容？",
    "答辩PPT应该怎么组织？",
    "ER图设计有哪些注意事项？",
    "帮我写一个测试报告的框架",
    "项目中期检查需要准备什么材料？",
  ],
};

const currentHints = computed(() => {
  return domainHints[currentDomain.value] || domainHints.general;
});

// 初始化：先用 store 默认值渲染，不阻塞 UI
aiDomainOptions.value = aiStore.domainOptions;
currentDomain.value = aiStore.currentDomain;
// 后台异步获取最新领域列表，不阻塞渲染
aiStore.fetchDomains().then(() => {
  aiDomainOptions.value = aiStore.domainOptions;
});

function onDomainChange(domain: string) {
  aiStore.setDomain(domain);
}

function togglePanel() {
  visible.value = !visible.value;
}

function scrollToBottom() {
  nextTick(() => {
    if (messagesRef.value) {
      messagesRef.value.scrollTop = messagesRef.value.scrollHeight;
    }
  });
}

function renderMarkdown(text: string): string {
  return text
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.*?)\*/g, "<em>$1</em>")
    .replace(/```([\s\S]*?)```/g, "<pre><code>$1</code></pre>")
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/^# (.*$)/gm, "<h3>$1</h3>")
    .replace(/^## (.*$)/gm, "<h4>$1</h4>")
    .replace(/^- (.*$)/gm, "<li>$1</li>")
    .replace(/\n/g, "<br>");
}

function sendHint(text: string) {
  input.value = text;
  sendMessage();
}

async function sendMessage() {
  const text = input.value.trim();
  if (!text || sending.value) return;
  messages.value.push({ role: "user", content: text });
  input.value = "";
  sending.value = true;
  scrollToBottom();

  try {
    const res = await chatApi({
      message: text,
      ai_domain: currentDomain.value,
    });
    messages.value.push({ role: "assistant", content: res.data.reply });
  } catch {
    messages.value.push({ role: "assistant", content: "抱歉，AI 服务暂时不可用，请稍后重试。" });
  } finally {
    sending.value = false;
    scrollToBottom();
  }
}
</script>

<style lang="scss" scoped>
.ai-chat-container {
  position: fixed;
  bottom: 24px;
  right: 24px;
  z-index: 1000;
}

.ai-chat-fab {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: #0066cc;
  color: #fff;
  border: none;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 16px rgba(0, 102, 204, 0.4);
  transition: all 0.2s ease;

  &:hover {
    transform: scale(1.05);
    box-shadow: 0 6px 24px rgba(0, 102, 204, 0.5);
  }

  &.active {
    background: #1d1d1f;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.2);
  }
}

.ai-chat-panel {
  position: absolute;
  bottom: 64px;
  right: 0;
  width: 400px;
  height: 560px;
  background: #ffffff;
  border-radius: 18px;
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.12), 0 2px 8px rgba(0, 0, 0, 0.06);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.chat-header {
  padding: 16px 20px;
  background: linear-gradient(135deg, #0066cc, #0055aa);
  color: #fff;

  .chat-header-title {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 17px;
    font-weight: 600;
  }

  .chat-header-domain {
    margin-top: 8px;
    .domain-selector {
      width: 100%;
      :deep(.el-input__wrapper) {
        background: rgba(255, 255, 255, 0.2);
        border: 1px solid rgba(255, 255, 255, 0.3);
        box-shadow: none;
      }
      :deep(.el-input__inner) {
        color: #fff;
        &::placeholder { color: rgba(255, 255, 255, 0.7); }
      }
      :deep(.el-select__caret) {
        color: rgba(255, 255, 255, 0.7);
      }
    }
  }

  .chat-subtitle {
    font-size: 12px;
    opacity: 0.8;
    margin-top: 2px;
    display: block;
  }
}

.ai-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.25);
  color: #fff;
  border-radius: 6px;
  padding: 2px 8px;
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 1px;

  &.small {
    font-size: 10px;
    padding: 2px 5px;
    border-radius: 4px;
    background: #0066cc;
  }
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.chat-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #7a7a7a;
  gap: 8px;

  p {
    font-size: 15px;
    margin: 0;
  }

  .chat-hints {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    justify-content: center;
    margin-top: 12px;
  }
}

.chat-message {
  display: flex;
  gap: 8px;
  align-items: flex-start;

  &.user {
    flex-direction: row-reverse;
    .msg-bubble {
      background: #0066cc;
      color: #fff;
      border-radius: 16px 16px 4px 16px;
    }
  }

  &.assistant {
    .msg-bubble {
      background: #f5f5f7;
      color: #1d1d1f;
      border-radius: 16px 16px 16px 4px;
    }
  }

  .msg-bubble {
    max-width: 75%;
    padding: 10px 14px;
    font-size: 14px;
    line-height: 1.6;
    word-break: break-word;

    :deep(h3) { font-size: 16px; margin: 8px 0 4px; }
    :deep(h4) { font-size: 15px; margin: 6px 0 2px; }
    :deep(li) { margin-left: 16px; }
    :deep(pre) {
      background: rgba(0, 0, 0, 0.06);
      padding: 10px;
      border-radius: 8px;
      overflow-x: auto;
      font-size: 12px;
    }
    :deep(code) { font-family: 'SF Mono', monospace; font-size: 12px; }
  }

  .msg-avatar {
    flex-shrink: 0;
  }

  .typing {
    display: flex;
    gap: 4px;
    padding: 14px 18px;
    span {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: #7a7a7a;
      animation: typing 1.4s infinite both;
      &:nth-child(2) { animation-delay: 0.2s; }
      &:nth-child(3) { animation-delay: 0.4s; }
    }
  }
}

@keyframes typing {
  0%, 60%, 100% { transform: translateY(0); opacity: 0.4; }
  30% { transform: translateY(-4px); opacity: 1; }
}

.chat-input-area {
  padding: 12px 16px;
  border-top: 1px solid #e0e0e0;
}

/* 过渡动画 */
.slide-up-enter-active, .slide-up-leave-active {
  transition: all 0.25s ease;
}
.slide-up-enter-from, .slide-up-leave-to {
  opacity: 0;
  transform: translateY(16px);
}
</style>
