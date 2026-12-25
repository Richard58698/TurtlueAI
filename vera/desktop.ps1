# Arranges the icons on the Windows desktop through the shell's own IFolderView. Files themselves are never moved.
# -Action list | arrange | undo | hide | show     -Files right | left     -Saved file with the previous places
param([string]$Action = 'list', [string]$Files = 'right', [string]$Saved = '')
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
Add-Type -ReferencedAssemblies System.Windows.Forms, System.Drawing -TypeDefinition @'
using System; using System.Collections.Generic; using System.Runtime.InteropServices;
public struct PT { public int X, Y; }
[ComImport, Guid("6d5140c1-7436-11ce-8034-00aa006009fa"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IServices { [PreserveSig] int QueryService(ref Guid service, ref Guid iid, [MarshalAs(UnmanagedType.IUnknown)] out object found); }
[ComImport, Guid("000214E2-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IBrowser { void a1(); void a2(); void a3(); void a4(); void a5(); void a6(); void a7(); void a8(); void a9(); void a10(); void a11(); void a12();
    void QueryActiveShellView([MarshalAs(UnmanagedType.IUnknown)] out object view); }
[ComImport, Guid("1af3a467-214f-4298-908e-06b03e0b39f9"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IView {
    void GetCurrentViewMode(out uint mode); void SetCurrentViewMode(uint mode);
    void GetFolder(ref Guid iid, [MarshalAs(UnmanagedType.IUnknown)] out object folder);
    void Item(int index, out IntPtr pidl); void ItemCount(uint flags, out int count); void Items(uint flags, ref Guid iid, out IntPtr items);
    void GetSelectionMarkedItem(out int i); void GetFocusedItem(out int i);
    void GetItemPosition(IntPtr pidl, out PT at); void GetSpacing(out PT at); void GetDefaultSpacing(out PT at); [PreserveSig] int GetAutoArrange();
    void SelectItem(int i, uint flags); void SelectAndPositionItems(uint n, [MarshalAs(UnmanagedType.LPArray)] IntPtr[] pidls, [MarshalAs(UnmanagedType.LPArray)] PT[] at, uint flags);
    void SetGroupBy(IntPtr key, bool up); void GetGroupBy(IntPtr key, out bool up); void SetViewProperty(IntPtr p, IntPtr k, IntPtr v); void GetViewProperty(IntPtr p, IntPtr k, IntPtr v);
    void SetTileViewProperties(IntPtr p, IntPtr s); void SetExtendedTileViewProperties(IntPtr p, IntPtr s); void SetText(int t, IntPtr s);
    void SetCurrentFolderFlags(uint mask, uint flags); void GetCurrentFolderFlags(out uint flags); }
[ComImport, Guid("000214E6-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IFolder { void a1(); void a2(); void a3(); void a4(); void a5(); void a6(); void a7(); void a8();
    void GetDisplayNameOf(IntPtr pidl, uint flags, IntPtr name); }
public class Icon { public string Name; public string Path; public int X, Y; public IntPtr Id; }
public static class Desk {
    [DllImport("shlwapi.dll", CharSet = CharSet.Unicode)] static extern int StrRetToBuf(IntPtr s, IntPtr pidl, System.Text.StringBuilder b, uint n);
    [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr v);
    public static IView View; static IFolder folder; public static PT Step; public static uint Flags;
    static string Name(IntPtr pidl, uint how) { IntPtr s = Marshal.AllocCoTaskMem(600); try { folder.GetDisplayNameOf(pidl, how, s); var b = new System.Text.StringBuilder(600); StrRetToBuf(s, pidl, b, 600); return b.ToString(); } finally { Marshal.FreeCoTaskMem(s); } }
    public static List<Icon> Open() {
        SetProcessDpiAwarenessContext(new IntPtr(-4));
        object windows = Activator.CreateInstance(Type.GetTypeFromCLSID(new Guid("9BA05972-F6A8-11CF-A442-00A0C90A8F39")));
        object[] a = { 0, null, 8, 0, 1 }; var by = new System.Reflection.ParameterModifier(5); by[0] = by[1] = by[3] = true;
        object found = windows.GetType().InvokeMember("FindWindowSW", System.Reflection.BindingFlags.InvokeMethod, null, windows, a, new[] { by }, null, null);
        Guid sid = new Guid("4C96BE40-915C-11CF-99D3-00AA004AE837"), iid = typeof(IBrowser).GUID; object o, v, f;
        Marshal.ThrowExceptionForHR(((IServices)found).QueryService(ref sid, ref iid, out o)); ((IBrowser)o).QueryActiveShellView(out v);
        View = (IView)v; Guid fi = typeof(IFolder).GUID; View.GetFolder(ref fi, out f); folder = (IFolder)f; View.GetSpacing(out Step); View.GetCurrentFolderFlags(out Flags);
        int n; View.ItemCount(2, out n); var all = new List<Icon>();
        for (int i = 0; i < n; i++) { IntPtr p; View.Item(i, out p); PT at; View.GetItemPosition(p, out at); all.Add(new Icon { Name = Name(p, 0), Path = Name(p, 0x8000), X = at.X, Y = at.Y, Id = p }); }
        return all; }
    public static void SetFlags(uint mask, uint flags) { View.SetCurrentFolderFlags(mask, flags); }
    public static void Move(IntPtr[] ids, PT[] at) { View.SetCurrentFolderFlags(1, 0); View.SelectAndPositionItems((uint)ids.Length, ids, at, 0x80); }
}
'@
$all = [Desk]::Open()
$screen = [Windows.Forms.Screen]::PrimaryScreen.WorkingArea; $whole = [Windows.Forms.SystemInformation]::VirtualScreen
$left = $screen.Left - $whole.Left; $top = $screen.Top - $whole.Top; $sx = [Desk]::Step.X; $sy = [Desk]::Step.Y
function Test-App($i) { $i.Path -match '^::|\.(lnk|url|exe|appref-ms)$' }
function Move-Icons($icons, $places) { if ($icons.Count) { [Desk]::Move([IntPtr[]]@($icons | ForEach-Object Id), [PT[]]$places) } }
if ($Action -eq 'arrange') {
    @{ flags = [Desk]::Flags; icons = @($all | ForEach-Object { @{ path = $_.Path; x = $_.X; y = $_.Y } }) } | ConvertTo-Json -Depth 4 | Set-Content $Saved -Encoding UTF8
    $rows = [math]::Max(1, [math]::Floor($screen.Height / $sy)); $cols = [math]::Max(1, [math]::Floor($screen.Width / $sx))
    $apps = @($all | Where-Object { Test-App $_ } | Sort-Object { $_.Path -notmatch '^::' }, Name)
    $docs = @($all | Where-Object { -not (Test-App $_) } | Sort-Object { -not (Test-Path -LiteralPath $_.Path -PathType Container) }, { [IO.Path]::GetExtension($_.Path) }, Name)
    if ([math]::Ceiling($apps.Count / $rows) + [math]::Ceiling($docs.Count / $rows) -gt $cols) { 'FULL'; return }
    $near, $far = if ($Files -eq 'left') { $docs, $apps } else { $apps, $docs }
    $places = @(for ($n = 0; $n -lt $near.Count; $n++) { $p = New-Object PT; $p.X = $left + $sx * [math]::Floor($n / $rows); $p.Y = $top + $sy * ($n % $rows); $p })
    $places += @(for ($n = 0; $n -lt $far.Count; $n++) { $p = New-Object PT; $p.X = $left + $sx * ($cols - 1 - [math]::Floor($n / $rows)); $p.Y = $top + $sy * ($n % $rows); $p })
    Move-Icons @($near + $far) $places
    "OK $($apps.Count) $($docs.Count)"
} elseif ($Action -eq 'undo') {
    $old = Get-Content $Saved -Raw -Encoding UTF8 | ConvertFrom-Json; $was = @{}; foreach ($i in $old.icons) { $was[$i.path] = $i }
    $known = @($all | Where-Object { $was.ContainsKey($_.Path) })
    Move-Icons $known @($known | ForEach-Object { $p = New-Object PT; $p.X = $was[$_.Path].x; $p.Y = $was[$_.Path].y; $p })
    [Desk]::SetFlags(5, ([uint32]$old.flags -band 5)); "OK $($known.Count)"
} elseif ($Action -in 'hide', 'show') {
    [Desk]::SetFlags(0x1000, $(if ($Action -eq 'hide') { 0x1000 } else { 0 })); 'OK'
} else {
    "screen $screen whole $whole step $sx x $sy flags $('{0:x}' -f [Desk]::Flags) icons $($all.Count) corner $(($all | Measure-Object X -Minimum).Minimum),$(($all | Measure-Object Y -Minimum).Minimum)"
    $all | Group-Object { "$(if (Test-App $_) {'apps'} else {'files'}) $(if ($_.X - $left -lt $screen.Width / 2) {'left half'} else {'right half'})" } | ForEach-Object { "$($_.Name): $($_.Count)" }
}
