using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Reflection;
using System.Threading.Tasks;
using System.Windows.Forms;

[assembly: AssemblyTitle("Instalador de los tramos de España")]
[assembly: AssemblyProduct("Tramos de España para art of rally")]
[assembly: AssemblyCompany("SirJavs")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]

namespace InstaladorTramos
{
    internal sealed class Ventana : Form
    {
        private readonly Motor motor = new Motor();
        private readonly Label carpeta = Etiqueta(), instalada = Etiqueta(), disponible = Etiqueta(), estado = Etiqueta();
        private readonly TextBox novedades = new TextBox { Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical, Dock = DockStyle.Fill, BackColor = Color.White, TabStop = false };
        private readonly ProgressBar barra = new ProgressBar { Dock = DockStyle.Fill, Height = 14 };
        private readonly Button principal = new Button { AutoSize = true, MinimumSize = new Size(190, 38), Enabled = false, Text = "Instalar" };
        private readonly Button cambiar = new Button { AutoSize = true, Text = "Cambiar…" }, quitar = new Button { AutoSize = true, MinimumSize = new Size(0, 38), Text = "Desinstalar" };
        private string juego;
        private Publicacion ultima;
        private bool ocupado;

        internal Ventana()
        {
            Text = "Tramos de España para art of rally";
            Font = new Font("Segoe UI", 9.75f);
            AutoScaleDimensions = new SizeF(96, 96);
            AutoScaleMode = AutoScaleMode.Dpi;
            ClientSize = new Size(600, 440);
            MinimumSize = new Size(520, 400);
            StartPosition = FormStartPosition.CenterScreen;
            try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); }
            catch (Exception) { /* sin icono se puede usar igual */ }

            var t = new TableLayoutPanel { Dock = DockStyle.Fill, Padding = new Padding(18), ColumnCount = 3, RowCount = 8 };
            t.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            t.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
            t.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            for (int i = 0; i < 8; i++) t.RowStyles.Add(i == 5 ? new RowStyle(SizeType.Percent, 100) : new RowStyle(SizeType.AutoSize));
            var titulo = new Label { Text = "Tramos de España", AutoSize = true, Font = new Font("Segoe UI Semibold", 13f), Margin = new Padding(3, 0, 3, 12) };
            t.Controls.Add(titulo, 0, 0); t.SetColumnSpan(titulo, 3);
            Fila(t, 1, "Juego", carpeta); t.Controls.Add(cambiar, 2, 1);
            Fila(t, 2, "Instalada", instalada);
            Fila(t, 3, "Disponible", disponible);
            var n = new Label { Text = "Novedades", AutoSize = true, ForeColor = Color.DimGray, Margin = new Padding(3, 10, 3, 3) };
            t.Controls.Add(n, 0, 4); t.SetColumnSpan(n, 3);
            t.Controls.Add(novedades, 0, 5); t.SetColumnSpan(novedades, 3);
            var pie = new TableLayoutPanel { Dock = DockStyle.Fill, AutoSize = true, ColumnCount = 1, Margin = new Padding(0, 10, 0, 8) };
            pie.Controls.Add(estado); pie.Controls.Add(barra);
            t.Controls.Add(pie, 0, 6); t.SetColumnSpan(pie, 3);
            var botones = new FlowLayoutPanel { Dock = DockStyle.Fill, AutoSize = true, FlowDirection = FlowDirection.RightToLeft, Margin = new Padding(0) };
            botones.Controls.Add(principal); botones.Controls.Add(quitar);
            t.Controls.Add(botones, 0, 7); t.SetColumnSpan(botones, 3);
            Controls.Add(t);
            AcceptButton = principal;

