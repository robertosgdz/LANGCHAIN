using AgenteRpa.Services;
using AgenteRpa.ViewModels;
using Microsoft.Extensions.Logging;

namespace AgenteRpa;

public static class MauiProgram
{
    private const string UrlApi = "http://localhost:8000/";

    public static MauiApp CreateMauiApp()
    {
        var builder = MauiApp.CreateBuilder();
        builder
            .UseMauiApp<App>()
            .ConfigureFonts(fonts => fonts.AddFont("OpenSans-Regular.ttf", "OpenSansRegular"));

        builder.Services.AddMauiBlazorWebView();
        // El primer mensaje puede tardar: carga el modelo de búsqueda y el LLM.
        builder.Services.AddSingleton(new HttpClient { BaseAddress = new Uri(UrlApi), Timeout = TimeSpan.FromMinutes(5) });
        builder.Services.AddSingleton<IAgenteService, AgenteService>();
        builder.Services.AddSingleton<ChatViewModel>();

#if DEBUG
        builder.Services.AddBlazorWebViewDeveloperTools();
        builder.Logging.AddDebug();
#endif

        return builder.Build();
    }
}
