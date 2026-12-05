using Avalonia;
using Avalonia.Headless;
using Avalonia.Media;
using StripKit;
using StripKit.Tests;

// Registers the headless Avalonia application used by [AvaloniaFact] tests.
// Default options use headless (non-Skia) drawing — enough to build the visual
// tree and read attached properties like DragDrop.AllowDrop without rendering.
[assembly: AvaloniaTestApplication(typeof(TestAppBuilder))]

namespace StripKit.Tests;

public static class TestAppBuilder
{
    public static AppBuilder BuildAvaloniaApp() =>
        AppBuilder.Configure<App>()
            .UseHeadless(new AvaloniaHeadlessPlatformOptions())
            .AfterSetup(_ =>
            {
                // Off-Windows, DepthIcon is the bundled StripKit Icons font, and the headless font stub
                // can't load embedded fonts by family name. Icons aren't rendered here, so use the default.
                if (!OperatingSystem.IsWindows() && Application.Current is { } app)
                    app.Resources["DepthIcon"] = FontFamily.Default;
            });
}
