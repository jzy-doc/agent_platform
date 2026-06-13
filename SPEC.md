# Agent Platform - 技术规格文档

## 1. 概念与愿景

一个类 OpenClaw / Hermes 的网页版 Agent 框架，让用户可以上传 Markdown 文档构建个人知识库，并基于这些知识通过 AI API 执行问答。整个系统分为前端（React）和后端（FastAPI），用户数据统一存放在 `/mnt/jzydisk/server_data` 目录下。界面风格追求专业、简洁、高效，带有现代深色科技感。

## 2. 设计语言

### 视觉方向
深色科技风格，参考 Linear / Vercel Dashboard 的设计语言——强调功能性、留白、精准排版与微妙动效。

### 色彩系统
```
背景主色:   #0a0a0f   (深黑底)
背景次色:   #111118   (卡片底)
边框色:     #1e1e2e   (边框/分割线)
主强调色:   #6366f1   (Indigo，主按钮/高亮)
次强调色:   #22d3ee   (Cyan，状态/标签)
成功色:     #10b981
警告色:     #f59e0b
危险色:     #ef4444
文字主色:   #f1f5f9   (标题/主要内容)
文字次色:   #94a3b8   (副文本/占位符)
文字暗色:   #475569   (禁用/弱提示)
```

### 字体
- 主字体: `Inter` (Google Fonts), fallback: `system-ui, sans-serif`
- 代码字体: `JetBrains Mono`, fallback: `monospace`
- 标题字重: 600–700 / 正文字重: 400–500

### 间距与圆角
- 基础单位: 4px
- 卡片圆角: 12px / 按钮圆角: 8px / 输入框圆角: 8px
- 阴影: `0 0 0 1px rgba(255,255,255,0.05), 0 4px 16px rgba(0,0,0,0.4)`

### 动效哲学
- 页面切换: 淡入淡出 200ms ease-out
- 卡片悬停: 边框亮起 + 微上移 (translateY -2px), 200ms
- 按钮悬停: 背景色轻微提亮, 150ms
- 加载状态: 骨架屏或精确的 spinner，不使用 full-page 遮罩
- 聊天气泡: 消息从底部滑入 (fade + translateY 8px), 300ms

## 3. 布局与结构

### 整体架构
```
浏览器
  └── React SPA (http://localhost:3000)
        └── HTTP/WebSocket → FastAPI (http://localhost:8000)
                                ├── SQLite (用户/知识库元数据)
                                ├── ChromaDB (向量存储)
                                └── File System (MD文件 / /mnt/jzydisk/server_data/{user_id}/)
```

### 页面结构
1. **登录/注册页** — 简洁居中表单，无多余导航
2. **仪表盘** — 左侧边栏(导航) + 右侧主内容区
   - 知识库管理 (上传/查看/删除 md 文件和知识库)
   - 聊天界面 (基于选中的知识库进行问答)
   - 用户设置 (API Key 管理)

### 响应式策略
- Desktop first，主设计目标 1280px+
- 移动端左侧边栏收起为汉堡菜单

## 4. 功能与交互

### 4.1 用户认证
- **注册**: 用户名 + 密码 → bcrypt 哈希存储，生成 user_id
- **登录**: 用户名 + 密码 → JWT token (24h 有效期)
- **退出**: 清除本地 token
- 错误状态: 用户名已存在 / 用户名或密码错误 / token 过期

### 4.2 知识库管理
- **上传 md 文件**: 选择文件 → 上传到 `/mnt/jzydisk/server_data/{user_id}/kb/{kb_id}/docs/` → 后台切块 + embedding → ChromaDB
- **创建知识库**: 输入知识库名称 → 生成 kb_id
- **查看知识库**: 展示知识库内文档列表、文档数量、创建时间
- **删除知识库**: 确认弹窗 → 删除文件 + 向量数据
- **删除单个文档**: 从知识库中移除特定文档

