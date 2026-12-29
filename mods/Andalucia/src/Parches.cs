using System;
using System.Collections.Generic;
using System.Reflection;
using System.Reflection.Emit;
using HarmonyLib;

namespace Andalucia
{
    internal static class Parches
    {
        private static readonly Type[] Todos = { typeof(NombreEnMenus), typeof(NombreDelPais), typeof(PosicionSinAustralia) };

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
        /// menos y nuestra zona cae en su hueco, que está vacío.
        /// </summary>
        [HarmonyPatch(typeof(RallyData), "SetArea")]
        private static class PosicionSinAustralia
        {
            private static void Prefix(ref int __0)
            {
                if (__0 == (int)AreaManager.Areas.AUSTRALIA && !AreaManager.AreaDictionary.ContainsKey(AreaManager.Areas.AUSTRALIA))
                    __0 = (int)AreaManager.Areas.CUSTOM;
            }
        }

        private static MethodBase Buscar(Type tipo, string nombre)
        {
            MethodBase m = AccessTools.Method(tipo, nombre);
            if (m == null) throw new MissingMethodException(tipo.Name, nombre);
            return m;
        }
    }
}
