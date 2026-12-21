# ARDOR device diagnostic (Windows)

This diagnostic is read-only. It does not move the mouse, click, send keyboard input,
open device handles, install drivers, or require administrator privileges.

## Run

Open PowerShell in the repository folder and execute:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\ardor_device_diagnostic.ps1
```

The script searches Plug and Play device records for VID_258A and PID_1007,
then prints matching device names, status, class, instance IDs, and hardware IDs.
It also prints Windows and PowerShell architecture information.

If no matching device is shown, reconnect the mouse and run the script again.
If the device appears but the game still ignores automation, this only confirms
that Windows enumerates the mouse; it does not prove that the game accepts
synthetic SendInput events.