            principal.Click += async delegate { if (ultima == null) await Consultar(); else await Instalar(); };
            quitar.Click += async delegate { await Quitar(); };
            cambiar.Click += delegate { Elegir(); };
            FormClosing += (s, e) => { if (ocupado) { e.Cancel = true; estado.Text = "Espera a que termine; no tardará."; } };
            Shown += async delegate
            {
                juego = Recordada() ?? Motor.BuscarJuego();
                Pintar();
                await Consultar();
            };
        }

        private static Label Etiqueta() { return new Label { AutoSize = false, AutoEllipsis = true, Dock = DockStyle.Fill, TextAlign = ContentAlignment.MiddleLeft, Height = 26 }; }

        private static void Fila(TableLayoutPanel t, int fila, string nombre, Label valor)
        {
            t.Controls.Add(new Label { Text = nombre, AutoSize = true, ForeColor = Color.DimGray, Margin = new Padding(3, 7, 14, 5) }, 0, fila);
            t.Controls.Add(valor, 1, fila);
        }

        private void Pintar()
        {
            Version v = juego == null ? null : Motor.Instalada(juego);
            carpeta.Text = juego ?? "No lo encuentro: pulsa «Cambiar…» y elige su carpeta";
            instalada.Text = juego == null ? "—" : v == null ? "No está instalado" : v.ToString(3);
            disponible.Text = ultima == null ? "—" : ultima.Version.ToString(3) + "  (" + Math.Max(1, ultima.Bytes / 1048576) + " MB)";
            novedades.Text = ultima == null ? "" : ultima.Novedades.Replace("\r", "").Replace("\n", Environment.NewLine);
            principal.Text = ultima == null ? "Volver a comprobar" : v == null ? "Instalar" : ultima.Version > v ? "Actualizar a la " + ultima.Version.ToString(3) : "Reinstalar";
            principal.Enabled = !ocupado && (ultima == null || juego != null);
            quitar.Visible = v != null;
            quitar.Enabled = cambiar.Enabled = !ocupado;
            if (ocupado || ultima == null) return;
            barra.Value = 0;
            estado.Text = juego == null ? "" : v == null ? (Motor.TieneBepInEx(juego) ? "Listo para instalar." : "También se instalará BepInEx, que el mod necesita.")
                : ultima.Version > v ? "Hay una versión nueva." : "Ya tienes la última versión.";
        }

        private async Task Consultar()
        {
            await Hacer("Buscando versiones…", () => ultima = motor.Ultima(), null);
        }

        private async Task Instalar()
        {
            Version antes = Motor.Instalada(juego);
            await Hacer("Preparando…", () => motor.Instalar(juego, ultima),
                (antes == null ? "Instalado." : "Actualizado a la " + ultima.Version.ToString(3) + ".") + " Abre el juego y busca el país «españa».");
        }

        private async Task Quitar()
        {
            if (MessageBox.Show(this, "Se quitarán los tramos de España. BepInEx y tus otros mods se quedan como están.\n\n¿Desinstalar?", Text, MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) != DialogResult.Yes) return;
            await Hacer("Desinstalando…", () => motor.Desinstalar(juego), "Desinstalado.");
        }

        private async Task Hacer(string que, Action tarea, string alAcabar)
        {
            ocupado = true;
            Pintar();
            estado.Text = que;
            barra.Style = ProgressBarStyle.Marquee;
            motor.Progreso = (paso, p) => BeginInvoke((Action)(() =>
            {
                if (!ocupado) return;
                estado.Text = paso + (p >= 0 && p < 100 ? "… " + p + " %" : "…");
                barra.Style = p < 0 ? ProgressBarStyle.Marquee : ProgressBarStyle.Continuous;
                if (p >= 0) barra.Value = p;
            }));
            Exception fallo = null;
            try { await Task.Run(tarea); }
            catch (Exception ex) { fallo = ex; }
            ocupado = false;
            barra.Style = ProgressBarStyle.Continuous;
            barra.Value = 0;
            Pintar();
            if (fallo == null) { if (alAcabar != null) { estado.Text = alAcabar; barra.Value = 100; } return; }
            estado.Text = "No se ha podido completar.";
            if (fallo is UnauthorizedAccessException && !EsAdministrador()) { PedirAdministrador(); return; }
            string texto = fallo is Aviso ? fallo.Message
                : fallo is IOException ? "No se ha podido cambiar un archivo. Comprueba que el juego esté cerrado y vuelve a intentarlo.\n\n" + fallo.Message
                : "Error inesperado:\n\n" + fallo;
            MessageBox.Show(this, texto, Text, MessageBoxButtons.OK, MessageBoxIcon.Warning);
        }

        private static bool EsAdministrador()
        {
            using (var yo = System.Security.Principal.WindowsIdentity.GetCurrent())
                return new System.Security.Principal.WindowsPrincipal(yo).IsInRole(System.Security.Principal.WindowsBuiltInRole.Administrator);
        }

        private void PedirAdministrador()
        {
            if (MessageBox.Show(this, "Windows no deja escribir en la carpeta del juego.\n\n¿Abrir el instalador como administrador?", Text, MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return;
            try
            {
                Process.Start(new ProcessStartInfo(Application.ExecutablePath) { Verb = "runas", UseShellExecute = true });
                Close();
            }
            catch (System.ComponentModel.Win32Exception) { estado.Text = "Cancelado."; }
        }

        // ---------------------------------------------------------------- carpeta elegida a mano

        private static string Nota { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "TramosDeEspana", "juego.txt"); } }

        private static string Recordada()
        {
            try { string c = File.Exists(Nota) ? File.ReadAllText(Nota).Trim() : null; return Motor.EsElJuego(c) ? c : null; }
            catch (Exception) { return null; }
        }

        private void Elegir()
        {
            using (var d = new FolderBrowserDialog { Description = "Elige la carpeta donde está artofrally.exe", SelectedPath = juego ?? "", ShowNewFolderButton = false })
            {
                if (d.ShowDialog(this) != DialogResult.OK) return;
                if (!Motor.EsElJuego(d.SelectedPath)) { MessageBox.Show(this, "En esa carpeta no está artofrally.exe.", Text, MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
                juego = d.SelectedPath;
            }
            try { Directory.CreateDirectory(Path.GetDirectoryName(Nota)); File.WriteAllText(Nota, juego); }
            catch (Exception) { /* solo se pierde el recuerdo: la próxima vez habrá que elegirla de nuevo */ }
            Pintar();
        }

        [STAThread]
        private static void Main()
        {
            // GitHub exige TLS 1.2, que en algunos Windows no viene activado para .NET.
            ServicePointManager.SecurityProtocol |= SecurityProtocolType.Tls12;
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new Ventana());
        }
    }
}
