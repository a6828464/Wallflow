using System.Collections.Generic;

namespace Irvuewin.Helpers;

/// <summary>
/// Resolves the Unsplash API base URL, access key and image URL at runtime.
/// By default the app talks through the Wallflow proxy (wallflow-api / wallflow-img
/// on shunan.fun) so it works on networks where Unsplash is slow or blocked.
/// Both endpoints can still be overridden from Settings -> Network.
/// </summary>
public static class EndpointConfig
{
    public const string DefaultApiBaseUrl = "https://wallflow-api.shunan.fun";
    public const string DefaultImageProxyUrl = "https://wallflow-img.shunan.fun";
    private const string OfficialApiBaseUrl = "https://api.unsplash.com";

    /// <summary>API base URL. Empty (or the old official default) uses the Wallflow proxy.</summary>
    public static string ApiBaseUrl
    {
        get
        {
            var url = (Properties.Settings.Default.ApiBaseUrl ?? "").Trim().TrimEnd('/');
            if (string.IsNullOrEmpty(url) || string.Equals(url, OfficialApiBaseUrl, StringComparison.OrdinalIgnoreCase))
            {
                return DefaultApiBaseUrl;
            }
            return url;
        }
    }

    /// <summary>Unsplash Access Key. Tolerates values pasted as "Client-ID xxx".</summary>
    public static string AccessKey
    {
        get
        {
            var key = (Properties.Settings.Default.UnsplashAccessKey ?? "").Trim();
            const string prefix = "Client-ID ";
            if (key.StartsWith(prefix, StringComparison.OrdinalIgnoreCase))
            {
                key = key[prefix.Length..].Trim();
            }
            return key;
        }
    }

    /// <summary>Image proxy. Empty uses the Wallflow proxy; "direct"/"off" loads images from images.unsplash.com.</summary>
    public static string ImageProxyUrl
    {
        get
        {
            var url = (Properties.Settings.Default.ImageProxyUrl ?? "").Trim().TrimEnd('/');
            if (string.Equals(url, "direct", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(url, "off", StringComparison.OrdinalIgnoreCase))
            {
                return "";
            }
            return string.IsNullOrEmpty(url) ? DefaultImageProxyUrl : url;
        }
    }

    public static string BuildApiUrl(string endpoint, string? query = null)
    {
        var url = $"{ApiBaseUrl}/{endpoint.TrimStart('/')}";
        if (!string.IsNullOrEmpty(query))
        {
            var q = query.TrimStart('?');
            if (q.Length > 0) url += $"?{q}";
        }
        return url;
    }

    /// <summary>Replaces images.unsplash.com with the configured image proxy; no-op when the proxy is empty.</summary>
    public static string ResolveImageUrl(string url)
    {
        if (string.IsNullOrWhiteSpace(url)) return url;
        var proxy = ImageProxyUrl;
        if (string.IsNullOrEmpty(proxy)) return url;
        return url.Replace(IAppConst.OriginImageUrl, proxy);
    }

    /// <summary>
    /// Candidate image URLs in the order they should be tried: the configured
    /// route first, then the direct origin URL as fallback when a proxy is set.
    /// </summary>
    public static List<string> GetImageUrlCandidates(string? url)
    {
        var candidates = new List<string>();
        if (string.IsNullOrWhiteSpace(url)) return candidates;

        var proxy = ImageProxyUrl;
        if (!string.IsNullOrEmpty(proxy))
        {
            var proxied = url.Replace(IAppConst.OriginImageUrl, proxy);
            if (!string.IsNullOrWhiteSpace(proxied)) candidates.Add(proxied);
        }
        if (!candidates.Contains(url)) candidates.Add(url);
        return candidates;
    }
}
