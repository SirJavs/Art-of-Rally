using System;
using System.Collections.Generic;
using System.Reflection;
using System.Reflection.Emit;
using HarmonyLib;
using UnityEngine;

namespace MustangMach1
{
    internal static class Parches
    {
        private static readonly Type[] Todos =
        {
            typeof(AlCrearLista), typeof(ListaDeClasificaciones), typeof(PrefabsDelGrupo), typeof(Garaje), typeof(Fisica),
            typeof(Recursos), typeof(Historia), typeof(LeerEstadistica), typeof(SumarEstadistica), typeof(SumarEstadisticaDecimal),
            typeof(NoSubirTiempos), typeof(NoGuardarTiempoLocal),
            typeof(GuardarCarrera), typeof(GuardarTemporada), typeof(CargarCarrera), typeof(CargarTemporada)
        };

        public static void Aplicar(Harmony harmony)
        {
            foreach (Type parche in Todos)
                harmony.CreateClassProcessor(parche).Patch();
            // No se puede forzar aquí la creación de la lista: consulta los DLC y Steam aún no ha arrancado.
            // Si ya existiera, basta con añadir el coche.
            var lista = (List<Car>)AccessTools.Field(typeof(CarManager), "sixtiesCarList").GetValue(null);
            if (lista != null) AlCrearLista.Anadir(lista, (List<Car>)AccessTools.Field(typeof(CarManager), "allCarsList").GetValue(null));
        }

        // ---------- Listas de coches ----------

        [HarmonyPatch(typeof(CarManager), "Init")]
        private static class AlCrearLista
        {
            private static void Postfix(List<Car> ___sixtiesCarList, List<Car> ___allCarsList)
            {
                Anadir(___sixtiesCarList, ___allCarsList);
            }

            internal static void Anadir(List<Car> grupo, List<Car> todos)
            {
                if (grupo.Exists(Coche.Es)) return;
                Car coche = Coche.Crear(grupo.Count);
                grupo.Add(coche);
                todos.Add(coche);
            }
        }

        /// <summary>Las clasificaciones online identifican los coches por su posición, así que esta lista queda intacta.</summary>
        [HarmonyPatch(typeof(CarManager), "ReadOnlySixtiesCarList", MethodType.Getter)]
        private static class ListaDeClasificaciones
        {
            private static void Postfix(List<Car> __result) { __result.RemoveAll(Coche.Es); }
        }

        /// <summary>Permite que los fantasmas locales usen el coche.</summary>
        [HarmonyPatch(typeof(CarManager), "GetCurrentPrefabCarsForClass")]
        private static class PrefabsDelGrupo
        {
            private static void Postfix(Car.CarClass theClass, List<string> __result)
            {
                if (theClass == Car.CarClass.GROUP_2) __result.Add(Coche.Prefab);
            }
        }

        // ---------- Garaje, modelo y física ----------

        [HarmonyPatch(typeof(CarChooserManager), "Awake")]
        private static class Garaje
        {
            private static void Prefix(CarChooserManager __instance) { Prefabs.PrepararGaraje(__instance.transform); }
        }

        [HarmonyPatch(typeof(Setup), "LoadFromFile")]
        private static class Fisica
        {
            private static void Postfix(Setup __instance, ref string ___setupFileText, bool __result)
            {
                if (!__result || !__instance.name.StartsWith(Coche.Prefab, StringComparison.Ordinal)) return;
                string texto = Coche.LeerFisica();
                if (texto != null) ___setupFileText = texto;
            }
        }

        /// <summary>El coche no existe en los archivos del juego: estas cargas pasan por el mod.</summary>
        [HarmonyPatch]
        private static class Recursos
        {
            private static IEnumerable<MethodBase> TargetMethods()
            {
                yield return Buscar(typeof(PlayerManager), "CreateCar");
                yield return Buscar(typeof(GhostManager), "InitializeGhost");
                yield return Buscar(typeof(Livery), "LoadLiveryTextureInternal");
                yield return Buscar(typeof(CarMaterialManager), "LoadLiveryAndDirtTextures");
            }

            private static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> codigo, MethodBase original)
            {
                MethodInfo objeto = AccessTools.Method(typeof(Prefabs), nameof(Prefabs.Cargar));
                MethodInfo textura = AccessTools.Method(typeof(Prefabs), nameof(Prefabs.CargarTextura));
                int cambios = 0;
                var salida = new List<CodeInstruction>(codigo);
                foreach (CodeInstruction i in salida)
                {
                    var m = i.operand as MethodInfo;
                    if (i.opcode != OpCodes.Call || m == null || m.DeclaringType != typeof(Resources) || m.Name != "Load") continue;
                    if (m.GetParameters().Length != 1) continue;
                    if (!m.IsGenericMethod) i.operand = objeto;
                    else if (m.GetGenericArguments()[0] == typeof(Texture)) i.operand = textura;
                    else continue;
                    cambios++;
                }
                if (cambios == 0) throw new InvalidOperationException("no hay cargas que cambiar en " + original.Name);
                return salida;
            }
        }

        [HarmonyPatch(typeof(Car.CarStats), "GetLoreStringLocalized")]
        private static class Historia
        {
            private static bool Prefix(Car.CarStats __instance, ref string __result)
            {
                if (__instance.LoreKey != Coche.ClaveHistoria) return true;
                __result = Coche.HistoriaEnIdiomaActual();
                return false;
            }
        }

        // ---------- Estadísticas: Steam no conoce este coche, se guardan en la configuración del mod ----------

