using System;
using System.IO;
using BepInEx;
using BepInEx.Configuration;
using BepInEx.Logging;
using HarmonyLib;

namespace MustangMach1
{
    [BepInPlugin(Guid, Nombre, Version)]
    public class Plugin : BaseUnityPlugin
    {
        public const string Guid = "es.sirjavs.artofrally.mustangmach1";
        public const string Nombre = "Mustang Mach 1";
        public const string Version = "0.2.0";

        internal static ManualLogSource Registro = new ManualLogSource(Nombre);
        internal static string Carpeta = ".";
        internal static ConfigFile Ajustes;

        private void Awake()
        {
            Registro = Logger;
            Carpeta = Path.GetDirectoryName(Info.Location);
            Ajustes = Config;
            AjustesModelo.Leer(Config);

            var harmony = new Harmony(Guid);
            try
            {
                Parches.Aplicar(harmony);
            }
            catch (Exception ex)
            {
                // Mejor sin coche que con el juego a medias.
                harmony.UnpatchSelf();
                Registro.LogError("No se ha podido activar el mod; el juego sigue sin cambios. " + ex);
                return;
            }
            Registro.LogInfo(Nombre + " " + Version + " activo.");
        }
    }
}
