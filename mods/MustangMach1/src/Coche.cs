using System;
using System.IO;
using I2.Loc;

namespace MustangMach1
{
    /// <summary>Ficha del coche: identidad, datos del garaje y física.</summary>
    internal static class Coche
    {
        public const string Nombre = "mustang mach 1";
        public const string Prefab = "Car_ModMustangMach1";
        public const string Estadisticas = "mod_mustangmach1_";
        public const string ClaveHistoria = "mod_mustangmach1";

        /// <summary>Coche del juego que presta carrocería, ruedas, luces y sonidos.</summary>
        public const string PrefabBase = "Car_Datsun240z";
        /// <summary>Coche V8 del juego que presta el sonido del motor.</summary>
        public const string PrefabSonido = "Car_F308";
        /// <summary>Coche del mismo grupo que se guarda en la partida por si se desinstala el mod.</summary>
        public const string PrefabReserva = "Car_Escort_V1";

        public const string RaizPrefabs = "Prefabs/Cars/";
        public const string RutaPrefab = RaizPrefabs + Prefab + "/" + Prefab;

        private static string _ultimoError;

        public static bool Es(Car coche)
        {
            return coche != null && coche.prefabName == Prefab;
        }

        public static bool EstaElegido()
        {
            var temporada = GameModeManager.GetSeasonDataCurrentGameMode();
            return temporada != null && Es(temporada.SelectedCar);
        }

        public static Car Crear(int indice)
        {
            var ficha = new Car.CarStats(0, null, 0, null, "v8 - 335 hp", 4,
                CarSpecs.Tranny.RWD, CarSpecs.EngineAspiration.NATURAL, CarSpecs.Country.AMERICA,
                ClaveHistoria, Estadisticas + "odo", Estadisticas + "pod", Estadisticas + "events");
            return new Car(Nombre, indice, Prefab, new Livery(Prefab), Car.CarClass.GROUP_2, ficha);
        }

        public static string Historia(string idioma)
        {
            if (idioma != null && idioma.StartsWith("es", StringComparison.OrdinalIgnoreCase))
                return "Un cupé americano de 1969 con un V8 de siete litros y mucho peso sobre el eje delantero. " +
                       "Corre como nadie en las rectas; frenarlo y meterlo en una horquilla es cosa tuya.";
            return "An American coupe from 1969 with a seven-litre V8 and a lot of weight over the front axle. " +
                   "Nothing in its group is faster in a straight line; stopping it for a hairpin is your problem.";
        }

        public static string HistoriaEnIdiomaActual()
        {
            return Historia(LocalizationManager.CurrentLanguageCode);
        }

        /// <summary>Lee fisica.txt cada vez que se carga un tramo, para poder ajustarla sin reiniciar.</summary>
        public static string LeerFisica()
        {
            string ruta = Path.Combine(Plugin.Carpeta, "fisica.txt");
            try
            {
                string texto = File.ReadAllText(ruta);
                if (texto.Contains("[body]") && texto.Contains("[engine]") && texto.Contains("[transmission]"))
                    return texto;
                Avisar("fisica.txt está incompleto; se usa la física normal del Grupo 2.");
            }
            catch (Exception ex)
            {
                Avisar("No se puede leer fisica.txt; se usa la física normal del Grupo 2. " + ex.Message);
            }
            return null;
        }

        private static void Avisar(string mensaje)
        {
            if (mensaje == _ultimoError) return;
            _ultimoError = mensaje;
            Plugin.Registro.LogWarning(mensaje);
        }
    }
}
