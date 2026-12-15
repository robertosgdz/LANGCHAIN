namespace AgenteRpa.Models;

public enum Autor { Usuario, Agente }

/// <summary>Un mensaje de la conversación, tal como lo muestra la vista.</summary>
public class Mensaje(Autor autor, string texto = "")
{
    public Autor Autor { get; } = autor;
    public string Texto { get; set; } = texto;
    public List<Paso> Pasos { get; } = [];
    public List<Ejecucion> Ejecuciones { get; set; } = [];
    public Confirmacion? Confirmacion { get; set; }
    public string? Error { get; set; }
    public bool EnCurso { get; set; }

    /// <summary>Cada paso llega dos veces, al empezar y al terminar: la segunda sustituye a la primera.</summary>
    public void AnotarPaso(Paso paso)
    {
        var i = Pasos.FindIndex(p => p.Id == paso.Id);
        if (i >= 0) Pasos[i] = paso;
        else Pasos.Add(paso);
    }
}