        private static bool EsPropia(string id) { return id != null && id.StartsWith(Coche.Estadisticas, StringComparison.Ordinal); }

        private static BepInEx.Configuration.ConfigEntry<int> Contador(string id)
        {
            return Plugin.Ajustes.Bind("Estadisticas", id.Substring(Coche.Estadisticas.Length), 0, "Contador del garaje.");
        }

        private static readonly Type[] Plataformas = { typeof(PlatformSteam), typeof(PlatformUnify) };

        [HarmonyPatch]
        private static class LeerEstadistica
        {
            private static IEnumerable<MethodBase> TargetMethods() { return EnPlataformas("GetIntStat", typeof(string)); }
            private static bool Prefix(string __0, ref int __result)
            {
                if (!EsPropia(__0)) return true;
                __result = Contador(__0).Value;
                return false;
            }
        }

        [HarmonyPatch]
        private static class SumarEstadistica
        {
            private static IEnumerable<MethodBase> TargetMethods() { return EnPlataformas("IncrementStat", typeof(string), typeof(int)); }
            private static bool Prefix(string __0, int __1)
            {
                if (!EsPropia(__0)) return true;
                Contador(__0).Value += __1;
                return false;
            }
        }

        [HarmonyPatch]
        private static class SumarEstadisticaDecimal
        {
            private static IEnumerable<MethodBase> TargetMethods() { return EnPlataformas("IncrementStat", typeof(string), typeof(float)); }
            private static bool Prefix(string __0, float __1)
            {
                if (!EsPropia(__0)) return true;
                Contador(__0).Value += (int)__1;
                return false;
            }
        }

        // ---------- Clasificaciones ----------

        [HarmonyPatch]
        private static class NoSubirTiempos
        {
            private static IEnumerable<MethodBase> TargetMethods() { return EnPlataformas("UploadScore"); }
            private static bool Prefix()
            {
                if (!Coche.EstaElegido()) return true;
                Plugin.Registro.LogInfo("Tiempo hecho con un coche de mod: no se sube a la clasificación.");
                return false;
            }
        }

        [HarmonyPatch(typeof(LeaderboardScreenUpdater), "SetLocalTime")]
        private static class NoGuardarTiempoLocal
        {
            private static bool Prefix() { return !Coche.EstaElegido(); }
        }

        // ---------- Partidas guardadas ----------
        // En el archivo se escribe un coche del juego, para que la partida siga abriéndose si se quita el mod.
        // Al cargar, el nombre indica que era el Mustang y se restaura.

        internal static List<Car> Disfrazar(IEnumerable<Season> temporadas)
        {
            var cambiados = new List<Car>();
            foreach (Season t in temporadas)
                if (t != null && Coche.Es(t.SelectedCar))
                {
                    t.SelectedCar.prefabName = Coche.PrefabReserva;
                    cambiados.Add(t.SelectedCar);
                }
            return cambiados;
        }

        internal static void Restaurar(List<Car> coches)
        {
            if (coches == null) return;
            foreach (Car coche in coches) coche.prefabName = Coche.Prefab;
        }

        internal static void Reconocer(IEnumerable<Season> temporadas)
        {
            foreach (Season t in temporadas)
                if (t != null && t.SelectedCar != null && t.SelectedCar.name == Coche.Nombre)
                    t.SelectedCar.prefabName = Coche.Prefab;
        }

        internal static IEnumerable<Season> Temporadas(CareerData datos)
        {
            if (datos == null) yield break;
            foreach (FieldInfo campo in typeof(CareerData).GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic))
                if (campo.FieldType == typeof(Season))
                    yield return (Season)campo.GetValue(datos);
        }

        [HarmonyPatch(typeof(SaveManager), "SaveCareerData")]
        private static class GuardarCarrera
        {
            private static void Prefix(CareerData __0, out List<Car> __state) { __state = Disfrazar(Temporadas(__0)); }
            private static void Finalizer(List<Car> __state) { Restaurar(__state); }
        }

        [HarmonyPatch]
        private static class GuardarTemporada
        {
            private static IEnumerable<MethodBase> TargetMethods()
            {
                yield return Buscar(typeof(SaveManager), "SaveSeasonData");
                yield return Buscar(typeof(SaveManager), "SaveWeeklyData");
            }
            private static void Prefix(Season __0, out List<Car> __state) { __state = Disfrazar(new[] { __0 }); }
            private static void Finalizer(List<Car> __state) { Restaurar(__state); }
        }

        [HarmonyPatch(typeof(SaveManager), "LoadCareerData")]
        private static class CargarCarrera
        {
            private static void Postfix(CareerData __result) { Reconocer(Temporadas(__result)); }
        }

        [HarmonyPatch(typeof(SaveManager), "LoadSeasonData")]
        private static class CargarTemporada
        {
            private static void Postfix(Season __result) { Reconocer(new[] { __result }); }
        }

        // ---------- Utilidades ----------

        private static MethodBase Buscar(Type tipo, string nombre, params Type[] parametros)
        {
            MethodBase m = parametros.Length == 0 ? AccessTools.Method(tipo, nombre) : AccessTools.Method(tipo, nombre, parametros);
            if (m == null) throw new MissingMethodException(tipo.Name, nombre);
            return m;
        }

        private static IEnumerable<MethodBase> EnPlataformas(string nombre, params Type[] parametros)
        {
            foreach (Type tipo in Plataformas) yield return Buscar(tipo, nombre, parametros);
        }
    }
}
