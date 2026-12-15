using System.Text.Json;
using AgenteRpa.Models;
using AgenteRpa.Services;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;

namespace AgenteRpa.ViewModels;

/// <summary>Estado y acciones del chat. No sabe nada de la interfaz ni de HTTP.</summary>
public partial class ChatViewModel(IAgenteService agente) : ObservableObject
{
    private readonly List<Mensaje> _mensajes = [];
    private string _threadId = Guid.NewGuid().ToString("N");

    [ObservableProperty]
    [NotifyCanExecuteChangedFor(nameof(EnviarCommand))]
    private string _entrada = "";

    [ObservableProperty]
    [NotifyPropertyChangedFor(nameof(Pendiente))]
    [NotifyCanExecuteChangedFor(nameof(EnviarCommand))]
    [NotifyCanExecuteChangedFor(nameof(ResponderCommand))]
    [NotifyCanExecuteChangedFor(nameof(NuevaConversacionCommand))]
    private bool _ocupado;

    [ObservableProperty]
    private string _estado = "";

    public IReadOnlyList<Mensaje> Mensajes => _mensajes;

    /// <summary>Acción que espera respuesta: solo puede ser la del último mensaje.</summary>
    public Confirmacion? Pendiente => Ocupado ? null : _mensajes.LastOrDefault()?.Confirmacion;

    private bool PuedeEnviar => !Ocupado && !string.IsNullOrWhiteSpace(Entrada);
    private bool PuedeResponder => !Ocupado;

    [RelayCommand(CanExecute = nameof(PuedeEnviar))]
    private Task EnviarAsync()
    {
        var texto = Entrada.Trim();
        Entrada = "";
        return ConversarAsync(texto, "Pensando…");
    }

    /// <summary>Botones de confirmar y cancelar.</summary>
    [RelayCommand(CanExecute = nameof(PuedeResponder))]
    private Task ResponderAsync(bool acepta) =>
        Pendiente is null
            ? Task.CompletedTask
            : ConversarAsync(acepta ? "Sí" : "No", acepta ? "El robot está trabajando en el navegador…" : "Cancelando…");

    [RelayCommand(CanExecute = nameof(PuedeResponder))]
    private void NuevaConversacion()
    {
        _threadId = Guid.NewGuid().ToString("N");
        _mensajes.Clear();
        OnPropertyChanged(nameof(Mensajes));
    }

    private async Task ConversarAsync(string texto, string estado)
    {
        var mensaje = new Mensaje(Autor.Agente) { EnCurso = true };
        _mensajes.Add(new Mensaje(Autor.Usuario, texto));
        _mensajes.Add(mensaje);
        Estado = estado;
        Ocupado = true;
        try
        {
            await foreach (var evento in agente.EnviarAsync(texto, _threadId))
            {
                Aplicar(evento, mensaje);
                OnPropertyChanged(nameof(Mensajes));
            }
            // La conexión se cerró sin llegar a la respuesta final
            if (mensaje.EnCurso)
                mensaje.Error = "La conexión con el agente se ha cortado. Comprueba en la web si la acción se ha realizado.";
        }
        catch (HttpRequestException)
        {
            mensaje.Error = "No se puede conectar con el agente. ¿Has arrancado la API con «python api.py»?";
        }
        catch (Exception e) when (e is IOException or JsonException or TaskCanceledException)
        {
            mensaje.Error = "La conexión con el agente se ha cortado. Comprueba en la web si la acción se ha realizado.";
        }
        finally
        {
            mensaje.EnCurso = false;
            Ocupado = false;
            OnPropertyChanged(nameof(Mensajes));
        }
    }

    private void Aplicar(Evento evento, Mensaje mensaje)
    {
        switch (evento)
        {
            case { Paso: { } paso }:
                mensaje.AnotarPaso(paso);
                break;
            case { Respuesta: { } r }:
                mensaje.Texto = r.Texto;
                mensaje.Confirmacion = r.Confirmacion;
                mensaje.Ejecuciones = r.Ejecuciones;
                mensaje.EnCurso = false;
                break;
            case { Detalle: { } detalle }:
                mensaje.Error = detalle;
                mensaje.EnCurso = false;
                break;
        }
    }
}
