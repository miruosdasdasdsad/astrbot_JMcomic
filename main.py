import asyncio
import os
import shutil
import tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import jmcomic
from astrbot.api import logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.star import Context, Star
from astrbot.core.message.components import File

_download_executor = ThreadPoolExecutor(max_workers=3)


class Main(Star):
    def __init__(self, context: Context) -> None:
        super().__init__(context)
        self._plugin_dir = Path(__file__).parent
        self._cache_dir = self._plugin_dir / "downloads"
        self._cache_dir.mkdir(exist_ok=True)

    # ── 配置读取 ────────────────────────────────────────────

    def _build_option(self, tmpdir: str) -> jmcomic.JmOption:
        """构建 jmcomic option。
        优先级：option.yml > 默认配置。
        额外从 cookies.txt 读取 Cookie（避免 YAML 特殊字符问题）。
        """

        # 1. 读取 option.yml（如有），否则用默认配置
        user_config = self._plugin_dir / "option.yml"
        if user_config.exists():
            option = jmcomic.create_option_by_file(str(user_config))
        else:
            option = jmcomic.create_option_by_str(
                "dir_rule:\n"
                f"    base_dir: {tmpdir}\n"
                "download:\n"
                "    image:\n"
                "        suffix: .jpg\n"
            )

        # 2. 覆盖下载目录为临时目录
        option.dir_rule.base_dir = tmpdir

        # 3. 从 cookies.txt 读取 Cookie，以 header 方式注入
        cookie_file = self._plugin_dir / "cookies.txt"
        if cookie_file.exists():
            cookie_str = cookie_file.read_text(encoding="utf-8").strip()
            if cookie_str:
                meta = option.client.postman.meta_data.src_dict
                if meta.get("headers") is None:
                    meta["headers"] = {}
                meta["headers"]["Cookie"] = cookie_str

        return option

    # ── 命令处理 ────────────────────────────────────────────

    @filter.command("JM")
    async def jm_download(self, event: AstrMessageEvent, album_id: str):
        """下载禁漫本子并发送 PDF。用法: /JM <车号>"""
        logger.info(f"JM 插件收到下载请求: {album_id}")
        yield event.plain_result(f"⏳ 正在获取本子 {album_id}，请稍候...")

        loop = asyncio.get_running_loop()

        try:
            pdf_path = await loop.run_in_executor(
                _download_executor,
                lambda: self._download_and_export_pdf(album_id),
            )
        except Exception as e:
            logger.error(f"JM 下载失败: {e}")
            yield event.plain_result(f"❌ 下载失败：{e}")
            return

        if pdf_path is None:
            yield event.plain_result("❌ PDF 生成失败，请检查日志。")
            return

        pdf_path = Path(pdf_path)
        file_uri = pdf_path.as_uri()
        file_name = pdf_path.name

        try:
            yield event.chain_result([File(name=file_name, file=file_uri)])
            yield event.plain_result(f"✅ 下载完成：{file_name}")
        except Exception as e:
            logger.error(f"JM 发送文件失败: {e}")
            yield event.plain_result(f"❌ 发送文件失败：{e}")
        # 文件永久保留在 downloads 目录，不再自动删除
        # finally:
        #     try:
        #         pdf_path.unlink(missing_ok=True)
        #     except Exception:
        #         pass

    # ── 下载逻辑 (子线程) ────────────────────────────────────

    def _download_and_export_pdf(self, album_id: str) -> str | None:
        tmpdir = tempfile.mkdtemp(prefix="jmcomic_")
        try:
            option = self._build_option(tmpdir)

            album, downloader = jmcomic.download_album(
                album_id,
                option=option,
                extra=jmcomic.Feature.export_pdf(pdf_dir=tmpdir),
            )

            pdf_files = sorted(
                Path(tmpdir).rglob("*.pdf"),
                key=lambda p: p.stat().st_size,
                reverse=True,
            )
            if not pdf_files:
                return None

            dst = self._cache_dir / pdf_files[0].name
            shutil.copy2(pdf_files[0], dst)
            return str(dst)
        finally:
            try:
                shutil.rmtree(tmpdir, ignore_errors=True)
            except Exception:
                pass

    async def terminate(self):
        """插件卸载时清理线程池"""
        _download_executor.shutdown(wait=False)
