const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("electronAPI", {
  onTriggerAnswer: (callback) => ipcRenderer.on("trigger-answer", callback),
});
