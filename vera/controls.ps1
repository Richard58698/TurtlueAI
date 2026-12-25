# Lists the buttons, links and fields of a window through the accessibility service built into Windows. JSON lines.
param([long]$Window)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$A = [System.Windows.Automation.AutomationElement]
$cache = New-Object System.Windows.Automation.CacheRequest
foreach ($p in $A::NameProperty, $A::ControlTypeProperty, $A::BoundingRectangleProperty, $A::IsEnabledProperty) { $cache.Add($p) }
$cache.AutomationElementMode = 'None'
$seen = New-Object System.Windows.Automation.PropertyCondition($A::IsOffscreenProperty, $false)
$root = $A::FromHandle([IntPtr]$Window)
$scope = $cache.Activate()
$all = $root.FindAll('Descendants', $seen)
$scope.Dispose()
$rows = foreach ($e in $all) {
    $c = $e.Cached; $r = $c.BoundingRectangle
    if ($c.Name -and -not $r.IsEmpty -and $r.Width -ge 3 -and $r.Height -ge 3) {
        , @($c.Name.Substring(0, [math]::Min(120, $c.Name.Length)), $c.ControlType.ProgrammaticName.Split('.')[1],
            [int]$r.Left, [int]$r.Top, [int]$r.Right, [int]$r.Bottom, [bool]$c.IsEnabled)
    }
}
ConvertTo-Json -InputObject @($rows) -Compress -Depth 3
