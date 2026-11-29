using System.Net;
using System.Net.Http;
using CmlLib.Core;
using CmlLib.Core.Auth;
using CmlLib.Core.Installers;
using CmlLib.Core.ProcessBuilder;

// 复现启动器 InstallAsync 卡死：与 MinecraftService.CreateLauncher 相同的参数
var gameDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), ".minecraft");
var versionId = "1.21.11-UnstableSMP-Fight-1.0.0";
Console.WriteLine("gameDir = " + gameDir);

var handler = new HttpClientHandler { AutomaticDecompression = DecompressionMethods.All };
var mirror = new MirrorHandler(handler);
var client = new HttpClient(mirror) { Timeout = TimeSpan.FromMinutes(30) };
client.DefaultRequestHeaders.UserAgent.ParseAdd("NEXLauncher/4.1 (+https://github.com/synb-7891/NEXLauncher)");

var path = new MinecraftPath(gameDir);
var parameters = MinecraftLauncherParameters.CreateDefault(path, client);
var launcher = new MinecraftLauncher(parameters);

launcher.FileProgressChanged += (_, e) =>
{
    var name = string.IsNullOrEmpty(e.Name) ? "?" : e.Name;
    Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] file {e.ProgressedTasks}/{e.TotalTasks} {name}");
};
launcher.ByteProgressChanged += (_, e) =>
{
    // 每 5MB 打一次，避免刷屏
    if (e.TotalBytes > 0 && e.ProgressedBytes % (5 * 1024 * 1024) < 65536)
        Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] bytes {e.ProgressedBytes / 1048576}MB / {e.TotalBytes / 1048576}MB");
};

using var cts = new CancellationTokenSource(TimeSpan.FromMinutes(4));
var sw = System.Diagnostics.Stopwatch.StartNew();
try
{
    Console.WriteLine("=== InstallAsync 开始 ===");
    await launcher.InstallAsync(versionId, cts.Token);
    Console.WriteLine($"=== InstallAsync 完成，耗时 {sw.Elapsed.TotalSeconds:F1}s ===");

    // 验证构建启动命令（不真正启动游戏）
    var javaPath = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        "NEXLauncher", "java", "temurin-21", "jdk-21.0.13+9-jre", "bin", "java.exe");
    Console.WriteLine("java exists = " + File.Exists(javaPath));
    var option = new MLaunchOption
    {
        Session = CmlLib.Core.Auth.MSession.CreateOfflineSession("ProbeTest"),
        JavaPath = javaPath,
        MaximumRamMb = 4096,
    };
    var sw2 = System.Diagnostics.Stopwatch.StartNew();
    var proc = await launcher.BuildProcessAsync(versionId, option, CancellationToken.None);
    Console.WriteLine($"=== BuildProcessAsync 完成，耗时 {sw2.Elapsed.TotalSeconds:F1}s ===");
    Console.WriteLine("exe = " + proc.StartInfo.FileName);
    Console.WriteLine("args length = " + proc.StartInfo.Arguments.Length);
    Console.WriteLine("args head = " + proc.StartInfo.Arguments[..Math.Min(160, proc.StartInfo.Arguments.Length)]);
}
catch (OperationCanceledException)
{
    Console.WriteLine($"=== 超时/取消（{sw.Elapsed.TotalSeconds:F0}s）— 复现卡死 ===");
    // 打印最后 20 秒我们在干什么：没有新事件 = 卡死点
    Console.WriteLine("=== 最后事件见上方日志 ===");
}
catch (Exception ex)
{
    Console.WriteLine($"=== 异常 {sw.Elapsed.TotalSeconds:F1}s: {ex.GetType().Name}: {ex.Message} ===");
    if (ex.InnerException != null) Console.WriteLine("  inner: " + ex.InnerException.Message);
}

class MirrorHandler : DelegatingHandler
{
    public MirrorHandler(HttpMessageHandler inner) : base(inner) { }
    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct)
    {
        if (request.RequestUri != null)
        {
            var u = request.RequestUri.ToString();
            string? r = u switch
            {
                var s when s.StartsWith("https://launchermeta.mojang.com/") => "https://bmclapi2.bangbang93.com" + s["https://launchermeta.mojang.com".Length..],
                var s when s.StartsWith("https://piston-meta.mojang.com/") => "https://bmclapi2.bangbang93.com" + s["https://piston-meta.mojang.com".Length..],
                var s when s.StartsWith("https://piston-data.mojang.com/") => "https://bmclapi2.bangbang93.com" + s["https://piston-data.mojang.com".Length..],
                var s when s.StartsWith("https://launcher.mojang.com/") => "https://bmclapi2.bangbang93.com" + s["https://launcher.mojang.com".Length..],
                var s when s.StartsWith("https://libraries.minecraft.net/") => "https://bmclapi2.bangbang93.com/maven/" + s["https://libraries.minecraft.net/".Length..],
                var s when s.StartsWith("https://resources.download.minecraft.net/") => "https://bmclapi2.bangbang93.com/assets/" + s["https://resources.download.minecraft.net/".Length..],
                var s when s.StartsWith("https://meta.fabricmc.net/") => "https://bmclapi2.bangbang93.com/fabric-meta/" + s["https://meta.fabricmc.net/".Length..],
                var s when s.StartsWith("https://maven.fabricmc.net/") => "https://bmclapi2.bangbang93.com/maven/" + s["https://maven.fabricmc.net/".Length..],
                _ => null
            };
            if (r != null) request.RequestUri = new Uri(r);
        }
        return base.SendAsync(request, ct);
    }
}
