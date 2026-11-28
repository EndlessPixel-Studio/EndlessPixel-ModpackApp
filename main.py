"""Minecraft 整合包下载器 - Flet 桌面版

以 Flet 原生桌面窗口运行，支持多线程分片下载、镜像源加速、暂停/继续、
系统文件对话框、更新日志查看、深浅色主题与中英文切换。
"""

import asyncio
import json
import os
import re
import subprocess
import sys
import threading
import time
import webbrowser

import flet as ft
import requests
import urllib3
import yaml

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

APP_VERSION = "1.3"
UPDATE_CHECK_URL = "https://api.github.com/repos/EndlessPixel/EndlessPixel-ModpackApp/releases/latest"
GITHUB_API_URL = "https://api.github.com/repos/EndlessPixel/EndlessPixel-Modpack/releases"


def app_config_dir():
    """源码运行时用项目目录；打包后改用用户配置目录，避免写入临时解压目录。"""
    if getattr(sys, "frozen", False):
        if os.name == "nt":
            base = os.environ.get("APPDATA") or os.path.expanduser("~")
        else:
            base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
                os.path.expanduser("~"), ".config"
            )
        path = os.path.join(base, "EndlessPixel")
    else:
        path = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(path, exist_ok=True)
    return path


CONFIG_FILE = os.path.join(app_config_dir(), "config.yml")
CACHE_FILE = os.path.join(os.path.expanduser("~"), ".cache", "EndlessPixel", "versions.json")
OAUTH_TOKEN_FILE = os.path.join(os.path.expanduser("~"), ".config", "EndlessPixel", "oauth.json")
OAUTH_CLIENT_ID = os.environ.get("GITHUB_CLIENT_ID", "Ov23li9LOwgBIDWSmteD")
OAUTH_DEVICE_URL = "https://github.com/login/device/code"
OAUTH_TOKEN_URL = "https://github.com/login/oauth/access_token"
OAUTH_GRANT_TYPE = "urn:ietf:params:oauth:grant-type:device_code"

# 界面文案：key -> (中文, English)
STRINGS = {
    "app_title": ("Minecraft整合包下载器 - EndlessPixel", "Minecraft Modpack Downloader - EndlessPixel"),
    "app_name": ("Minecraft 整合包下载器", "Minecraft Modpack Downloader"),
    "refresh": ("刷新", "Refresh"),
    "settings": ("设置", "Settings"),
    "mirror": ("镜像源", "Mirror"),
    "version_list": ("版本列表", "Versions"),
    "ready": ("准备就绪", "Ready"),
    "download_info": ("下载信息", "Download Info"),
    "select_hint": ("请从左侧选择一个版本", "Select a version from the list"),
    "save_path": ("保存路径", "Save Path"),
    "choose_path": ("选择保存路径", "Choose path"),
    "path_hint": ("也可直接编辑保存路径；点击按钮可打开系统对话框", "You can edit the path directly or use the system dialog"),
    "view_notes": ("查看更新日志", "Release notes"),
    "progress": ("下载进度", "Download Progress"),
    "no_download": ("尚未开始下载", "No download started"),
    "start_download": ("开始下载", "Start Download"),
    "pause": ("暂停", "Pause"),
    "resume": ("继续", "Resume"),
    "cancel": ("取消", "Cancel"),
    "default_dir": ("默认下载目录", "Default download directory"),
    "threads": ("最大下载线程数（1-64）", "Max download threads (1-64)"),
    "default_mirror": ("默认镜像源", "Default mirror"),
    "auto_check": ("启动时自动检查更新", "Check for updates on startup"),
    "name": ("名称", "Name"),
    "general": ("常规", "General"),
    "browse": ("浏览", "Browse"),
    "add_update": ("添加 / 更新", "Add / Update"),
    "clear_input": ("清空输入", "Clear"),
    "save": ("保存", "Save"),
    "notes": ("更新日志", "Release Notes"),
    "close": ("关闭", "Close"),
    "no_versions": ("没有找到可用版本，请检查网络或切换镜像源", "No versions found. Check network or switch mirror."),
    "unknown": ("未知", "Unknown"),
    "copy_link": ("复制下载链接", "Copy download link"),
    "selected_version": ("选择的版本", "Version"),
    "file_name": ("文件名", "File name"),
    "file_size": ("文件大小", "Size"),
    "published_at": ("发布时间", "Published"),
    "loading_versions": ("正在获取版本列表...", "Loading versions..."),
    "versions_loaded": ("已加载 {n} 个 Minecraft 版本", "Loaded {n} Minecraft versions"),
    "using_cache": ("API 暂时不可用，已使用缓存版本列表", "API unavailable, using cached versions"),
    "load_failed": ("加载失败: {error}", "Load failed: {error}"),
    "selected": ("已选择 {tag}", "Selected {tag}"),
    "mirror_changed": ("已切换到 {mirror} 镜像源", "Switched to {mirror} mirror"),
    "notes_loading": ("正在加载更新日志...", "Loading release notes..."),
    "no_notes": ("暂无更新日志", "No release notes"),
    "notes_not_found": ("未找到更新日志", "Release notes not found"),
    "notes_error": ("获取更新日志失败: {error}", "Failed to load notes: {error}"),
    "notes_title": ("更新日志 - {tag}", "Release Notes - {tag}"),
    "copied": ("下载链接已复制", "Download link copied"),
    "new_version_found": ("发现新版本 {latest}", "New version {latest} available"),
    "up_to_date": ("已是最新版本", "You are up to date"),
    "update_failed": ("检查更新失败: {error}", "Update check failed: {error}"),
    "update_title": ("发现新版本", "New Version Available"),
    "update_body": ("最新版本: {latest}\n当前版本: {current}\n\n是否前往下载页面？", "Latest: {latest}\nCurrent: {current}\n\nOpen download page?"),
    "later": ("稍后再说", "Later"),
    "go_download": ("前往下载", "Download"),
    "choose_save": ("选择保存位置", "Choose save location"),
    "choose_dir": ("选择默认下载目录", "Choose download directory"),
    "choose_first": ("请先选择一个版本", "Please select a version first"),
    "path_required": ("请填写保存路径", "Please enter a save path"),
    "file_exists": ("文件已存在", "File exists"),
    "overwrite_q": ("是否覆盖？\n{path}", "Overwrite?\n{path}"),
    "overwrite": ("覆盖下载", "Overwrite"),
    "preparing": ("准备开始...", "Preparing..."),
    "downloading": ("正在下载 {tag}...", "Downloading {tag}..."),
    "paused_status": ("下载已暂停", "Download paused"),
    "resumed_status": ("继续下载", "Download resumed"),
    "cancelled_status": ("下载已取消", "Download cancelled"),
    "speed_info": ("速度: {speed}   已下载 {done} / {total}", "Speed: {speed}   Downloaded {done} / {total}"),
    "paused_info": ("已暂停   已下载 {done} / {total}", "Paused   Downloaded {done} / {total}"),
    "download_finished": ("下载完成", "Download complete"),
    "download_finished_path": ("下载完成: {path}", "Download complete: {path}"),
    "download_error_status": ("错误: {error}", "Error: {error}"),
    "download_failed": ("下载失败: {error}", "Download failed: {error}"),
    "cancelled": ("已取消", "Cancelled"),
    "done_body": ("文件已下载到:\n{path}", "File saved to:\n{path}"),
    "open_folder": ("打开文件夹", "Open folder"),
    "settings_saved": ("设置已保存", "Settings saved"),
    "direct": ("（直连）", "(direct)"),
    "edit": ("编辑", "Edit"),
    "delete": ("删除", "Delete"),
    "name_required": ("名称不能为空", "Name cannot be empty"),
    "save_failed": ("保存失败", "Save failed"),
    "mirror_saved": ("镜像源已保存", "Mirror saved"),
    "mirror_deleted": ("镜像源已删除", "Mirror deleted"),
    "alpha": ("早期测试版", "Alpha"),
    "beta": ("测试版", "Beta"),
    "prerelease": ("预发布版", "Pre-release"),
    "release": ("正式版", "Stable"),
    "theme": ("切换深浅色", "Toggle light/dark"),
    "language": ("语言", "Language"),
    "github_login": ("GitHub 登录", "Sign in with GitHub"),
    "logged_in": ("已登录: {user}", "Signed in: {user}"),
    "logout": ("退出登录", "Sign out"),
    "oauth_success": ("GitHub 登录成功", "GitHub sign-in successful"),
    "oauth_failed": ("GitHub 登录失败: {error}", "GitHub sign-in failed: {error}"),
    "oauth_device_title": ("GitHub 设备登录", "GitHub Device Sign-in"),
    "oauth_device_body": ("请在浏览器打开 {url}\n并输入验证码：\n\n{code}", "Open {url} in your browser\nand enter this code:\n\n{code}"),
    "open_verify_page": ("打开验证页面", "Open verification page"),
    "oauth_waiting": ("等待授权中...", "Waiting for authorization..."),
    "oauth_expired": ("验证码已过期，请重新登录", "Code expired, please sign in again"),
    "oauth_denied": ("已拒绝授权", "Authorization denied"),
}


