using System.Net.Http.Json;
using System.Runtime.CompilerServices;
using System.Text.Json;
using AgenteRpa.Models;

namespace AgenteRpa.Services;

/// <summary>Cliente de la API del agente (FastAPI).</summary>
public class AgenteService(HttpClient http) : IAgenteService
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
    };

    public async IAsyncEnumerable<Evento> EnviarAsync(
        string mensaje, string threadId, [EnumeratorCancellation] CancellationToken ct = default)
    {
        using var peticion = new HttpRequestMessage(HttpMethod.Post, "chat/stream")
        {
            Content = JsonContent.Create(new PeticionChat(mensaje, threadId), options: Json),
        };
        // ResponseHeadersRead: no espera a tener toda la respuesta, así los pasos llegan en directo.
        using var respuesta = await http.SendAsync(peticion, HttpCompletionOption.ResponseHeadersRead, ct);
        respuesta.EnsureSuccessStatusCode();

        using var lector = new StreamReader(await respuesta.Content.ReadAsStreamAsync(ct));
        while (await lector.ReadLineAsync(ct) is { } linea)
        {
            if (JsonSerializer.Deserialize<Evento>(linea, Json) is { } evento)
                yield return evento;
        }
    }
}
