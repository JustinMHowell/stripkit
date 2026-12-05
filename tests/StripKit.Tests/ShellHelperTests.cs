using FluentAssertions;
using StripKit.Helpers;
using Xunit;

namespace StripKit.Tests;

public class ShellHelperTests
{
    [Fact]
    public void Reveal_command_targets_this_platforms_file_manager_and_carries_the_path()
    {
        var path = Path.Combine(Path.GetTempPath(), "strip kit", "knob.png");

        var start = ShellHelper.BuildRevealCommand(path)!;

        if (OperatingSystem.IsWindows())
        {
            start.FileName.Should().Be("explorer.exe");
            start.Arguments.Should().Be($"/select,\"{path}\"");
        }
        else if (OperatingSystem.IsMacOS())
        {
            start.FileName.Should().Be("open");
            start.ArgumentList.Should().Equal("-R", path);
        }
        else
        {
            start.FileName.Should().Be("xdg-open");
            start.ArgumentList.Should().Equal(Path.GetDirectoryName(path));
        }
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    public void Reveal_ignores_a_missing_path(string? path)
    {
        var act = () => ShellHelper.RevealInFolder(path);
        act.Should().NotThrow();
    }
}
