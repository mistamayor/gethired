const { app, BrowserWindow, globalShortcut, screen } = require("electron");
const path = require("path");

let mainWindow;

function createWindow() {
  const { width: screenW, height: screenH } = screen.getPrimaryDisplay().workAreaSize;

  mainWindow = new BrowserWindow({
    width: 480,
    height: 640,
    x: screenW - 500,
    y: screenH - 660,
    alwaysOnTop: true,
    transparent: false,
    frame: true,
    resizable: true,
    title: "GetHired",
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  // Keep on top at all levels — avoids screen share capture on macOS
  mainWindow.setAlwaysOnTop(true, "floating");
  mainWindow.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });

  mainWindow.loadFile(path.join(__dirname, "renderer", "index.html"));

  mainWindow.on("closed", () => {
    mainWindow = null;
  });
}

app.whenReady().then(() => {
  createWindow();

  // Toggle visibility
  globalShortcut.register("CommandOrControl+Shift+H", () => {
    if (mainWindow) {
      if (mainWindow.isVisible()) {
        mainWindow.hide();
      } else {
        mainWindow.show();
      }
    }
  });

  // Manual trigger answer (sends message to renderer)
  globalShortcut.register("CommandOrControl+Shift+A", () => {
    if (mainWindow) {
      mainWindow.webContents.send("trigger-answer");
    }
  });

  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on("window-all-closed", () => {
  globalShortcut.unregisterAll();
  app.quit();
});
