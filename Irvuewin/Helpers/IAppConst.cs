using static System.Environment;
using static System.Environment.SpecialFolder;

namespace Irvuewin.Helpers;

public interface IAppConst
{
    const int PageSize = 12;
    const string LikesChannelId = "likes";

    static readonly string DefaultWallpaperDownloadDir = GetFolderPath(MyPictures);


    const string AppName = "Wallflow";

    const string WallpaperCacheFolder = "splash";
    const string ChannelCacheFolder = "db";
    const string WindowPositionFolder = "pos";

    const string CachedConfigFileFormat = "xml";
    const string CachedResourceFileFormat = "json";
    


    /// <summary>
    ///  In-memory cache keys
    /// </summary>
    // key for display's wallpaper history stack
    const string CachedWallpaperStack = "wallpaper_stack";
    // key for channels wallpaper preview gallery
    const string CachedWallpaperPreviewShard = "wallpaper_preview_shard";


    // Errors:
    const string InMemoryCacheError = "InMemoryCacheError";
    const string FileCacheError = "FileCacheError";

    // Urls
    // Direct Unsplash endpoints are used by default; a custom proxy can be set in Settings -> Network.
    const string BaseApiUrl = "https://api.unsplash.com";
    const string OriginImageUrl = "https://images.unsplash.com";
    const string Photos = "photos";
    const string Collections = "collections";
    const string User = "users";
    const string Search = "search";
    const string Attribution = "?utm_source=Wallflow&utm_medium=referral";

    // GitHub
    const string GitHubRepoUrl = "https://github.com/a6828464/Wallflow";
    const string GitHubIssuesUrl = "https://github.com/a6828464/Wallflow/issues";
    const string GitHubReleasesUrl = "https://github.com/a6828464/Wallflow/releases";
    const string GitHubLatestReleaseApi = "https://api.github.com/repos/a6828464/Wallflow/releases/latest";
    const string GitHubLicenseUrl = "https://github.com/a6828464/Wallflow/blob/main/LICENSE.txt";

    // LiteDB
    const string DbPhotoCollection = "photos";
    const string DbChannelCollection = "collections";
    
    // body keywords
    static readonly string[] PhotoFilterWords = ["woman", "women", "man", "men", "people", "boy", "girl", "baby", "person"];
    
    // watermark 
    const int PhotoPoolWaterMark = 12;
    
    // photo cache control
    const int MaxCacheCount = 64;
    const long MaxCacheSizeBytes = 1024 * 1024 * 192; // 192MB
    
    // prohibit API abuse
    const int MaxPhotoPoolSize = 24;
}
