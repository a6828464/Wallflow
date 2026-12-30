using Irvuewin.Helpers;
using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace Irvuewin.Tests.Helpers;

[TestClass]
public class EndpointConfigTests
{
    [TestMethod]
    public void DefaultEndpoints_UseWallflowProxy()
    {
        Assert.AreEqual("https://wallflow-api.shunan.fun", EndpointConfig.DefaultApiBaseUrl);
        Assert.AreEqual("https://wallflow-img.shunan.fun", EndpointConfig.DefaultImageProxyUrl);
        Assert.AreEqual("https://wallflow-api.shunan.fun/photos/random?count=1",
            EndpointConfig.BuildApiUrl("photos/random", "count=1"));
        Assert.AreEqual("https://wallflow-img.shunan.fun/photo-123?w=400",
            EndpointConfig.ResolveImageUrl("https://images.unsplash.com/photo-123?w=400"));
    }

    [TestMethod]
    public void GetImageUrlCandidates_StartsWithProxyThenDirect()
    {
        var candidates = EndpointConfig.GetImageUrlCandidates("https://images.unsplash.com/photo-123?w=400");
        Assert.AreEqual(2, candidates.Count);
        Assert.AreEqual("https://wallflow-img.shunan.fun/photo-123?w=400", candidates[0]);
        Assert.AreEqual("https://images.unsplash.com/photo-123?w=400", candidates[1]);
    }
}