def translate(key, lang, **kwargs):
    """按语言取文案，支持 {name} 占位符。"""
    zh, en = STRINGS.get(key, (key, key))
    text = en if lang == "en" else zh
    return text.format(**kwargs) if kwargs else text


def load_oauth_state():
    """读取本地 OAuth 状态（仅保存 token 与用户名，权限 0600）。"""
    try:
        with open(OAUTH_TOKEN_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_oauth_state(state):
    try:
        os.makedirs(os.path.dirname(OAUTH_TOKEN_FILE), exist_ok=True)
        with open(OAUTH_TOKEN_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False)
        os.chmod(OAUTH_TOKEN_FILE, 0o600)
    except Exception as exc:
        print(f"保存 OAuth 状态失败: {exc}")


def github_request(method, url, **kwargs):
    """请求 GitHub：先验证证书，缺少本地 CA 时再降级为不验证。"""
    kwargs.setdefault("timeout", 15)
    try:
        return requests.request(method, url, **kwargs)
    except requests.exceptions.SSLError:
        kwargs["verify"] = False
        return requests.request(method, url, **kwargs)


def github_headers():
    """GitHub API 请求头；优先环境变量，其次 OAuth 登录保存的 token。"""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "EndlessPixel-ModpackApp"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        token = load_oauth_state().get("access_token")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def read_version_cache():
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("versions") or {}, data.get("notes") or {}
    except Exception:
        return {}, {}


def write_version_cache(versions, notes):
    try:
        os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump({"versions": versions, "notes": notes}, f, ensure_ascii=False)
    except Exception as exc:
        print(f"写入版本缓存失败: {exc}")


def format_size(size_bytes):
    """把字节数格式化成易读的字符串。"""
    try:
        size = float(size_bytes)
    except (TypeError, ValueError):
        return "未知大小"
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} TB"


def version_type(version):
    """根据 tag 和预发布标记区分版本类型，返回（文案 key, 颜色）。"""
    tag = version.get("tag_name", "")
    if re.search(r"-a\d+(?![0-9])", tag):
        return "alpha", ft.Colors.DEEP_ORANGE
    if re.search(r"-b\d+(?![0-9])", tag):
        return "beta", ft.Colors.ORANGE
    if version.get("is_prerelease"):
        return "prerelease", ft.Colors.ORANGE
    return "release", ft.Colors.GREEN


# ===================== 配置管理 =====================
class ConfigManager:
    """负责加载、合并和保存 config.yml。"""

    DEFAULT_CONFIG = {
        "common": {
            "download_dir": os.path.join(os.path.expanduser("~"), "Downloads", "EndlessPixel"),
            "max_threads": 4,
            "mirror": "GitHub",
            "check_update_on_startup": True,
            "window_width": 1100,
            "window_height": 720,
            "theme": "system",
            "language": "zh",
        },
        "mirrors": {
            "GitHub": "",
            "Cloudflare": "https://gh-proxy.org/",
            "Fastly": "https://cdn.gh-proxy.org/",
            "Edgeone": "https://edgeone.gh-proxy.org/",
            "香港": "https://hk.gh-proxy.org/",
        },
    }

    def __init__(self):
        self.config = self.load_config()

    def load_config(self):
        config = json.loads(json.dumps(self.DEFAULT_CONFIG))
        try:
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    loaded = yaml.safe_load(f) or {}
                self._merge(config, loaded)
                return config
            self.save_config(config)
        except Exception as exc:
            print(f"加载配置失败，使用默认配置: {exc}")
        return config

    @staticmethod
    def _merge(target, source):
        for key, value in source.items():
            if isinstance(value, dict) and isinstance(target.get(key), dict):
                ConfigManager._merge(target[key], value)
            else:
                target[key] = value

    def save_config(self, config=None):
        config = self.config if config is None else config
        try:
            os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                yaml.dump(config, f, allow_unicode=True, sort_keys=False)
            return True
        except Exception as exc:
            print(f"保存配置失败: {exc}")
            return False

    def get(self, key_path, default=None):
        value = self.config
        for key in key_path.split("."):
            if not isinstance(value, dict) or key not in value:
                return default
            value = value[key]
        return value

    def set(self, key_path, value):
        keys = key_path.split(".")
        node = self.config
        for key in keys[:-1]:
            node = node.setdefault(key, {})
        node[keys[-1]] = value
        return self.save_config()

    def get_download_dir(self):
        """获取下载目录，兼容旧配置中的 Windows 路径。"""
        value = self.get("common.download_dir") or ""
        if os.name != "nt" and "\\" in value:
            return self.DEFAULT_CONFIG["common"]["download_dir"]
        return os.path.expanduser(value)

    def get_mirrors(self):
        return self.config.get("mirrors", {})

    def add_mirror(self, name, url):
        name, url = name.strip(), url.strip()
        if not name:
            return False
        self.config.setdefault("mirrors", {})[name] = url
        return self.save_config()

    def remove_mirror(self, name):
        mirrors = self.config.setdefault("mirrors", {})
        if name not in mirrors:
            return False
        del mirrors[name]
        return self.save_config()


