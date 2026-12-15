using System.Text.Json;

namespace AgenteRpa.Models;

// Contrato con la API de Python (proyecto_rpa/api.py).

public record PeticionChat(string Mensaje, string ThreadId);

/// <summary>Una tool usada por el agente. <c>Resultado</c> es null mientras está en marcha.</summary>
public record Paso(string Id, string Tool, JsonElement Args, string? Resultado);

/// <summary>Acción que espera un sí o un no del usuario. Todavía no se ha hecho.</summary>
public record Confirmacion(
    string Id,
    string Titulo,
    Dictionary<string, JsonElement> Parametros,
    Dictionary<string, string> Etiquetas);

/// <summary>Resultado comprobado por el robot en la pantalla.</summary>
public record Ejecucion(bool Ok, string Accion, Dictionary<string, JsonElement> Datos, string Mensaje, double DuracionS);

public record RespuestaAgente(
    string Texto,
    List<Paso> Pasos,
    Confirmacion? Confirmacion,
    List<Ejecucion> Ejecuciones);

/// <summary>Línea de /chat/stream. Según <c>Tipo</c> trae un paso, la respuesta o un error.</summary>
public record Evento(string Tipo, Paso? Paso, RespuestaAgente? Respuesta, string? Detalle);
