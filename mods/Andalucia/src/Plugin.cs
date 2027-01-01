using System;
using System.IO;
using BepInEx;
using BepInEx.Logging;
using HarmonyLib;
using UnityEngine.SceneManagement;

namespace Andalucia
{
    [BepInPlugin(Guid, Nombre, Version)]
    public class Plugin : BaseUnityPlugin
    {
        public const string Guid = "es.sirjavs.artofrally.andalucia";
        public const string Nombre = "Andalucia";
        public const string Version = "0.4.0";

        /// <summary>Número de la escena del menú principal.</summary>
        private const int Menu = 3;

        internal static ManualLogSource Registro = new ManualLogSource(Nombre);

        private void Awake()
        {
            Registro = Logger;
            var fichas = Tramo.Leer(Path.GetDirectoryName(Info.Location));
            if (fichas.Count == 0) return;   // Leer ya ha dejado el motivo en el registro
            Tramo.Registrar(fichas);
            // Los parches esperan al menú: tocar antes AreaManager obligaría al juego a cargar los idiomas
            // sin haber arrancado del todo.
            SceneManager.sceneLoaded += AlCargarEscena;
        }

        private static void AlCargarEscena(Scene escena, LoadSceneMode modo)
        {
            if (escena.buildIndex != Menu) return;
            SceneManager.sceneLoaded -= AlCargarEscena;
            var harmony = new Harmony(Guid);
            try
            {
                Parches.Aplicar(harmony);
            }
            catch (Exception ex)
            {
                // Mejor sin tramos que con los menús a medias.
                harmony.UnpatchSelf();
                Tramo.Quitar();
                Registro.LogError("No se ha podido activar el mod; el juego sigue sin cambios. " + ex);
                return;
            }
            Registro.LogInfo(Nombre + " " + Version + " activo.");
        }
    }
}