# ===================== 镜像与版本管理 =====================
class MirrorManager:
    def __init__(self, config_manager):
        self.config_manager = config_manager

    def get_mirror_url(self, original_url, mirror_name):
        mirror_url = (self.config_manager.get_mirrors().get(mirror_name) or "").strip()
        if not mirror_url:
            return original_url
        # GitHub 链接是绝对 URL，urljoin 会直接丢弃代理前缀，必须手动拼接
        return mirror_url.rstrip("/") + "/" + original_url.lstrip("/")

    def get_mirror_names(self):
        return list(self.config_manager.get_mirrors().keys())

    def add_mirror(self, name, url):
        return self.config_manager.add_mirror(name, url)

    def remove_mirror(self, name):
        return self.config_manager.remove_mirror(name)


class VersionManager:
    ASSET_SUFFIXES = (".mrpack", ".zip")
    ALT_ASSET_MARKERS = ("-modrinth", "-notweb", "-modpack")

    @classmethod
    def pick_asset(cls, assets):
        """选择主附件；兼容附件名重复包含 MC 版本号的命名方式。"""
        candidates = []
        for asset in assets:
            name = asset.get("name", "")
            lower = name.lower()
            if not name.startswith("EndlessPixel.") or not lower.endswith(cls.ASSET_SUFFIXES):
                continue
            is_variant = any(marker in lower for marker in cls.ALT_ASSET_MARKERS)
            candidates.append((is_variant, lower.endswith(".zip"), asset))
        if not candidates:
            return None
        candidates.sort(key=lambda item: (item[0], item[1]))
        return candidates[0][2]

    def __init__(self, mirror_manager, config_manager):
        self.mirror_manager = mirror_manager
        self.config_manager = config_manager
        self.current_mirror = self.config_manager.get("common.mirror", "GitHub")
        self.using_cache = False
        self.release_notes = {}

    def set_mirror(self, mirror):
        self.current_mirror = mirror

    def _fetch_releases(self, mirror_name):
        """通过指定镜像拉取全部 release，403 等异常由调用方处理。"""
        releases = []
        url = self.mirror_manager.get_mirror_url(GITHUB_API_URL, mirror_name)
        while url:
            response = requests.get(url, headers=github_headers(), verify=False, timeout=15)
            response.raise_for_status()
            releases.extend(response.json())

            url = None
            link_header = response.headers.get("Link", "")
            next_match = re.search(r'<([^>]+)>;\s*rel="next"', link_header)
            if next_match:
                url = next_match.group(1)
        return releases

    def get_versions(self):
        try:
            names = self.mirror_manager.get_mirror_names()
            order = [self.current_mirror] + [n for n in names if n != self.current_mirror]
            releases = None
            last_error = None
            for mirror_name in order:
                try:
                    releases = self._fetch_releases(mirror_name)
                    break
                except Exception as exc:
                    last_error = exc
                    print(f"镜像 {mirror_name} 获取版本失败: {exc}")
            if releases is None:
                raise last_error

            releases.sort(
                key=lambda item: (
                    item.get("published_at") or "",
                    self.parse_version(item.get("tag_name", "")),
                ),
                reverse=True,
            )

            grouped = {}
            notes = {}
            for release in releases:
                matched = self.pick_asset(release.get("assets") or [])
                if not matched:
                    continue

                mc_version = self.extract_mc_version(release.get("tag_name", "")) or "未知版本"
                tag = release.get("tag_name", "")
                body = release.get("body") or "暂无更新日志"
                notes[tag] = body
                grouped.setdefault(mc_version, []).append({
                    "tag_name": tag,
                    "download_url": matched.get("browser_download_url", ""),
                    "file_name": matched.get("name", ""),
                    "file_size": matched.get("size", 0),
                    "is_prerelease": release.get("prerelease", False),
                    "published_at": release.get("published_at", ""),
                    "release_notes": body,
                    "html_url": release.get("html_url", ""),
                })
            self.release_notes = notes
            self.using_cache = False
            write_version_cache(grouped, notes)
            return grouped
        except Exception as exc:
            # 403（API 限流）或网络异常时回退到本地缓存
            print(f"获取版本列表失败，尝试缓存: {exc}")
            cached, notes = read_version_cache()
            if cached:
                self.release_notes = notes
                self.using_cache = True
                return cached
            raise

    def get_release_notes(self, tag_name):
        if tag_name in self.release_notes:
            return self.release_notes[tag_name] or "暂无更新日志"
        try:
            url = self.mirror_manager.get_mirror_url(GITHUB_API_URL, self.current_mirror)
            response = requests.get(url, headers=github_headers(), verify=False, timeout=15)
            response.raise_for_status()
            for release in response.json():
                if release.get("tag_name") == tag_name:
                    return release.get("body") or "暂无更新日志"
            return "未找到更新日志"
        except Exception as exc:
            notes = self.release_notes or read_version_cache()[1]
            return notes.get(tag_name) or f"获取更新日志失败: {exc}"

    @staticmethod
    def extract_mc_version(tag_name):
        match = re.match(r"(\d+\.\d+(?:\.\d+)?)-", tag_name)
        return match.group(1) if match else None

    @staticmethod
    def parse_version(version_str):
        """版本号排序键：正式版 > rc > beta > alpha，同类按序号倒序。"""
        stage_rank = {"a": 1, "b": 2, "rc": 3}
        pre_match = re.search(r"-(a|b|rc)(\d+)(?=$|[-.])", version_str, re.IGNORECASE)
        if pre_match:
            stage = pre_match.group(1).lower()
            pre_num = int(pre_match.group(2))
            main_str = version_str[:pre_match.start()]
            rank = stage_rank[stage]
        else:
            pre_num = 0
            main_str = version_str
            rank = 5
        main_str = re.sub(r"-v\d+", "", main_str, flags=re.IGNORECASE)
        main_parts = [int(p) for p in re.findall(r"\d+", main_str)]
        return main_parts, rank, pre_num