### 4.3 聊天 (RAG 问答)
- **选择知识库**: 从下拉菜单选择
- **发送消息**: 消息 → FastAPI → 检索向量库 Top-K → 构建 Prompt → 调用 AI API → 流式返回
- **流式响应**: Server-Sent Events (SSE)，逐 token 返回
- **对话历史**: 存储在 SQLite，每次对话关联 kb_id，支持清空对话

### 4.4 API Key 管理
- 用户配置自己的 AI API Key（如 OpenAI / Claude 等兼容接口）
- 支持切换不同 AI 模型 (gpt-4o-mini / gpt-4o / claude-3-5-sonnet 等)

## 5. 组件清单

### 前端组件
| 组件 | 描述 | 状态 |
|------|------|------|
| LoginForm | 登录表单 | default / loading / error |
| RegisterForm | 注册表单 | default / loading / error |
| Sidebar | 左侧导航栏 | default / collapsed |
| KbList | 知识库列表 | loading / empty / populated |
| KbCard | 知识库卡片 | default / hover |
| UploadZone | 文件拖拽上传区 | idle / dragging / uploading / success / error |
| ChatPanel | 聊天主界面 | empty / loading / streaming / error |
| ChatBubble | 单条消息气泡 | user / assistant / loading |
| SettingsPanel | 设置面板 | default |
| ConfirmModal | 确认删除弹窗 | open / closed |
| Toast | 操作反馈提示 | success / error / info |

### 后端 API 端点
| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/auth/register | 用户注册 |
| POST | /api/auth/login | 用户登录 |
| GET | /api/users/me | 获取当前用户信息 |
| GET | /api/kb | 列出用户所有知识库 |
| POST | /api/kb | 创建知识库 |
| DELETE | /api/kb/{kb_id} | 删除知识库 |
| POST | /api/kb/{kb_id}/upload | 上传文档到知识库 |
| DELETE | /api/kb/{kb_id}/doc/{doc_id} | 删除知识库中的文档 |
| GET | /api/chat/history/{kb_id} | 获取对话历史 |
| POST | /api/chat/stream | 流式问答 (SSE) |
| PUT | /api/users/me/settings | 更新用户设置 (API Key / 模型) |

## 6. 技术方案

### 后端
- **框架**: FastAPI (Python 3.8+)
- **数据库**: SQLite (通过 SQLAlchemy ORM)
- **向量库**: ChromaDB (本地持久化)
- **Embedding**: sentence-transformers (all-MiniLM-L6-v2)
- **文本分割**: RecursiveCharacterTextSplitter (chunk_size=500, overlap=50)
- **AI 集成**: OpenAI-compatible API (支持 OpenAI / Claude 等兼容接口)
- **认证**: JWT (python-jose) + bcrypt (passlib)
- **文件处理**: python-multipart, aiofiles
- **CORS**: FastAPI CORS Middleware (允许 localhost:3000)

### 前端
- **框架**: React 18 + Vite
- **路由**: React Router v6
- **状态管理**: Zustand
- **HTTP 客户端**: Axios
- **样式**: Tailwind CSS
- **图标**: Lucide React
- **Markdown 渲染**: react-markdown

### 数据目录结构
```
/mnt/jzydisk/server_data/
  {user_id}/
    kb/
      {kb_id}/
        docs/          # 用户上传的原始 md 文件
        metadata.json  # 知识库元数据
    chat_history/       # 对话历史 JSON
```

### 数据库 Schema
```sql
users: id, username, password_hash, created_at, api_key, model
knowledge_bases: id, user_id, name, created_at, description
documents: id, kb_id, filename, file_path, chunk_count, created_at
chat_messages: id, kb_id, role, content, created_at
```

## 7. 配置

### 环境变量 (.env)
```
SECRET_KEY=your-secret-key-here
AI_BASE_URL=https://api.openai.com/v1
DEFAULT_MODEL=gpt-4o-mini
DATA_DIR=/mnt/jzydisk/server_data
CHROMA_PERSIST_DIR=/mnt/jzydisk/server_data/chromadb
```
