const { app, BrowserWindow, dialog } = require("electron");
const { spawn } = require("node:child_process");
const path = require("node:path");
const fs = require("node:fs");
const { matchesBackend } = require("./backend-target.cjs");

app.setName("Mascot AI Studio");
const root = path.resolve(__dirname, "../..");
const workspace = path.resolve(root, process.env.MASCOT_WORKSPACE || "workspace");
const url = "http://127.0.0.1:8765";
let backend;
let mainWindow;

async function waitForBackend() {
  for (let attempt = 0; attempt < 80; attempt++) {
    try {
      const response = await fetch(`${url}/api/v1/system`, { signal: AbortSignal.timeout(2000) });
      if (response.ok) {
        const info = await response.json();
        if (matchesBackend(info, root, workspace)) return;
        throw new Error("Port 8765 belongs to a different app or workspace.");
      }
    } catch {}
    await new Promise(resolve => setTimeout(resolve, 250));
  }
  throw new Error("Backend startup timed out. Run .venv/Scripts/python -m backend to inspect errors.");
}

async function existingBackend() {
  try {
    const response = await fetch(`${url}/api/v1/system`, { signal: AbortSignal.timeout(2000) });
    if (!response.ok) throw new Error("Port 8765 is occupied by another server.");
    const info = await response.json();
    if (!matchesBackend(info, root, workspace)) {
      throw new Error("Port 8765 is serving a different app/workspace. Stop it before opening this workspace.");
    }
    return true;
  } catch (error) {
    if (error.cause?.code === "ECONNREFUSED") return false;
    throw error;
  }
}

if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
app.on("second-instance", () => {
  if (mainWindow) { if (mainWindow.isMinimized()) mainWindow.restore(); mainWindow.focus(); }
});
app.whenReady().then(async () => {
  if (!fs.existsSync(path.join(root, "apps/web/dist/index.html"))) {
    throw new Error("Build the web UI first: npm run build");
  }
  const python = path.join(root, ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
  if (!fs.existsSync(python)) throw new Error("Python environment missing. Follow docs/INSTALLATION.md.");
  if (!(await existingBackend())) {
    backend = spawn(python, ["-m", "backend"], { cwd: root, stdio: "inherit", windowsHide: true });
  }
  await waitForBackend();
  const window = new BrowserWindow({
    width: 1440, height: 940, minWidth: 900, minHeight: 640,
    title: "Mascot AI Studio", backgroundColor: "#131718", autoHideMenuBar: true,
    webPreferences: { nodeIntegration: false, contextIsolation: true, sandbox: true },
  });
  mainWindow = window;
  window.webContents.session.setPermissionRequestHandler((_webContents, _permission, callback) => callback(false));
  window.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  window.webContents.on("will-navigate", (event, target) => {
    if (new URL(target).origin !== url) event.preventDefault();
  });
  await window.loadURL(url);
}).catch(error => {
  dialog.showErrorBox("Mascot AI Studio", error.message);
  app.quit();
});

app.on("window-all-closed", () => app.quit());
app.on("before-quit", () => { if (backend) backend.kill(); });
}
