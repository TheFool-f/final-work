# Flask 简易综合控制面板

一个基于 Flask 的局域网 Web 控制面板，集成设备遥控、任务计划表、文件传输、快捷链接功能。

>开个隧道就可以外网访问了 

> 本项目仅用于内网自用，轻量无数据库依赖，数据以 JSON 文件本地持久化。

## ✨ 功能特性

- 🎮 **设备遥控**：通过 MQTT 下发指令，远程控制设备
- 📅 **任务计划表**：按日期保存、加载任务清单，自动读取最近可用数据，数据存为 JSON
- 📁 **文件传输**：内网文件上传、下载、目录浏览，方便设备之间互传文件
- 🔗 **快捷链接**：自定义常用网页链接面板，一键跳转
- 🌐 **局域网访问**：监听 `0.0.0.0`，同局域网其他设备可直接打开网页使用
- 📄 **静态资源托管**：统一托管 HTML / CSS 静态页面，结构清晰

## 📁 项目目录结构

```
final-work/
├── server.py                  # Flask 服务主程序
├── database/                  # 任务计划数据目录
│   └── {YYYY-MM-DD}.json      # 按日期存储的任务数据
├── pages/                     # 前端 HTML 页面
│   ├── remote-control.html
│   ├── scheduel.html
│   ├── filetransfer.html
│   └── weblink.html
├── css/                       # 页面样式文件
│   ├── remote-control.css
│   ├── scheduel.css
│   ├── filetransfer.css
│   └── weblink.css
└── downloadable/              # 文件上传、下载存储目录
```

## 🚀 快速启动

### 环境依赖

```
pip install flask paho-mqtt
```

### 运行服务

```
python server.py
```

服务默认监听：`0.0.0.0:12344`

打开浏览器访问：

- 默认首页（任务计划表）：`http://本机IP:12344/`
- 遥控页面：`http://本机IP:12344/remote-control.html`
- 文件传输：`http://本机IP:12344/filetransfer.html`
- 快捷链接：`http://本机IP:12344/weblink.html`

## 📡 接口说明

> 
> 所有接口为内网接口，**不建议直接暴露到公网**

| 接口 | 请求方式 | 说明 |
| --- | --- | --- |
| `/send-mqtt` | POST | 发送 MQTT 控制指令 |
| `/load-data` | GET | 加载任务计划数据 |
| `/save-data` | POST | 保存任务计划数据 |
| `/upload` | POST | 上传文件 |
| `/download-file` | GET | 下载指定路径文件 |
| `/list-directory` | GET | 获取目录文件列表 |
| `/<page_name>.html` | GET | 访问各个功能页面 |
| `/css/<filename>` | GET | 加载样式文件 |
| `/<path:path>` | GET | 通用静态资源 |

## ⚙️ 简要逻辑说明

1. **任务计划表**：以日期为单位读写 JSON 文件，当当天文件不存在时自动向前查找最近一条有效任务数据，保证页面总有内容展示。
2. **文件模块**：基于 `downloadable` 目录做沙箱，所有上传下载、目录浏览均限定在此目录内。
3. **MQTT 遥控**：前端发送 JSON，后端通过 paho-mqtt 向 broker 发布消息，实现远程指令下发。
4. **页面服务**：Flask 统一托管静态页面，一套服务承载多个前端功能页面。

## ⚠️ 注意事项

- 本项目为**内网自用工具**，没有做权限校验、防攻击加固，请勿公网直接部署。
- MQTT 相关连接信息请自行在代码中修改配置。
- 文件操作范围限制在 `downloadable` 目录，避免越权访问系统文件。
- 调试模式默认关闭，适合长期后台运行。

## 📜 License

MIT

---

如果你想要，我可以再帮你配一个简洁的 **GitHub 首页短简介（about 栏）**，或者给你加一张项目示意图占位、给你改成更适合展示的 badge 版本。