import asyncio
from pathlib import Path
from urllib.parse import urlparse

import yt_dlp


MAX_FILE_SIZE = 45 * 1024 * 1024
MAX_ITEMS = 10

ALLOWED_DOMAINS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "youtu.be",
    "instagram.com",
    "www.instagram.com",
}


class DownloadError(Exception):
    pass


def is_supported_url(url: str) -> bool:
    try:
        parsed = urlparse(url.strip())

        return (
            parsed.scheme == "https"
            and parsed.hostname is not None
            and parsed.hostname.lower() in ALLOWED_DOMAINS
            and parsed.port in (None, 443)
        )

    except ValueError:
        return False


def download_sync(url: str, folder: str) -> list[Path]:
    output_dir = Path(folder)
    output_dir.mkdir(parents=True, exist_ok=True)

    options = {
        "format": "best[height<=720]/best",

        "outtmpl": str(
            output_dir / "%(id)s.%(ext)s"
        ),

        "noplaylist": True,
        "playlistend": MAX_ITEMS,

        "max_filesize": MAX_FILE_SIZE,

        "socket_timeout": 30,
        "retries": 2,
        "fragment_retries": 2,

        "quiet": True,
        "no_warnings": True,
        "cachedir": False,

        "overwrites": False,
        "restrictfilenames": True,
        "windowsfilenames": True,
    }

    try:
        with yt_dlp.YoutubeDL(options) as downloader:
            downloader.download([url])

        allowed_extensions = {
            ".mp4",
            ".m4v",
            ".mov",
            ".webm",
            ".jpg",
            ".jpeg",
            ".png",
            ".webp",
        }

        files = sorted(
            (
                path
                for path in output_dir.iterdir()
                if path.is_file()
                and path.suffix.lower() in allowed_extensions
            ),
            key=lambda path: path.name,
        )

        valid_files = []

        for file in files:
            try:
                size = file.stat().st_size

                if size == 0:
                    file.unlink(missing_ok=True)
                    continue

                if size > MAX_FILE_SIZE:
                    file.unlink(missing_ok=True)
                    continue

                valid_files.append(file)

            except OSError:
                continue

        if not valid_files:
            raise DownloadError(
                "محتوایی دریافت نشد یا حجم آن بیش از حد مجاز بود."
            )

        return valid_files[:MAX_ITEMS]

    except DownloadError:
        raise

    except Exception as error:
        raise DownloadError(
            "دانلود انجام نشد. ممکن است لینک خصوصی، "
            "نامعتبر یا موقتاً غیرقابل‌دسترسی باشد."
        ) from error


async def download_media(
    url: str,
    folder: str,
) -> list[Path]:

    return await asyncio.to_thread(
        download_sync,
        url,
        folder,
    )