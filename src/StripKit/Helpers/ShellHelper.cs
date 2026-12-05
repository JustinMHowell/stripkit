using System.Diagnostics;

namespace StripKit.Helpers;

/// <summary>Small OS-shell conveniences (best-effort). Not UI types, so a view model may call
/// these directly for post-export actions.</summary>
public static class ShellHelper
{
    /// <summary>Open the file manager with <paramref name="path"/> selected (Explorer <c>/select</c> on
    /// Windows, Finder <c>open -R</c> on macOS; elsewhere the containing folder is opened).
    /// Best-effort — swallows any failure (the file may have been moved, etc.).</summary>
    public static void RevealInFolder(string? path)
    {
        if (string.IsNullOrEmpty(path)) return;
        try
        {
            var start = BuildRevealCommand(path);
            if (start is not null) Process.Start(start)?.Dispose();
        }
        catch { /* best-effort */ }
    }

    /// <summary>The per-OS command behind <see cref="RevealInFolder"/>; null when there is nothing to
    /// open. Separate from the launch so the command can be tested without starting a process.</summary>
    public static ProcessStartInfo? BuildRevealCommand(string path)
    {
        if (OperatingSystem.IsWindows())
            return new ProcessStartInfo("explorer.exe", $"/select,\"{path}\"") { UseShellExecute = true };

        if (OperatingSystem.IsMacOS())
        {
            var open = new ProcessStartInfo("open") { UseShellExecute = false };
            open.ArgumentList.Add("-R");
            open.ArgumentList.Add(path);
            return open;
        }

        // Linux and others: no portable "select this file", so open the containing folder.
        var folder = Directory.Exists(path) ? path : Path.GetDirectoryName(path);
        if (string.IsNullOrEmpty(folder)) return null;
        var xdg = new ProcessStartInfo("xdg-open") { UseShellExecute = false };
        xdg.ArgumentList.Add(folder);
        return xdg;
    }
}
