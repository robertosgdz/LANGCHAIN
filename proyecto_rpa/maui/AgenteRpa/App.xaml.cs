namespace AgenteRpa;

public partial class App : Application
{
	public App()
	{
		InitializeComponent();
	}

	protected override Window CreateWindow(IActivationState? activationState)
	{
		return new Window(new MainPage()) { Title = "Agente RPA", Width = 900, Height = 820, MinimumWidth = 420 };
	}
}