# ===================== 下载任务 =====================
class DownloadState:
    def __init__(self):
        self.total = 0
        self.downloaded = 0
        self.speed = "0 B/s"
        self.status = "idle"
        self.error = ""


class DownloadWorker:
    """分片多线程下载器，通过 state 对象向界面报告进度。"""

    def __init__(self, url, save_path, threads=4):
        self.url = url
        self.save_path = save_path
        self.threads = max(1, min(64, threads))
        self.state = DownloadState()
        self.lock = threading.Lock()
        self._pause_event = threading.Event()
        self._pause_event.set()
        self._stop_event = threading.Event()
        self._worker = None

    def start(self):
        self.state.status = "downloading"
        self._worker = threading.Thread(target=self._run, daemon=True)
        self._worker.start()

    def pause(self):
        if self.state.status == "downloading":
            self._pause_event.clear()
            self.state.status = "paused"

    def resume(self):
        if self.state.status == "paused":
            self._pause_event.set()
            self.state.status = "downloading"

    def stop(self):
        self._stop_event.set()
        self._pause_event.set()
        self.state.status = "cancelled"

    def _run(self):
        try:
            response = requests.head(self.url, allow_redirects=True, verify=False, timeout=15)
            response.raise_for_status()
            total = int(response.headers.get("content-length", 0))
            if total <= 0:
                raise RuntimeError("无法获取文件大小")

            self.state.total = total
            os.makedirs(os.path.dirname(os.path.abspath(self.save_path)), exist_ok=True)
            with open(self.save_path, "wb"):
                pass

            chunk_size = max(1, total // self.threads)
            threads = []
            for i in range(self.threads):
                start = i * chunk_size
                end = total - 1 if i == self.threads - 1 else (i + 1) * chunk_size - 1
                if start > end:
                    break
                thread = threading.Thread(target=self._download_chunk, args=(start, end), daemon=True)
                threads.append(thread)
                thread.start()

            speed_thread = threading.Thread(target=self._calculate_speed, daemon=True)
            speed_thread.start()

            for thread in threads:
                thread.join()

            if self.state.status == "downloading" and not self._stop_event.is_set():
                self.state.downloaded = self.state.total
                self.state.status = "done"
        except Exception as exc:
            self.state.error = str(exc)
            self.state.status = "error"
            self._stop_event.set()

    def _download_chunk(self, start, end):
        try:
            response = requests.get(
                self.url,
                headers={"Range": f"bytes={start}-{end}"},
                stream=True,
                allow_redirects=True,
                verify=False,
                timeout=30,
            )
            response.raise_for_status()
            with open(self.save_path, "r+b") as f:
                f.seek(start)
                for chunk in response.iter_content(chunk_size=8192):
                    if self._stop_event.is_set():
                        return
                    self._pause_event.wait()
                    if self._stop_event.is_set():
                        return
                    if not chunk:
                        continue
                    f.write(chunk)
                    with self.lock:
                        self.state.downloaded += len(chunk)
        except Exception as exc:
            if not self._stop_event.is_set():
                self.state.error = f"下载分片时出错: {exc}"
                self.state.status = "error"
                self._stop_event.set()

    def _calculate_speed(self):
        last = 0
        while not self._stop_event.is_set() and self.state.status in ("downloading", "paused"):
            threading.Event().wait(1)
            if self.state.status == "paused":
                continue
            with self.lock:
                current = self.state.downloaded
                delta = current - last
                last = current
            if delta > 0:
                self.state.speed = f"{format_size(delta)}/s"


# ===================== Flet 界面 =====================
class ModpackApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.config = ConfigManager()
        self.mirrors = MirrorManager(self.config)
        self.versions = VersionManager(self.mirrors, self.config)

        self.lang = self.config.get("common.language", "zh")
        self.theme_setting = self.config.get("common.theme", "system")
        self.mc_versions = {}
        self.current_version = None
        self.save_path = ""
        self.worker = None
        self._download_finalized = False
        self._editing_mirror = None
        self._status_key = "ready"
        self._status_kwargs = {}

        self.file_picker = ft.FilePicker()
        self.clipboard = ft.Clipboard()
        page.services.extend([self.file_picker, self.clipboard])

        self._init_controls()
        self._build_layout()
        self._build_dialogs()
        self._apply_theme()

        page.add(self.root)
        page.run_task(self._ui_poller)
        page.run_task(self.on_startup)

    def t(self, key, **kwargs):
        return translate(key, self.lang, **kwargs)

    # ---------- 控件 ----------
    def _init_controls(self):
        names = self.mirrors.get_mirror_names()
        current = self.config.get("common.mirror", "GitHub")

        self.refresh_button = ft.Button(self.t("refresh"), icon=ft.Icons.REFRESH, on_click=self.load_versions)
        self.theme_button = ft.IconButton(
            ft.Icons.DARK_MODE if self.page.theme_mode != ft.ThemeMode.DARK else ft.Icons.LIGHT_MODE,
            tooltip=self.t("theme"),
            on_click=self.toggle_theme,
        )
        self.language_select = ft.Dropdown(
            label=self.t("language"),
            options=[ft.DropdownOption(key="zh", text="中文"), ft.DropdownOption(key="en", text="English")],
            value=self.lang,
            on_select=self.change_language,
            width=110,
        )
        self.oauth_state = load_oauth_state()
        self._oauth_polling = False
        self._device_code = ""
        self._device_interval = 5
        self._device_deadline = 0
        self.login_button = ft.Button(
            self._login_label(), icon=ft.Icons.LOGIN, on_click=self.on_login_click
        )
        self.loading = ft.ProgressRing(width=18, height=18, stroke_width=2, visible=False)
        self.list_status = ft.Text(self.t("ready"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.version_column = ft.Column([], expand=True, scroll=ft.ScrollMode.AUTO, spacing=2)

        self.mirror_select = ft.Dropdown(
            label=self.t("mirror"),
            options=[ft.DropdownOption(key=n, text=n) for n in names],
            value=current if current in names else (names[0] if names else None),
            on_select=self.on_mirror_changed,
            width=180,
        )

        self.info_text = ft.Text(self.t("select_hint"), size=14, color=ft.Colors.ON_SURFACE)
        self.path_field = ft.TextField(label=self.t("save_path"), expand=True, disabled=True)
        self.browse_path_button = ft.Button(
            self.t("choose_path"), icon=ft.Icons.FOLDER_OPEN, on_click=self.browse_save_path, disabled=True
        )
        self.notes_button = ft.Button(
            self.t("view_notes"), icon=ft.Icons.ARTICLE, on_click=self.show_current_notes, disabled=True
        )
        self.progress_bar = ft.ProgressBar(value=0, bar_height=12)
        self.speed_text = ft.Text(self.t("no_download"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.download_button = ft.Button(
            self.t("start_download"), icon=ft.Icons.FILE_DOWNLOAD, on_click=self.start_download, disabled=True
        )
        self.pause_button = ft.Button(
            self.t("pause"), icon=ft.Icons.PAUSE, on_click=self.toggle_pause, disabled=True
        )
        self.cancel_button = ft.Button(
            self.t("cancel"), icon=ft.Icons.STOP, on_click=self.cancel_download, disabled=True
        )
        self.footer_text = ft.Text(self.t("ready"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)

        self.dir_input = ft.TextField(label=self.t("default_dir"), expand=True)
        self.threads_input = ft.TextField(
            label=self.t("threads"),
            value=str(self.config.get("common.max_threads", 4)),
            width=200,
            keyboard_type=ft.KeyboardType.NUMBER,
        )
        self.default_mirror_select = ft.Dropdown(
            label=self.t("default_mirror"),
            options=[ft.DropdownOption(key=n, text=n) for n in names],
            value=current if current in names else (names[0] if names else None),
        )
        self.update_checkbox = ft.Checkbox(
            label=self.t("auto_check"),
            value=bool(self.config.get("common.check_update_on_startup", True)),
        )
        self.mirror_column = ft.Column([], spacing=0)
        self.mirror_name_input = ft.TextField(label=self.t("name"), width=180)
        self.mirror_url_input = ft.TextField(label="URL", expand=True)

    def _build_layout(self):
        width = int(self.config.get("common.window_width", 1100) or 1100)
        height = int(self.config.get("common.window_height", 720) or 720)
        self.page.title = self.t("app_title")
        self.page.window.width = width
        self.page.window.height = height
        self.page.window.min_width = 900
        self.page.window.min_height = 600
        self.page.padding = 16
        self.page.spacing = 12

        header = ft.Row(
            [
                ft.Row(
                    [
                        ft.Icon(ft.Icons.DOWNLOAD, size=28, color=ft.Colors.BLUE),
                        ft.Text(self.t("app_name"), size=18, weight=ft.FontWeight.BOLD),
                        ft.Text(f"v{APP_VERSION}", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                    ],
                    spacing=8,
                ),
                ft.Row(
                    [
                        self.refresh_button,
                        ft.Button(self.t("settings"), icon=ft.Icons.SETTINGS, on_click=self.open_settings),
                        self.mirror_select,
                        self.theme_button,
                        self.language_select,
                        self.login_button,
                    ],
                    spacing=8,
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        left = ft.Column(
            [
                ft.Row([ft.Text(self.t("version_list"), size=16, weight=ft.FontWeight.BOLD), self.loading], spacing=8),
                self.list_status,
                self.version_column,
            ],
            expand=True,
            width=430,
            spacing=8,
        )

        right = ft.Column(
            [
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(self.t("download_info"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                            self.info_text,
                            ft.Row([self.path_field, self.browse_path_button], spacing=8),
                            ft.Text(self.t("path_hint"), size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                            self.notes_button,
                        ],
                        spacing=10,
                    ),
                    padding=14,
                    bgcolor=ft.Colors.SURFACE,
                    border_radius=8,
                    border=ft.Border.all(1, ft.Colors.OUTLINE),
                ),
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(self.t("progress"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                            self.progress_bar,
                            self.speed_text,
                            ft.Row([self.download_button, self.pause_button, self.cancel_button], spacing=8),
                        ],
                        spacing=10,
                    ),
                    padding=14,
                    bgcolor=ft.Colors.SURFACE,
                    border_radius=8,
                    border=ft.Border.all(1, ft.Colors.OUTLINE),
                ),
            ],
            expand=True,
            spacing=12,
        )

        footer = ft.Container(
            content=self.footer_text,
            padding=ft.Padding(4, 6, 4, 0),
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
            border_radius=6,
        )
        self.root = ft.Column([header, ft.Row([left, right], expand=True, spacing=16), footer], expand=True)

    def _build_dialogs(self):
        self.settings_dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(self.t("settings")),
            content=ft.Column(
                [
                    ft.Text(self.t("general"), weight=ft.FontWeight.BOLD),
                    ft.Row(
                        [self.dir_input, ft.Button(self.t("browse"), icon=ft.Icons.FOLDER_OPEN, on_click=self.browse_download_dir)],
                        spacing=8,
                    ),
                    self.threads_input,
                    self.default_mirror_select,
                    self.update_checkbox,
                    ft.Divider(),
                    ft.Text(self.t("mirror"), weight=ft.FontWeight.BOLD),
                    self.mirror_column,
                    ft.Row([self.mirror_name_input, self.mirror_url_input], spacing=8),
                    ft.Row(
                        [
                            ft.Button(self.t("add_update"), icon=ft.Icons.ADD, on_click=self.save_mirror_from_form),
                            ft.TextButton(self.t("clear_input"), on_click=self.clear_mirror_form),
                        ],
                        spacing=8,
                    ),
                ],
                scroll=ft.ScrollMode.AUTO,
                height=480,
                spacing=8,
            ),
            actions=[
                ft.TextButton(self.t("cancel"), on_click=self.close_dialog),
                ft.Button(self.t("save"), icon=ft.Icons.SAVE, on_click=self.save_settings),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

        self.notes_markdown = ft.Markdown(
            value="",
            selectable=True,
            extension_set=ft.MarkdownExtensionSet.GITHUB_FLAVORED,
            fit_content=False,
            shrink_wrap=False,
        )
        self.notes_dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(self.t("notes")),
            content=ft.Container(
                width=860,
                content=ft.Column([self.notes_markdown], scroll=ft.ScrollMode.AUTO, height=460),
            ),
            actions=[ft.TextButton(self.t("close"), on_click=self.close_dialog)],
            actions_alignment=ft.MainAxisAlignment.END,
        )

    # ---------- 主题与语言 ----------
    def _apply_theme(self):
        modes = {"light": ft.ThemeMode.LIGHT, "dark": ft.ThemeMode.DARK, "system": ft.ThemeMode.SYSTEM}
        self.page.theme_mode = modes.get(self.theme_setting, ft.ThemeMode.SYSTEM)
        self.theme_button.icon = (
            ft.Icons.LIGHT_MODE if self.page.theme_mode == ft.ThemeMode.DARK else ft.Icons.DARK_MODE
        )
        self.page.update()

    def toggle_theme(self, e=None):
        self.theme_setting = "dark" if self.theme_setting != "dark" else "light"
        self.config.set("common.theme", self.theme_setting)
        self._apply_theme()

    def change_language(self, e):
        lang = e.control.value
        if not lang or lang == self.lang:
            return
        self.lang = lang
        self.config.set("common.language", lang)

        # 保留运行状态，重建界面文案
        saved_path = self.path_field.value
        progress = self.progress_bar.value
        selected = self.current_version
        self._init_controls()
        self._build_layout()
        self._build_dialogs()
        self._apply_theme()
        self.page.controls.clear()
        self.page.add(self.root)
        if selected:
            self.select_version(selected)
            self.path_field.value = saved_path
        self.progress_bar.value = progress
        if self.worker:
            self.refresh_download_ui()
        else:
            self.speed_text.value = self.t("no_download")
        self.render_versions()
        self.set_status(self._status_key, **self._status_kwargs)
        self.page.update()

    # ---------- GitHub OAuth（设备流程，不需要 Client Secret） ----------
    def _login_label(self):
        user = self.oauth_state.get("login")
        return self.t("logged_in", user=user) if user else self.t("github_login")

    def _update_login_button(self):
        self.login_button.content = self._login_label()
        self.login_button.icon = ft.Icons.LOGOUT if self.oauth_state.get("login") else ft.Icons.LOGIN
        self.page.update()

    def on_login_click(self, e=None):
        if self.oauth_state.get("access_token"):
            self.oauth_state = {}
            save_oauth_state({})
            self._update_login_button()
            self.snack("logout")
            self.page.run_task(self.load_versions)
            return
        self.start_oauth()

    def start_oauth(self):
        try:
            data = self._request_device_code()
        except Exception as exc:
            self.snack("oauth_failed", error=exc)
            return
        self._device_code = data.get("device_code", "")
        self._device_interval = max(1, float(data.get("interval", 5)))
        self._device_deadline = time.monotonic() + int(data.get("expires_in", 900))
        self._oauth_polling = True

        user_code = data.get("user_code", "")
        verify_url = data.get("verification_uri", "https://github.com/login/device")
        self.device_dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(self.t("oauth_device_title")),
            content=ft.Column(
                [
                    ft.Text(self.t("oauth_device_body", url=verify_url, code=user_code), selectable=True),
                    ft.Text(self.t("oauth_waiting"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                ],
                width=460,
                spacing=12,
            ),
            actions=[
                ft.TextButton(self.t("open_verify_page"), on_click=lambda e, u=verify_url: webbrowser.open(u)),
                ft.TextButton(self.t("cancel"), on_click=self.cancel_oauth),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.page.show_dialog(self.device_dialog)
        self.page.run_task(self._poll_oauth_token)

    @staticmethod
    def _request_device_code():
        response = github_request(
            "POST",
            OAUTH_DEVICE_URL,
            headers={"Accept": "application/json"},
            data={"client_id": OAUTH_CLIENT_ID, "scope": "read:user"},
        )
        response.raise_for_status()
        return response.json()

    def cancel_oauth(self, e=None):
        self._oauth_polling = False
        self.close_dialog()

    async def _poll_oauth_token(self):
        """在页面事件循环中轮询授权结果，不阻塞界面。"""
        while self._oauth_polling and time.monotonic() < self._device_deadline:
            await asyncio.sleep(self._device_interval)
            try:
                response = github_request(
                    "POST",
                    OAUTH_TOKEN_URL,
                    headers={"Accept": "application/json"},
                    data={
                        "client_id": OAUTH_CLIENT_ID,
                        "device_code": self._device_code,
                        "grant_type": OAUTH_GRANT_TYPE,
                    },
                )
                data = response.json()
            except Exception:
                continue

            token = data.get("access_token")
            if token:
                self._oauth_polling = False
                self.page.run_task(self._finish_oauth, token)
                return

            error = data.get("error")
            if error == "authorization_pending":
                continue
            if error == "slow_down":
                self._device_interval += 5
                continue
            self._oauth_polling = False
            if error == "expired_token":
                self.page.run_task(self._oauth_error, "oauth_expired")
            elif error == "access_denied":
                self.page.run_task(self._oauth_error, "oauth_denied")
            else:
                self.page.run_task(self._oauth_error, "oauth_failed", data.get("error_description", ""))
            return
        if self._oauth_polling:
            self._oauth_polling = False
            self.page.run_task(self._oauth_error, "oauth_expired")

    async def _oauth_error(self, key, detail=""):
        self.close_dialog()
        if key == "oauth_failed":
            self.snack(key, error=detail)
        else:
            self.snack(key)

    async def _finish_oauth(self, token):
        self.close_dialog()
        self.oauth_state = {"access_token": token}
        save_oauth_state(self.oauth_state)
        await self._after_login()

    @staticmethod
    def _fetch_github_user():
        headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {load_oauth_state().get('access_token', '')}",
        }
        response = github_request("GET", "https://api.github.com/user", headers=headers)
        response.raise_for_status()
        return response.json().get("login", "GitHub")

    async def _after_login(self):
        try:
            user = await asyncio.to_thread(self._fetch_github_user)
            self.oauth_state["login"] = user
            save_oauth_state(self.oauth_state)
        except Exception:
            pass
        self._update_login_button()
        self.snack("oauth_success")
        await self.load_versions()

    # ---------- 生命周期与工具 ----------
    async def on_startup(self):
        await self.load_versions()
        if self.config.get("common.check_update_on_startup", True):
            await self.check_updates()

    async def _ui_poller(self):
        while True:
            self.refresh_download_ui()
            await asyncio.sleep(0.2)

    def close_dialog(self, e=None):
        self.page.pop_dialog()
        self.page.update()

    def snack(self, key, **kwargs):
        self.page.show_dialog(ft.SnackBar(content=ft.Text(self.t(key, **kwargs))))

    def set_status(self, key, **kwargs):
        self._status_key = key
        self._status_kwargs = kwargs
        text = self.t(key, **kwargs)
        self.list_status.value = text
        self.footer_text.value = text
        self.page.update()

    @staticmethod
    def open_file_folder(path):
        folder = os.path.dirname(os.path.abspath(path))
        try:
            if sys.platform == "win32":
                os.startfile(folder)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", folder])
            else:
                subprocess.Popen(["xdg-open", folder])
        except Exception as exc:
            print(f"无法打开文件夹: {exc}")

    # ---------- 版本列表 ----------
    async def load_versions(self, e=None):
        self.refresh_button.disabled = True
        self.loading.visible = True
        self.set_status("loading_versions")
        try:
            data = await asyncio.to_thread(self.versions.get_versions)
            self.mc_versions = data or {}
            self.render_versions()
            if self.versions.using_cache:
                self.set_status("using_cache")
            else:
                self.set_status("versions_loaded", n=len(self.mc_versions))
        except Exception as exc:
            self.snack("load_failed", error=exc)
            self.set_status("load_failed", error=exc)
        finally:
            self.refresh_button.disabled = False
            self.loading.visible = False
            self.page.update()

    def render_versions(self):
        self.version_column.controls.clear()
        if not self.mc_versions:
            self.version_column.controls.append(ft.Text(self.t("no_versions"), color=ft.Colors.ON_SURFACE_VARIANT))
            self.page.update()
            return

        def sort_key(name):
            return [int(p) for p in re.findall(r"\d+", name)]

        for mc_version in sorted(self.mc_versions, key=sort_key, reverse=True):
            rows = [self._version_row(v) for v in self.mc_versions[mc_version]]
            self.version_column.controls.append(
                ft.ExpansionTile(title=ft.Text(f"Minecraft {mc_version}"), controls=rows, expanded=True)
            )
        self.page.update()

    def _version_row(self, version):
        date = version["published_at"].split("T")[0] if version["published_at"] else self.t("unknown")
        type_key, type_color = version_type(version)

        async def open_notes(e):
            await self.show_notes(version)

        async def copy_link(e):
            await self.copy_url(version)

        return ft.ListTile(
            title=ft.Text(f"{version['tag_name']}  [{self.t(type_key)}]", size=13, color=type_color),
            subtitle=ft.Text(
                f"{format_size(version['file_size'])} · {date}",
                size=11,
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            trailing=ft.Row(
                [
                    ft.IconButton(ft.Icons.ARTICLE, tooltip=self.t("notes"), on_click=open_notes),
                    ft.IconButton(ft.Icons.CONTENT_COPY, tooltip=self.t("copy_link"), on_click=copy_link),
                ],
                width=90,
            ),
            on_click=lambda e, v=version: self.select_version(v),
        )

    def select_version(self, version):
        self.current_version = version
        date = version["published_at"].split("T")[0] if version["published_at"] else self.t("unknown")
        self.info_text.value = (
            f"{self.t('selected_version')}: {version['tag_name']}\n"
            f"{self.t('file_name')}: {version['file_name']}\n"
            f"{self.t('file_size')}: {format_size(version['file_size'])}\n"
            f"{self.t('published_at')}: {date}"
        )
        self.notes_button.disabled = False
        self.download_button.disabled = False
        self.path_field.disabled = False
        self.browse_path_button.disabled = False

        self.save_path = os.path.join(self.config.get_download_dir(), version["file_name"])
        self.path_field.value = self.save_path
        self.set_status("selected", tag=version["tag_name"])

    def on_mirror_changed(self, e):
        mirror = e.control.value
        if not mirror:
            return
        self.versions.set_mirror(mirror)
        self.config.set("common.mirror", mirror)
        self.set_status("mirror_changed", mirror=mirror)

    # ---------- 更新日志 / 更新检查 ----------
    async def show_notes(self, version):
        self.notes_dialog.title = ft.Text(self.t("notes_title", tag=version["tag_name"]))
        self.notes_markdown.value = self.t("notes_loading")
        self.page.show_dialog(self.notes_dialog)
        notes = await asyncio.to_thread(self.versions.get_release_notes, version["tag_name"])
        self.notes_markdown.value = notes or self.t("no_notes")
        self.page.update()

    async def show_current_notes(self, e=None):
        if self.current_version:
            await self.show_notes(self.current_version)

    async def copy_url(self, version):
        await self.clipboard.set(version["download_url"])
        self.snack("copied")

    async def check_updates(self):
        try:
            data = await asyncio.to_thread(self._fetch_latest_release)
            latest = (data or {}).get("tag_name", "").lstrip("v")
            if latest and self._is_newer(latest, APP_VERSION):
                self._show_update_dialog(latest, data.get("html_url", ""))
                self.set_status("new_version_found", latest=latest)
            else:
                self.set_status("up_to_date")
        except Exception as exc:
            self.set_status("update_failed", error=exc)

    @staticmethod
    def _fetch_latest_release():
        response = requests.get(UPDATE_CHECK_URL, headers=github_headers(), verify=False, timeout=15)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def _is_newer(latest, current):
        try:
            return [int(p) for p in re.findall(r"\d+", latest)] > [
                int(p) for p in re.findall(r"\d+", current)
            ]
        except ValueError:
            return True

    def _show_update_dialog(self, latest, url):
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(self.t("update_title")),
            content=ft.Text(self.t("update_body", latest=latest, current=APP_VERSION)),
            actions=[
                ft.TextButton(self.t("later"), on_click=self.close_dialog),
                ft.Button(self.t("go_download"), icon=ft.Icons.OPEN_IN_NEW, on_click=lambda e, u=url: (self.close_dialog(), webbrowser.open(u))),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.page.show_dialog(dialog)

    # ---------- 文件对话框 ----------
    async def browse_save_path(self, e=None):
        current = self.path_field.value or self.config.get_download_dir()
        folder = os.path.dirname(os.path.abspath(current)) if os.path.isabs(current) else self.config.get_download_dir()
        path = await self.file_picker.save_file(
            dialog_title=self.t("choose_save"),
            file_name=os.path.basename(current),
            initial_directory=folder,
            file_type=ft.FilePickerFileType.CUSTOM,
            allowed_extensions=["zip", "mrpack"],
        )
        if path:
            self.path_field.value = path
            self.save_path = path
            self.page.update()

    async def browse_download_dir(self, e=None):
        path = await self.file_picker.get_directory_path(
            dialog_title=self.t("choose_dir"),
            initial_directory=self.dir_input.value or self.config.get_download_dir(),
        )
        if path:
            self.dir_input.value = path
            self.page.update()

    # ---------- 下载控制 ----------
    def start_download(self, e=None):
        if not self.current_version:
            self.snack("choose_first")
            return
        path = (self.path_field.value or "").strip()
        if not path:
            self.snack("path_required")
            return
        self.save_path = path
        if os.path.exists(path):
            self._confirm_overwrite(path)
        else:
            self._start_download(path)

    def _confirm_overwrite(self, path):
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(self.t("file_exists")),
            content=ft.Text(self.t("overwrite_q", path=path)),
            actions=[
                ft.TextButton(self.t("cancel"), on_click=self.close_dialog),
                ft.Button(self.t("overwrite"), on_click=lambda e, p=path: (self.close_dialog(), self._start_download(p))),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.page.show_dialog(dialog)

    def _start_download(self, path):
        url = self.mirrors.get_mirror_url(self.current_version["download_url"], self.mirror_select.value)
        threads = int(self.config.get("common.max_threads", 4) or 4)
        self.worker = DownloadWorker(url, path, threads)
        self._download_finalized = False
        self.worker.start()

        self.progress_bar.value = 0
        self.speed_text.value = self.t("preparing")
        self.download_button.disabled = True
        self.pause_button.disabled = False
        self.pause_button.content = self.t("pause")
        self.cancel_button.disabled = False
        self.set_status("downloading", tag=self.current_version["tag_name"])

    def toggle_pause(self, e=None):
        if not self.worker:
            return
        if self.worker.state.status == "downloading":
            self.worker.pause()
            self.set_status("paused_status")
        elif self.worker.state.status == "paused":
            self.worker.resume()
            self.set_status("resumed_status")

    def cancel_download(self, e=None):
        if not self.worker:
            return
        self.worker.stop()
        self.set_status("cancelled_status")
        self._finalize_download("cancelled")

    def refresh_download_ui(self):
        worker = self.worker
        if not worker:
            return
        state = worker.state
        self.progress_bar.value = round((state.downloaded / state.total * 100) / 100, 4) if state.total else 0

        if state.status == "downloading":
            self.speed_text.value = self.t(
                "speed_info",
                speed=state.speed,
                done=format_size(state.downloaded),
                total=format_size(state.total),
            )
            self.pause_button.content = self.t("pause")
            self.pause_button.disabled = False
        elif state.status == "paused":
            self.speed_text.value = self.t(
                "paused_info", done=format_size(state.downloaded), total=format_size(state.total)
            )
            self.pause_button.content = self.t("resume")
        elif state.status in ("done", "error", "cancelled"):
            self._finalize_download(state.status)

        self.page.update()

    def _finalize_download(self, status):
        if self._download_finalized:
            return
        self._download_finalized = True
        state = self.worker.state
        self.pause_button.disabled = True
        self.cancel_button.disabled = True
        self.download_button.disabled = False

        if status == "done":
            self.progress_bar.value = 1
            self.speed_text.value = self.t("download_finished")
            self.set_status("download_finished_path", path=self.save_path)
            self._show_download_done_dialog(self.save_path)
        elif status == "error":
            self.speed_text.value = self.t("download_error_status", error=state.error[:60])
            self.set_status("download_failed", error=state.error)
            self.snack("download_failed", error=state.error)
        else:
            self.speed_text.value = self.t("cancelled")
            self.set_status("cancelled_status")

    def _show_download_done_dialog(self, path):
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(self.t("download_finished")),
            content=ft.Text(self.t("done_body", path=path)),
            actions=[
                ft.TextButton(self.t("close"), on_click=self.close_dialog),
                ft.Button(self.t("open_folder"), icon=ft.Icons.FOLDER_OPEN,
                          on_click=lambda e, p=path: (self.close_dialog(), self.open_file_folder(p))),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.page.show_dialog(dialog)

    # ---------- 设置 ----------
    def open_settings(self, e=None):
        self.dir_input.value = self.config.get_download_dir()
        self.threads_input.value = str(self.config.get("common.max_threads", 4))
        names = self.mirrors.get_mirror_names()
        current = self.config.get("common.mirror", "GitHub")
        self.default_mirror_select.options = [ft.DropdownOption(key=n, text=n) for n in names]
        self.default_mirror_select.value = current if current in names else (names[0] if names else None)
        self.update_checkbox.value = bool(self.config.get("common.check_update_on_startup", True))
        self.refresh_mirror_table()
        self.page.show_dialog(self.settings_dialog)
        self.page.update()

    def save_settings(self, e=None):
        try:
            threads = max(1, min(64, int(self.threads_input.value or 4)))
        except ValueError:
            threads = 4
        self.config.set("common.download_dir", (self.dir_input.value or "").strip())
        self.config.set("common.max_threads", threads)
        self.config.set("common.mirror", self.default_mirror_select.value)
        self.config.set("common.check_update_on_startup", bool(self.update_checkbox.value))
        self.versions.set_mirror(self.default_mirror_select.value)

        names = self.mirrors.get_mirror_names()
        self.mirror_select.options = [ft.DropdownOption(key=n, text=n) for n in names]
        self.mirror_select.value = self.default_mirror_select.value
        self.close_dialog()
        self.snack("settings_saved")
        self.set_status("settings_saved")

    def refresh_mirror_table(self):
        self.mirror_column.controls.clear()
        for name, url in self.config.get_mirrors().items():
            self.mirror_column.controls.append(
                ft.Row(
                    [
                        ft.Text(name, width=120),
                        ft.Text(url or self.t("direct"), expand=True, color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.IconButton(ft.Icons.EDIT, tooltip=self.t("edit"),
                                      on_click=lambda e, n=name, u=url: self.fill_mirror_form(n, u)),
                        ft.IconButton(ft.Icons.DELETE, tooltip=self.t("delete"), icon_color=ft.Colors.RED,
                                      on_click=lambda e, n=name: self.delete_mirror(n)),
                    ],
                    spacing=4,
                )
            )
        self.page.update()

    def fill_mirror_form(self, name, url):
        self._editing_mirror = name
        self.mirror_name_input.value = name
        self.mirror_url_input.value = url
        self.page.update()

    def clear_mirror_form(self, e=None):
        self._editing_mirror = None
        self.mirror_name_input.value = ""
        self.mirror_url_input.value = ""
        self.page.update()

    def save_mirror_from_form(self, e=None):
        name = (self.mirror_name_input.value or "").strip()
        url = (self.mirror_url_input.value or "").strip()
        if not name:
            self.snack("name_required")
            return
        if self._editing_mirror and self._editing_mirror != name:
            self.mirrors.remove_mirror(self._editing_mirror)
        if not self.mirrors.add_mirror(name, url):
            self.snack("save_failed")
            return
        self._editing_mirror = None
        self.clear_mirror_form()
        self.refresh_mirror_table()
        names = self.mirrors.get_mirror_names()
        self.mirror_select.options = [ft.DropdownOption(key=n, text=n) for n in names]
        self.default_mirror_select.options = [ft.DropdownOption(key=n, text=n) for n in names]
        self.snack("mirror_saved")

    def delete_mirror(self, name):
        self.mirrors.remove_mirror(name)
        self.refresh_mirror_table()
        names = self.mirrors.get_mirror_names()
        self.mirror_select.options = [ft.DropdownOption(key=n, text=n) for n in names]
        self.default_mirror_select.options = [ft.DropdownOption(key=n, text=n) for n in names]
        if self.default_mirror_select.value not in names:
            self.default_mirror_select.value = names[0] if names else None
        if self.mirror_select.value not in names:
            self.mirror_select.value = self.default_mirror_select.value
        self.snack("mirror_deleted")


def main(page: ft.Page):
    ModpackApp(page)


if __name__ == "__main__":
    ft.run(main)
