import subprocess
import threading

from AppKit import NSPasteboard, NSPasteboardItem, NSStringPboardType

def write(text: str, restore_delay: float = 0.3):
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

    # Paste happens asynchronously in the target app, so restore the clipboard
    # shortly after we trigger Cmd-V instead of immediately after osascript exits.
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

    # If the clipboard was originally empty, restoring it means clearing out the
    # temporary paste contents we placed there.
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
