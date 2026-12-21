# ARDOR Overhit device diagnostic
# Read-only Plug and Play enumeration. No input is injected and no device handles are opened.
[CmdletBinding()]
param(
    [string]$VendorId = "258A",
    [string]$ProductId = "1007"
)

$ErrorActionPreference = "Stop"
$needle = "VID_{0}&PID_{1}" -f $VendorId.ToUpperInvariant(), $ProductId.ToUpperInvariant()
Write-Host "=== ARDOR / USB HID diagnostic ===" -ForegroundColor Cyan
Write-Host ("Target hardware ID: {0}" -f $needle)
Write-Host ("Windows: {0}" -f [Environment]::OSVersion.VersionString)
Write-Host ("PowerShell: {0}; process: {1}-bit" -f $PSVersionTable.PSVersion, ([IntPtr]::Size * 8))
Write-Host ""

$found = $false

# Preferred path: Windows PnpDevice module.
try {
    $cmd = Get-Command Get-PnpDevice -ErrorAction SilentlyContinue
    if ($null -ne $cmd) {
        $devices = Get-PnpDevice -PresentOnly -ErrorAction Stop
        foreach ($device in $devices) {
            $instance = [string]$device.InstanceId
            if ($instance.IndexOf($needle, [StringComparison]::OrdinalIgnoreCase) -ge 0) {
                $found = $true
                Write-Host "Matching Plug and Play device:" -ForegroundColor Green
                $device | Format-List Status, Class, FriendlyName, InstanceId
                try {
                    Get-PnpDeviceProperty -InstanceId $instance -KeyName "DEVPKEY_Device_HardwareIds" -ErrorAction Stop |
                        Select-Object -ExpandProperty Data | ForEach-Object { Write-Host ("  Hardware ID: {0}" -f $_) }
                } catch {
                    Write-Warning ("Could not read hardware ID properties: {0}" -f $_.Exception.Message)
                }
            }
        }
    }
} catch {
    Write-Warning ("Get-PnpDevice enumeration failed: {0}" -f $_.Exception.Message)
}

# Fallback path for systems without the PnpDevice cmdlets.
if (-not $found) {
    try {
        $devices = Get-CimInstance -ClassName Win32_PnPEntity -ErrorAction Stop
        foreach ($device in $devices) {
            $instance = [string]$device.PNPDeviceID
            if ($instance.IndexOf($needle, [StringComparison]::OrdinalIgnoreCase) -ge 0) {
                $found = $true
                Write-Host "Matching CIM device:" -ForegroundColor Green
                [pscustomobject]@{
                    Name = $device.Name
                    Status = $device.Status
                    Class = $device.PNPClass
                    InstanceId = $instance
                    HardwareIds = (@($device.HardwareID) -join "; ")
                } | Format-List
            }
        }
    } catch {
        Write-Warning ("CIM fallback failed: {0}" -f $_.Exception.Message)
    }
}

if (-not $found) {
    Write-Warning "No present device with the requested VID/PID was found."
    Write-Host "Reconnect the mouse and run the script again. If this persists, send this entire output."
    exit 1
}

Write-Host "Windows enumerates at least one matching device record." -ForegroundColor Green
Write-Host "This does not test whether Limbus Company accepts synthetic input."
