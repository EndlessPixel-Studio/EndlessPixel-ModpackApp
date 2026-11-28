# Minecraft 整合包下载器（Flet 桌面版）

基于 [Flet](https://flet.dev/) 的桌面客户端，用于下载 EndlessPixel 整合包。原生桌面窗口运行，不需要浏览器。

## 功能特点

- 原生桌面窗口，支持系统文件对话框（保存文件 / 选择目录）
- 通过 GitHub API 获取版本列表，按 Minecraft 大版本折叠展示
- 版本标识「正式版 / 测试版」，按版本号正确排序
- 多线程分片下载，实时显示进度与速度，支持暂停/继续/取消
- 镜像源切换与自定义镜像源管理
- Markdown 更新日志、一键复制下载链接
- 下载完成后可直接打开所在文件夹

## 安装说明

需要 Python 3.9 或更高版本。

### 方法一：使用安装脚本（推荐，自动创建虚拟环境）

```bash
chmod +x install_dependencies.sh
./install_dependencies.sh
.venv/bin/python main.py
```

### 方法二：手动安装

```bash
pip install -r requirements.txt
python main.py
```

若系统提示 `externally-managed-environment`，请使用方法一。

**Linux 注意**：Flet 的文件选择对话框依赖 Zenity，Ubuntu/Debian 可执行：

```bash
sudo apt-get install zenity
```

## 运行

启动后直接弹出独立桌面窗口，默认大小 1100×720。可在 `config.yml` 中调整：

```yaml
common:
  window_width: 1100
  window_height: 720
  download_dir: ~/Downloads/EndlessPixel
  max_threads: 4
  mirror: GitHub
  check_update_on_startup: true
  theme: system          # system / light / dark
  language: zh           # zh / en
```

顶部工具栏提供深浅色切换按钮和中文 / English 语言下拉框，选择会自动保存到 `config.yml`。

## GitHub 登录（可选）

顶部「GitHub 登录」按钮使用 **GitHub Device Flow**（设备授权流程）：

- 只需公开的 Client ID，**不需要 Client Secret**，源码中也没有任何密钥；
- 点击后弹出验证码和验证地址，在浏览器打开该地址并输入验证码即可；
- 程序在后台轮询授权结果，成功后 token 保存到 `~/.config/EndlessPixel/oauth.json`（权限 0600），用于提高 GitHub API 限流额度；
- 再次点击按钮可退出登录并清除 token。

需要 GitHub OAuth App 已在设置中启用 **Device Flow**。`GITHUB_TOKEN` / `GH_TOKEN` 可直接提供 token，`GITHUB_CLIENT_ID` 可覆盖内置 Client ID。

## 使用说明

1. 启动后自动获取版本列表；顶部「刷新」可重新加载
2. 左侧展开 Minecraft 版本，点击目标版本进行选择
3. 点击「选择保存路径」打开系统对话框指定保存位置，也可直接编辑输入框
4. 点击「开始下载」，过程中可暂停、继续或取消
5. 点击版本行的图标可查看更新日志或复制下载链接
6. 下载完成后，在弹窗中点击「打开文件夹」查看文件
7. 顶部「设置」中可修改下载目录（带「浏览」按钮）、线程数、默认镜像源，以及增删镜像源

## 常见问题

### 文件对话框打不开（Linux）

安装 Zenity（见上方安装说明）。

### GitHub API 返回 403

- 未登录的 GitHub API 限流为每小时 60 次请求，可在环境变量中设置 `GITHUB_TOKEN`（或 `GH_TOKEN`）以提升额度
- 程序会依次尝试所有已配置镜像源；仍失败时使用本地缓存的版本列表（状态栏会提示）
- 缓存位置：`~/.cache/EndlessPixel/versions.json`

### 下载速度慢 / 失败

- 切换镜像源，或在设置中调整最大下载线程数（1-64）
- 部分镜像不支持分片下载，可改用 GitHub 直连或 Cloudflare 镜像
- 确认保存路径有写入权限且磁盘空间充足

## 许可证

MIT License
