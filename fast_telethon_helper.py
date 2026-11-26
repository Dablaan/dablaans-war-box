import math
import asyncio
from telethon import utils
from telethon.tl import functions

CHUNK_SIZE = 512 * 1024  # 512 KB (Must always be power of 2 / multiple of 1024 for MTProto)

async def fast_download_file(client, location, dest_path, file_size, workers=4, progress_callback=None):
    """
    Downloads a Telegram file using multiple concurrent workers on the file's DC,
    achieving 10-15 MB/s transfer speeds.
    """
    dc_id, input_loc = utils.get_input_location(location)
    part_path = dest_path.with_suffix(dest_path.suffix + ".part")

    # Allocate file size on disk
    with open(part_path, "wb") as f:
        f.seek(file_size - 1)
        f.write(b"\0")

    senders = []
    try:
        for _ in range(workers):
            s = await client._borrow_exported_sender(dc_id)
            senders.append(s)
    except Exception as e:
        for s in senders:
            try:
                await client._return_exported_sender(s)
            except Exception:
                pass
        return await fallback_iter_download(client, location, dest_path, file_size, progress_callback)

    total_chunks = math.ceil(file_size / CHUNK_SIZE)
    queue = asyncio.Queue()
    for i in range(total_chunks):
        queue.put_nowait(i)

    downloaded = 0
    lock = asyncio.Lock()
    f_out = open(part_path, "r+b")
    has_error = False

    async def worker(sender):
        nonlocal downloaded, has_error
        while not queue.empty() and not has_error:
            try:
                part = queue.get_nowait()
            except asyncio.QueueEmpty:
                break

            offset = part * CHUNK_SIZE
            # MTProto requires limit to be multiple of 1024 (<= 512KB). Always pass CHUNK_SIZE!
            req = functions.upload.GetFileRequest(input_loc, offset=offset, limit=CHUNK_SIZE)

            res = None
            for attempt in range(5):
                try:
                    res = await sender.send(req)
                    break
                except Exception as ex:
                    await asyncio.sleep(1 + attempt)

            if res and hasattr(res, "bytes"):
                async with lock:
                    f_out.seek(offset)
                    f_out.write(res.bytes)
                    downloaded += len(res.bytes)
                if progress_callback:
                    progress_callback(downloaded, file_size)
            else:
                has_error = True

            queue.task_done()

    try:
        tasks = [asyncio.create_task(worker(s)) for s in senders]
        await asyncio.gather(*tasks)
    finally:
        f_out.close()
        for s in senders:
            try:
                await client._return_exported_sender(s)
            except Exception:
                pass

    if has_error or downloaded < file_size:
        if part_path.exists():
            part_path.unlink()
        return await fallback_iter_download(client, location, dest_path, file_size, progress_callback)

    if part_path.exists():
        if dest_path.exists():
            dest_path.unlink()
        part_path.rename(dest_path)
    return True

async def fallback_iter_download(client, location, dest_path, file_size, progress_callback=None):
    part_path = dest_path.with_suffix(dest_path.suffix + ".part")
    downloaded = 0
    with open(part_path, "wb") as f:
        async for chunk in client.iter_download(location, chunk_size=CHUNK_SIZE, request_size=CHUNK_SIZE):
            f.write(chunk)
            downloaded += len(chunk)
            if progress_callback:
                progress_callback(downloaded, file_size)

    if part_path.exists():
        if dest_path.exists():
            dest_path.unlink()
        part_path.rename(dest_path)
    return True
