/* Research Hub desktop: starts the bundled Python service on a free port and shows it in a window.
   Data stays in the same folder as the start.cmd version (~/ResearchHub, or RESEARCH_HUB_HOME). */
const { app, BrowserWindow, Menu, dialog, shell } = require("electron");
const { execFileSync, spawn } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");
const windowState = require("./window-state.cjs");

let backend;
let backendUrl;
let mainWindow;
let quitting = false;
const zh = () => !/^en/i.test(app.getLocale());
const L = (a, b) => (zh() ? a : b);

function backendCommand() {
  const args = ["serve", "--port", "0", "--no-browser", "--exit-with-stdin", "--lang", zh() ? "zh" : "en"];
  if (app.isPackaged) {
    const exe = path.join(process.resourcesPath, "backend", "research-hub-backend", process.platform === "win32" ? "research-hub-backend.exe" : "research-hub-backend");
    if (!fs.existsSync(exe)) throw new Error(L("找不到內建的 Research Hub 服務：", "Bundled Research Hub service not found: ") + exe);
    return { command: exe, args, cwd: os.homedir() };
  }
  const root = path.resolve(__dirname, "..");
  const venv = path.join(root, ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
  const python = fs.existsSync(venv) ? venv : process.platform === "win32" ? "python" : "python3";
  return { command: python, args: ["-m", "research_hub", ...args], cwd: root };
}

function startBackend() {
  return new Promise((resolve, reject) => {
    const launch = backendCommand();
    let output = "";
    let settled = false;
    const done = (fn, value) => { if (!settled) { settled = true; clearTimeout(timer); fn(value); } };
    // the first start after installing can be slow while antivirus scans the new files
    const timer = setTimeout(() => { done(reject, new Error(L("Research Hub 服務啟動逾時。\n\n", "Research Hub timed out while starting.\n\n") + output.slice(-800))); stopBackend(); }, 120000);
    backend = spawn(launch.command, launch.args, {
      // stdin stays open as a lifeline: the service quits when this app goes away, even after a crash
      cwd: launch.cwd, windowsHide: true, stdio: ["pipe", "pipe", "pipe"],
      env: { ...process.env, PYTHONUTF8: "1", PYTHONUNBUFFERED: "1" },
    });
    const read = (chunk) => {
      output = (output + chunk.toString()).slice(-65536);
      const m = output.match(/Dashboard:\s*(http:\/\/127\.0\.0\.1:\d+\/)/);
      if (m) { backendUrl = m[1]; done(resolve, m[1]); }
    };
    backend.stdout.on("data", read);
    backend.stderr.on("data", read);
    backend.once("error", (e) => done(reject, e));
    backend.once("exit", (code) => {
      backend = undefined;
      if (!settled) done(reject, new Error(L(`Research Hub 服務結束（代碼 ${code}）。\n\n`, `Research Hub stopped (code ${code}).\n\n`) + output.slice(-800)));
      else if (!quitting) {
        dialog.showErrorBox("Research Hub", L("背景服務意外結束，請重新開啟 Research Hub。\n\n", "The background service stopped. Please reopen Research Hub.\n\n") + output.slice(-800));
        app.quit();
      }
    });
  });
}

function stopBackend() {
  if (!backend) return;
  const child = backend;
  backend = undefined;
  try { child.stdin.end(); } catch (_) { /* already closed */ }
  try {
    // stop the whole process tree, in case the service started helpers
    if (process.platform === "win32") execFileSync("taskkill", ["/pid", String(child.pid), "/T", "/F"], { windowsHide: true, stdio: "ignore" });
    else child.kill();
  } catch (_) { /* already gone */ }
}

function sameOrigin(target) {
  try { return backendUrl && new URL(target).origin === new URL(backendUrl).origin; } catch (_) { return false; }
}

async function createWindow() {
  const state = windowState.options();
  mainWindow = new BrowserWindow({
    ...state.opts, minWidth: 900, minHeight: 600, show: false, title: "Research Hub", backgroundColor: "#ffffff",
    icon: path.join(__dirname, "assets", "icon.png"),
    webPreferences: { contextIsolation: true, sandbox: true, nodeIntegration: false, spellcheck: false },
  });
  windowState.track(mainWindow);
  if (state.maximized) mainWindow.maximize();
  mainWindow.once("ready-to-show", () => mainWindow.show());
  // links to other sites open in the normal browser; pages of the hub (PDF reader, diagrams) open in a window here
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (sameOrigin(url)) return { action: "allow", overrideBrowserWindowOptions: { width: 1100, height: 900, autoHideMenuBar: true } };
    if (/^https?:|^mailto:/i.test(url)) shell.openExternal(url);
    return { action: "deny" };
  });
  mainWindow.webContents.on("will-navigate", (event, url) => {
    if (!sameOrigin(url)) { event.preventDefault(); if (/^https?:/i.test(url)) shell.openExternal(url); }
  });
  mainWindow.webContents.on("context-menu", (_e, p) => {
    const items = [];
    if (p.isEditable) items.push({ role: "cut", label: L("剪下", "Cut") }, { role: "copy", label: L("複製", "Copy") }, { role: "paste", label: L("貼上", "Paste") }, { role: "selectAll", label: L("全選", "Select all") });
    else if (p.selectionText) items.push({ role: "copy", label: L("複製", "Copy") });
    if (items.length) Menu.buildFromTemplate(items).popup({ window: mainWindow });
  });
  mainWindow.on("closed", () => { mainWindow = undefined; });
  await mainWindow.loadURL(backendUrl);  // "/" opens in the language saved in the workspace
}

if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on("second-instance", () => {
    if (!mainWindow) return;
    if (mainWindow.isMinimized()) mainWindow.restore();
    mainWindow.focus();
  });
  app.whenReady().then(async () => {
    Menu.setApplicationMenu(process.platform === "darwin"
      ? Menu.buildFromTemplate([{ role: "appMenu" }, { role: "editMenu" }, { role: "viewMenu" }, { role: "windowMenu" }])
      : null);
    try {
      await startBackend();
      await createWindow();
    } catch (e) {
      dialog.showErrorBox(L("Research Hub 無法啟動", "Research Hub could not start"), String(e && e.message || e));
      quitting = true;
      stopBackend();
      app.quit();
    }
  });
  app.on("activate", () => { if (!mainWindow && backendUrl) createWindow(); });
  app.on("window-all-closed", () => { if (process.platform !== "darwin") app.quit(); });
  app.on("before-quit", () => { quitting = true; });
  app.on("will-quit", stopBackend);
}
