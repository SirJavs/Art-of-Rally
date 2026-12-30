using System;
using System.Collections.Generic;
using System.Reflection;
using System.Reflection.Emit;
using HarmonyLib;

namespace Andalucia
{
    internal static class Parches
    {
        private static readonly Type[] Todos = { typeof(NombreEnMenus), typeof(NombreDelPais), typeof(ZonaElegida), typeof(TramoGuardado), typeof(FirmeGuardado) };

        public static void Aplicar(Harmony harmony)
        {
            foreach (Type parche in Todos)
                harmony.CreateClassProcessor(parche).Patch();
        }

        /// <summary>Los selectores de país ya añaden la zona si tiene tramos, pero la llaman «custom».</summary>
        [HarmonyPatch]
        private static class NombreEnMenus
        {
            private static IEnumerable<MethodBase> TargetMethods()
            {
                yield return Buscar(typeof(CustomButtonEvents_TimeChaser), "Refresh");
                yield return Buscar(typeof(CustomButtonEvents), "Init");
            }

            private static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> codigo, MethodBase original)
            {
                int cambios = 0;
                var salida = new List<CodeInstruction>(codigo);
                foreach (CodeInstruction i in salida)
                {
                    if (i.opcode != OpCodes.Ldstr || (string)i.operand != "custom") continue;
                    i.operand = Tramo.Pais;
                    cambios++;
                }
                if (cambios == 0) throw new InvalidOperationException("no hay nombre que cambiar en " + original.DeclaringType + "." + original.Name);
                return salida;
            }
        }

        [HarmonyPatch(typeof(AreaManager), "GetAreaStringLocalized")]
        private static class NombreDelPais
        {
            private static void Postfix(AreaManager.Areas __0, ref string __result)
            {
                if (__0 == AreaManager.Areas.CUSTOM) __result = Tramo.Pais;
            }
        }

        /// <summary>
        /// Los menús usan como zona la posición en la lista. Sin el DLC de Australia la lista tiene un país
        /// menos y nuestra zona cae en su hueco, que está vacío. Se cambian las llamadas de los menús y no
        /// RallyData.SetArea: es tan corta que el motor la incrusta en ellos y un parche ahí no se ejecuta.
        /// </summary>
        [HarmonyPatch]
        private static class ZonaElegida
        {
            private static IEnumerable<MethodBase> TargetMethods()
            {
                yield return Buscar(typeof(TimeChaserModeSetup), "Init");
                yield return Buscar(typeof(CustomButtonEvents_TimeChaser), "Refresh");
                yield return Buscar(typeof(CustomButtonEvents_TimeChaser), "DoLeftSelectedEvent");
                yield return Buscar(typeof(CustomButtonEvents_TimeChaser), "DoRightSelectedEvent");
                yield return Buscar(typeof(CustomButtonEvents), "Save");
            }

            private static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> codigo, MethodBase original)
            {
                MethodBase deserie = Buscar(typeof(RallyData), "SetArea");
                MethodInfo nuestra = AccessTools.Method(typeof(ZonaElegida), nameof(Fijar));
                int cambios = 0;
                var salida = new List<CodeInstruction>(codigo);
                foreach (CodeInstruction i in salida)
                {
                    if (!deserie.Equals(i.operand)) continue;
                    i.opcode = OpCodes.Call;
                    i.operand = nuestra;
                    cambios++;
                }
                if (cambios == 0) throw new InvalidOperationException("no hay zona que cambiar en " + original.DeclaringType + "." + original.Name);
                return salida;
            }

            private static void Fijar(RallyData rally, int posicion)
            {
                var zona = (AreaManager.Areas)posicion;
                if (zona == AreaManager.Areas.AUSTRALIA && !AreaManager.AreaDictionary.ContainsKey(zona)) zona = AreaManager.Areas.CUSTOM;
                rally.CurrentArea = zona;
            }
        }

        /// <summary>
        /// Al reanudar un rally guardado, el juego repasa sus tramos y los busca por número de escena. Todos los
        /// tramos propios usan la misma, así que siempre encontraría el primero; aquí se buscan por su nombre.
        /// </summary>
        [HarmonyPatch(typeof(Stage), "ResetStageInfo")]
        private static class TramoGuardado
        {
            private static bool Prefix(Stage __instance)
            {
                Stage actual = PorNombre(__instance);
                if (actual == null) return true;
                string antes = __instance.LeaderboardStagePrefixString, ahora = actual.LeaderboardStagePrefixString;
                // La huella cambia si una versión nueva del mod retoca el tramo.
                if (!string.IsNullOrEmpty(antes) && antes != ahora && __instance.LeaderboardString != null)
                    __instance.LeaderboardString = __instance.LeaderboardString.Replace(antes, ahora);
                __instance.LeaderboardStagePrefixString = ahora;
                __instance.Distance = actual.Distance;
                return false;
            }
        }

        [HarmonyPatch(typeof(Location), "ResetRoadSurface")]
        private static class FirmeGuardado
        {
            private static bool Prefix(Location __instance)
            {
                Stage actual = PorNombre(__instance);
                if (actual == null) return true;
                __instance.RoadSurfacePrimary = actual.RoadSurfacePrimary;
                __instance.RoadSurfaceSecondary = actual.RoadSurfaceSecondary;
                return false;
            }
        }

        private static Stage PorNombre(Location guardado)
        {
            Area zona;
            if (guardado.Area != AreaManager.Areas.CUSTOM || !AreaManager.AreaDictionary.TryGetValue(AreaManager.Areas.CUSTOM, out zona)) return null;
            return zona.stageList.Find(t => t.Name == guardado.Name);
        }

        private static MethodBase Buscar(Type tipo, string nombre)
        {
            MethodBase m = AccessTools.Method(tipo, nombre);
            if (m == null) throw new MissingMethodException(tipo.Name, nombre);
            return m;
        }
    }
}
