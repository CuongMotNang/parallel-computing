param([Parameter(Mandatory)][string]$Run)
$ErrorActionPreference = 'Stop'

Add-Type @'
using System.Runtime.InteropServices;
public static class CpuClock {
    [DllImport("kernel32.dll", SetLastError=true)]
    public static extern bool GetSystemTimes(out long idle, out long kernel, out long user);
}
'@

function Get-ProcessSnapshot {
    Get-Process | Where-Object { $null -ne $_.CPU } |
        Select-Object Id, ProcessName, CPU
}

$power = try {
    Add-Type -AssemblyName System.Windows.Forms
    $s = [System.Windows.Forms.SystemInformation]::PowerStatus
    @{ ac = [string]$s.PowerLineStatus; battery_fraction = $s.BatteryLifePercent }
} catch { @{ error = $_.Exception.Message } }
$meta = @{
    started_utc = [DateTime]::UtcNow.ToString('o')
    sampler_pid = $PID
    power = $power
    power_plan = (& powercfg.exe /getactivescheme | Out-String).Trim()
    processes_before = @(Get-ProcessSnapshot)
}
$log = [IO.StreamWriter]::new((Join-Path $Run 'windows-load.csv'))
$log.AutoFlush = $true
try {
    $log.WriteLine('utc,idle_100ns,kernel_100ns,user_100ns,sample_wall_us')
    $deadline = [DateTime]::UtcNow.AddMinutes(25)
    do {
        $timer = [Diagnostics.Stopwatch]::StartNew()
        [long]$idle = 0
        [long]$kernel = 0
        [long]$userTime = 0
        if (-not [CpuClock]::GetSystemTimes([ref]$idle, [ref]$kernel, [ref]$userTime)) {
            throw 'GetSystemTimes failed'
        }
        $timer.Stop()
        $t = $timer.ElapsedTicks * 1000000 / [Diagnostics.Stopwatch]::Frequency
        $log.WriteLine(('{0},{1},{2},{3},{4}' -f [DateTime]::UtcNow.ToString('o'),$idle,$kernel,$userTime,
                       $t.ToString('F3',[Globalization.CultureInfo]::InvariantCulture)))
        if (Test-Path -LiteralPath (Join-Path $Run 'telemetry-stop')) { break }
        Start-Sleep -Milliseconds 750
    } while ([DateTime]::UtcNow -lt $deadline)
} finally {
    $log.Dispose()
    $meta.finished_utc = [DateTime]::UtcNow.ToString('o')
    $meta.sampler_cpu_s = (Get-Process -Id $PID).CPU
    $meta.processes_after = @(Get-ProcessSnapshot)
    $meta | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $Run 'windows-environment.json') -Encoding UTF8
}
