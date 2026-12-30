const { app, BrowserWindow, ipcMain, nativeImage, screen, Tray, Menu } = require("electron");
const { spawn } = require("child_process");
const fs = require("fs");
const path = require("path");

let overlayWindow;
let tray;
let worker;
let workerBuffer = "";
let positionSaveTimer;

const projectRoot = path.resolve(__dirname, "../..");
const positionPath = path.join(app.getPath("userData"), "overlay-position.json");

function sendWorkerCommand(message) {
  if (worker && !worker.killed) {
    worker.stdin.write(`${JSON.stringify(message)}\n`);
  }
}

function emitWorkerEvent(message) {
  if (overlayWindow && !overlayWindow.isDestroyed()) {
    overlayWindow.webContents.send("worker-event", message);
  }
}

function startWorker() {
  const pythonCandidates = [
    process.env.YAP_PYTHON,
    path.join(projectRoot, "venv", "bin", "python"),
    path.join(projectRoot, ".venv", "bin", "python"),
  ].filter(Boolean);
  const python = pythonCandidates.find((candidate) => fs.existsSync(candidate)) || "python3";
  worker = spawn(python, [path.join(projectRoot, "worker.py")], {
    cwd: projectRoot,
    stdio: ["pipe", "pipe", "pipe"],
    env: { ...process.env, PYTHONUNBUFFERED: "1" },
  });

  worker.stdout.on("data", (chunk) => {
    workerBuffer += chunk.toString();
    const lines = workerBuffer.split("\n");
    workerBuffer = lines.pop() || "";
    for (const line of lines) {
      if (!line.trim()) continue;
      try {
        emitWorkerEvent(JSON.parse(line));
      } catch (error) {
        emitWorkerEvent({ type: "error", message: `Invalid worker response: ${error}` });
      }
    }
  });

  worker.stderr.on("data", (chunk) => {
    console.error(`[python] ${chunk.toString().trimEnd()}`);
  });

  worker.on("error", (error) => {
    emitWorkerEvent({ type: "error", message: `Could not start Python worker: ${error.message}` });
  });

  worker.on("exit", (code) => {
    if (code !== 0 && !app.isQuitting) {
      emitWorkerEvent({ type: "error", message: `Python worker exited with code ${code}.` });
    }
  });
}

function readPosition() {
  try {
    return JSON.parse(fs.readFileSync(positionPath, "utf8"));
  } catch {
    const area = screen.getPrimaryDisplay().workArea;
    return { x: area.x + area.width - 430 - 28, y: area.y + area.height - 300 - 28 };
  }
}

function savePosition(x, y) {
  clearTimeout(positionSaveTimer);
  positionSaveTimer = setTimeout(() => {
    fs.mkdirSync(path.dirname(positionPath), { recursive: true });
    fs.writeFileSync(positionPath, JSON.stringify({ x, y }));
  }, 250);
}

function makeTrayIcon() {
  const svg = encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24"><path fill="white" d="M12 14a3 3 0 0 0 3-3V5a3 3 0 0 0-6 0v6a3 3 0 0 0 3 3m5.3-3a5.3 5.3 0 0 1-10.6 0H5a7 7 0 0 0 6 6.92V21H9v2h6v-2h-2v-3.08A7 7 0 0 0 19 11z"/></svg>',
  );
  return nativeImage.createFromDataURL(`data:image/svg+xml;charset=utf-8,${svg}`);
}

function createOverlayWindow() {
  overlayWindow = new BrowserWindow({
    width: 430,
    height: 300,
    x: readPosition().x,
    y: readPosition().y,
    show: false,
    frame: false,
    transparent: true,
    resizable: false,
    movable: true,
    skipTaskbar: true,
    hasShadow: true,
    backgroundColor: "#00000000",
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs"),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  overlayWindow.setAlwaysOnTop(true, "floating");
  overlayWindow.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });
  overlayWindow.on("moved", () => {
    const [x, y] = overlayWindow.getPosition();
    savePosition(x, y);
  });
  overlayWindow.on("closed", () => {
    overlayWindow = null;
  });

  const devUrl = process.env.ELECTRON_RENDERER_URL || "http://127.0.0.1:5173";
  if (!app.isPackaged) {
    overlayWindow.loadURL(devUrl);
  } else {
    overlayWindow.loadFile(path.join(__dirname, "../dist/index.html"));
  }
  overlayWindow.webContents.once("did-finish-load", () => {
    startWorker();
    overlayWindow.showInactive();
  });
}

function createTray() {
  tray = new Tray(makeTrayIcon());
  tray.setToolTip("Yap Scribe");
  tray.setContextMenu(Menu.buildFromTemplate([
    { label: "Show Yap Scribe", click: () => overlayWindow?.showInactive() },
    { label: "Reset overlay position", click: () => {
      const position = readPosition();
      overlayWindow?.setPosition(position.x, position.y);
    } },
    { type: "separator" },
    { label: "Quit", click: () => app.quit() },
  ]));
  tray.on("click", () => overlayWindow?.showInactive());
}

app.whenReady().then(() => {
  app.isQuitting = false;
  app.on("before-quit", () => {
    app.isQuitting = true;
    sendWorkerCommand({ command: "shutdown" });
  });
  createOverlayWindow();
  createTray();
});

ipcMain.on("worker-command", (_event, message) => sendWorkerCommand(message));
ipcMain.on("window-hide-overlay", () => overlayWindow?.hide());
ipcMain.on("window-save-position", (_event, position) => savePosition(position.x, position.y));
ipcMain.on("window-reset-position", () => {
  const area = screen.getPrimaryDisplay().workArea;
  overlayWindow?.setPosition(area.x + area.width - 430 - 28, area.y + area.height - 300 - 28);
});
ipcMain.on("app-quit", () => app.quit());

app.on("window-all-closed", (event) => event.preventDefault());
