// Remembers the main window's size, position and maximised state in userData/window-state.json.
// First start: maximised. If the saved position is no longer on any screen, only the size is reused.
const { app, screen } = require("electron");
const fs = require("fs");
const path = require("path");

const file = () => path.join(app.getPath("userData"), "window-state.json");

function options() {
  const work = screen.getPrimaryDisplay().workAreaSize;
  const fallback = { opts: { width: Math.min(1440, work.width), height: Math.min(960, work.height) }, maximized: true };
  let saved;
  try { saved = JSON.parse(fs.readFileSync(file(), "utf8")); } catch (_) { return fallback; }
  const b = saved && saved.bounds;
  if (!b || !(b.width > 0 && b.height > 0)) return fallback;
  const onScreen = screen.getAllDisplays().some(({ workArea: a }) =>
    b.x < a.x + a.width && b.x + b.width > a.x && b.y < a.y + a.height && b.y + b.height > a.y);
  return { opts: onScreen ? b : { width: b.width, height: b.height }, maximized: !!saved.maximized };
}

function track(win) {
  win.on("close", () => {
    if (win.isDestroyed() || win.isMinimized() || win.isFullScreen()) return;
    try {
      fs.writeFileSync(file(), JSON.stringify({ bounds: win.getNormalBounds(), maximized: win.isMaximized() }));
    } catch (_) { /* not writable: defaults next time */ }
  });
}

module.exports = { options, track };
