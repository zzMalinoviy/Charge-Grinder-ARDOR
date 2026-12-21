# ARDOR Overhit device diagnostic
# Read-only: enumerates PnP records; does not inject input or open HID handles.
[CmdletBinding()]
param(
    [string]$VendorId = "258A",
    [string]$ProductId = "1007"
)

$ErrorActionPreference = "Stop"
$needle = "VID_{0}&PID_{1}" -f $VendorId.ToUpperInvariant(), $ProductId.ToUpperInvariant()

Write-Host "=== ARDOR / USB HID diagnostic ===" -ForegroundColor Cyan
Write-Host ("Target hardware ID: {0}" -f $needle)
Write-Host ("Windows: {0} ({1})" -f [Environment]::OSVersion.VersionString, (Get-CimInstance Win32_OperatingSystem).OSArchitecture)
Write-Host ("PowerShell: {0}; process: {1}-bit" -f $PSVersionTable.PSVersion, ([IntPtr]::Size * 8))
Write-Host ""

$foundDevices = @()
try {
    $devices = Get-CimInstance Win32_PnPEntity
    foreach ($device in $devices) {
        $ids = @($device.HardwareID) -join ";"
        $instance = [string]$device.PNPDeviceID
        if (($ids -match [regex]::Escape($needle)) -or ($instance -match [regex]::Escape($needle))) {
            $foundDevices += [pscustomobject]@{
                Name       = $device.Name
                Status     = $device.Status
                Class      = $device.PNPClass
                InstanceId = $instance
                HardwareId = $ids
            }
        }
    }
} catch {
    Write-Warning ("CIM enumeration failed: {0}" -f $_.Exception.Message)
}

if ($foundDevices.Count -eq 0) {
    Write-Warning "No matching PnP device found. Reconnect the mouse and run again."
    exit 1
}

$foundDevices | Format-List
Write-Host ("Found {0} matching device record(s)." -f $foundDevices.Count) -ForegroundColor Green
Write-Host ""
Write-Host "Note: enumeration confirms Windows sees the device; it does not test game input compatibility."
