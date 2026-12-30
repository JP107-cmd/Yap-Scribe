const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("yapScribe", {
  sendWorkerCommand: (message) => ipcRenderer.send("worker-command", message),
  onWorkerEvent: (callback) => {
    const listener = (_event, message) => callback(message);
    ipcRenderer.on("worker-event", listener);
    return () => ipcRenderer.removeListener("worker-event", listener);
  },
  hideOverlay: () => ipcRenderer.send("window-hide-overlay"),
  quit: () => ipcRenderer.send("app-quit"),
  resetPosition: () => ipcRenderer.send("window-reset-position"),
  savePosition: (x, y) => ipcRenderer.send("window-save-position", { x, y }),
});
