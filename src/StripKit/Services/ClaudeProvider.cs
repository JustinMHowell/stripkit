using System.Text;
using System.Text.Json;
using StripKit.Models;

namespace StripKit.Services;

/// <summary>Anthropic Claude via the Messages API (<c>POST /v1/messages</c>, <c>x-api-key</c> auth).</summary>
public sealed class ClaudeProvider(HttpClient http) : HttpAssetGenerationProvider(http)
{
    private const string Url = "https://api.anthropic.com/v1/messages";

    public override AiProvider Provider => AiProvider.Claude;
    public override string DefaultModel => "claude-sonnet-5-5";
    public override IReadOnlyList<string> SuggestedModels =>
        ["claude-sonnet-5-5", "claude-opus-5-5", "claude-haiku-5-5"];

    public override async Task<string> CompleteAsync(string systemPrompt, string userPrompt, string apiKey, string model, CancellationToken ct)
    {
        using var request = new HttpRequestMessage(HttpMethod.Post, Url);
        request.Headers.Add("x-api-key", apiKey);
        request.Headers.Add("anthropic-version", "2023-06-01");
        request.Content = JsonBody(new
        {
            model,
            // No temperature: current Claude models reject non-default sampling parameters (400).
            // Thinking is on by default and counts against max_tokens, so leave room for the SVG.
            max_tokens = 16000,
            system = systemPrompt,
            messages = new[] { new { role = "user", content = userPrompt } },
        });

        using var doc = await SendAsync(request, ct);
        return ExtractText(doc);
    }

    public override async Task<string> DescribeImageAsync(byte[] image, string mediaType, string prompt, string apiKey, string model, CancellationToken ct)
    {
        using var request = new HttpRequestMessage(HttpMethod.Post, Url);
        request.Headers.Add("x-api-key", apiKey);
        request.Headers.Add("anthropic-version", "2023-06-01");
        request.Content = JsonBody(new
        {
            model,
            max_tokens = 4096,
            messages = new[]
            {
                new
                {
                    role = "user",
                    content = new object[]
                    {
                        new { type = "image", source = new { type = "base64", media_type = mediaType, data = Convert.ToBase64String(image) } },
                        new { type = "text", text = prompt },
                    },
                },
            },
        });

        using var doc = await SendAsync(request, ct);
        return ExtractText(doc);
    }

    // content: [ { "type": "text", "text": "…" }, … ]
    private static string ExtractText(JsonDocument doc)
    {
        if (doc.RootElement.TryGetProperty("content", out var content) && content.ValueKind == JsonValueKind.Array)
        {
            var sb = new StringBuilder();
            foreach (var block in content.EnumerateArray())
            {
                if (block.TryGetProperty("type", out var type) && type.GetString() == "text"
                    && block.TryGetProperty("text", out var text))
                    sb.Append(text.GetString());
            }
            if (sb.Length > 0) return sb.ToString();
        }

        throw new GenerationException("Claude returned no text content.");
    }
}
