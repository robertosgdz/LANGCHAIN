using AgenteRpa.Models;

namespace AgenteRpa.Services;

public interface IAgenteService
{
    /// <summary>Envía un mensaje y devuelve lo que hace el agente según ocurre.</summary>
    IAsyncEnumerable<Evento> EnviarAsync(string mensaje, string threadId, CancellationToken ct = default);
}
