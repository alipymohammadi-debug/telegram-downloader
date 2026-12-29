import logging
import shutil
import tempfile

from pathlib import Path

from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message,
    FSInputFile,
    InputMediaPhoto,
    InputMediaVideo,
)

from services.downloader import (
    download_media,
    is_supported_url,
    DownloadError,
)


router = Router()

logger = logging.getLogger(__name__)


IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
}

VIDEO_EXTENSIONS = {
    ".mp4",
    ".m4v",
    ".mov",
    ".webm",
}


@router.message(CommandStart())
async def start_handler(message: Message):

    await message.answer(
        "سلام! 👋\n\n"
        "به ربات دانلودر خوش آمدی.\n\n"
        "لینک محتوای عمومی و مجاز از "
        "Instagram یا YouTube را بفرست.\n\n"
        "قابلیت‌ها:\n"
        "📹 دانلود ویدئو\n"
        "🖼 دانلود عکس\n"
        "📚 دریافت پست‌های چنداسلایدی\n"
        "🎬 ارسال آلبوم ویدئو و عکس"
    )


@router.message(Command("help"))
async def help_handler(message: Message):

    await message.answer(
        "راهنمای ربات:\n\n"
        "۱. لینک Instagram یا YouTube را بفرست.\n"
        "۲. منتظر دریافت محتوا بمان.\n"
        "۳. فایل یا آلبوم برایت ارسال می‌شود.\n\n"
        "فقط محتوای عمومی و مجاز پشتیبانی می‌شود."
    )


def is_image(file: Path) -> bool:
    return file.suffix.lower() in IMAGE_EXTENSIONS


def is_video(file: Path) -> bool:
    return file.suffix.lower() in VIDEO_EXTENSIONS


async def send_single_file(
    message: Message,
    file: Path,
    caption: str = "",
):

    document = FSInputFile(file)

    if is_image(file):

        await message.answer_photo(
            photo=document,
            caption=caption or None,
        )

    elif is_video(file):

        await message.answer_video(
            video=document,
            caption=caption or None,
            supports_streaming=True,
        )

    else:

        await message.answer_document(
            document=document,
            caption=caption or None,
        )


async def send_media_files(
    message: Message,
    files: list[Path],
    title: str,
):

    if not files:
        raise DownloadError("فایلی برای ارسال وجود ندارد.")

    # اگر فقط یک فایل داریم
    if len(files) == 1:

        await send_single_file(
            message,
            files[0],
            title[:900],
        )

        return

    # اگر همه فایل‌ها عکس یا ویدئو باشند،
    # آن‌ها را در قالب آلبوم ارسال می‌کنیم.

    all_media = all(
        is_image(file) or is_video(file)
        for file in files
    )

    if all_media:

        # تلگرام در هر آلبوم حداکثر ۱۰ مورد می‌پذیرد.
        for start in range(0, len(files), 10):

            batch = files[start:start + 10]

            # آلبوم باید حداقل دو مورد داشته باشد.
            if len(batch) == 1:

                await send_single_file(
                    message,
                    batch[0],
                )

                continue

            media = []

            for index, file in enumerate(batch):

                caption = (
                    title[:900]
                    if start == 0 and index == 0
                    else None
                )

                document = FSInputFile(file)

                if is_image(file):

                    item = InputMediaPhoto(
                        media=document,
                        caption=caption,
                    )

                else:

                    item = InputMediaVideo(
                        media=document,
                        caption=caption,
                        supports_streaming=True,
                    )

                media.append(item)

            await message.bot.send_media_group(
                chat_id=message.chat.id,
                media=media,
                reply_to_message_id=message.message_id,
            )

    else:

        # اگر فایل غیرعکس یا غیر ویدئو وجود داشته باشد،
        # فایل‌ها را جداگانه ارسال می‌کنیم.

        for index, file in enumerate(files):

            caption = title[:900] if index == 0 else ""

            await send_single_file(
                message,
                file,
                caption,
            )


@router.message(F.text)
async def download_handler(message: Message):

    url = message.text.strip()

    if not is_supported_url(url):

        await message.answer(
            "لطفاً یک لینک HTTPS معتبر از "
            "Instagram یا YouTube ارسال کن."
        )

        return

    status = await message.answer(
        "⏳ لینک دریافت شد؛ در حال بررسی و دانلود..."
    )

    folder = tempfile.mkdtemp(
        prefix="telegram_downloader_"
    )

    try:

        files = await download_media(
            url,
            folder,
        )

        await status.edit_text(
            "📤 دانلود انجام شد؛ در حال ارسال فایل‌ها..."
        )

        await send_media_files(
            message,
            files,
            "دانلود با موفقیت انجام شد ✅",
        )

        await status.delete()

    except DownloadError as error:

        await status.edit_text(
            f"❌ {error}"
        )

    except Exception:

        logger.exception(
            "Unexpected error while processing download"
        )

        try:
            await status.edit_text(
                "❌ هنگام ارسال یا پردازش محتوا خطایی رخ داد."
            )

        except Exception:
            pass

    finally:

        shutil.rmtree(
            folder,
            ignore_errors=True,
        )


@router.message()
async def unsupported_handler(message: Message):

    await message.answer(
        "لطفاً لینک را به‌صورت پیام متنی ارسال کن."
    )