import subprocess
import threading

from AppKit import NSPasteboard, NSPasteboardItem, NSStringPboardType
from config import settings


def write(text: str, restore_delay: float | None = None):
    if restore_delay is None:
        restore_delay = settings.clipboard_restore_delay
    backup_clipboard = get_clipboard_backup()
    set_clipboard_text(text)

    subprocess.run(
        [
            "osascript",
            "-e",
            'tell application "System Events" to keystroke "v" using {command down}',
        ],
        check=True,
    )
    threading.Timer(restore_delay, restore_clipboard, args=[backup_clipboard]).start()

def get_clipboard_backup():
    pb = NSPasteboard.generalPasteboard()
    items = pb.pasteboardItems() or []
    if not items:
        return []

    backup = []
    for item in items:
        item_backup = {}
        for data_type in item.types():
            data = item.dataForType_(data_type)
            if data is not None:
                item_backup[data_type] = data
        backup.append(item_backup)

    return backup


def set_clipboard_text(text: str):
    pb = NSPasteboard.generalPasteboard()
    pb.clearContents()
    pb.setString_forType_(text, NSStringPboardType)


def restore_clipboard(backup):
    pb = NSPasteboard.generalPasteboard()

    if not backup:
        pb.clearContents()
        return

    pb.clearContents()

    new_items = []
    for item_backup in backup:
        pb_item = NSPasteboardItem.alloc().init()
        for data_type, data in item_backup.items():
            pb_item.setData_forType_(data, data_type)
        new_items.append(pb_item)

    pb.writeObjects_(new_items)
