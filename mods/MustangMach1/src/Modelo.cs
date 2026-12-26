using System;
using System.Collections.Generic;
using System.IO;
using BepInEx.Configuration;
using UnityEngine;

namespace MustangMach1
{
    internal static class AjustesModelo
    {
        public static ConfigEntry<float> Altura;

        public static void Leer(ConfigFile c)
        {
            Altura = c.Bind("Carroceria", "Altura", 0f,
                "Sube (positivo) o baja (negativo) la carrocería respecto a las ruedas. Por ejemplo, -0.05. Se aplica al reiniciar.");
        }
    }

    /// <summary>
    /// Carrocería y ruedas del Mustang, de modelo/mustang.obj. El archivo lo genera herramientas/convertir.py, ya a escala
    /// y colocado respecto al origen del coche. Si falta, el coche conserva la carrocería base.
    /// </summary>
    internal sealed class Modelo
    {
        // Medidas que da convertir.py.
        private const float EjeDelantero = 1.557f, EjeTrasero = -1.247f, MediaVia = 0.742f;

        private static bool _buscado;
        private static Modelo _cargado;

        private readonly List<ArchivoObj.Parte> _partes;
        private readonly List<Mesh> _mallas = new List<Mesh>();

        public static Modelo Cargado
        {
            get
            {
                if (_buscado) return _cargado;
                _buscado = true;
                string ruta = Path.Combine(Path.Combine(Plugin.Carpeta, "modelo"), "mustang.obj");
                try
                {
                    _cargado = new Modelo(ruta);
                }
                catch (Exception ex)
                {
                    Plugin.Registro.LogError("No se puede cargar modelo/mustang.obj; se usa la carrocería base. " + ex);
                }
                return _cargado;
            }
        }

        private Modelo(string ruta)
        {
            _partes = ArchivoObj.Leer(ruta).Partes;
            foreach (string objeto in new[] { "carroceria", "rueda_izq", "rueda_der" })
                if (!_partes.Exists(p => p.Objeto == objeto)) throw new InvalidDataException("falta la pieza " + objeto);

            int triangulos = 0;
            foreach (ArchivoObj.Parte parte in _partes)
            {
                _mallas.Add(Malla(parte, Quaternion.identity, 1f));
                triangulos += parte.Triangulos.Count / 3;
            }
            Plugin.Registro.LogInfo("Carrocería del Mustang cargada: " + triangulos + " triángulos.");
        }

        private static Mesh Malla(ArchivoObj.Parte parte, Quaternion giro, float escala)
        {
            var malla = new Mesh { name = "Mustang_" + parte.Objeto, hideFlags = HideFlags.DontUnloadUnusedAsset };
            if (parte.Vertices.Count > 65535) malla.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
            malla.SetVertices(parte.Vertices.ConvertAll(v => giro * v * escala));
            malla.SetNormals(parte.Normales.ConvertAll(n => giro * n));
            malla.SetUVs(0, parte.Uvs);
            malla.SetTriangles(parte.Triangulos, 0);
            malla.RecalculateBounds();
            return malla;
        }

        public static void AplicarA(GameObject coche, Material pintura)
        {
            Modelo modelo = Cargado;
            if (modelo == null) return;

            Transform raiz = coche.transform;
            // El juego enciende estos dos materiales, así que los faros y frenos del Mustang los comparten.
            Material faros = pintura, frenos = pintura;
            Transform carroceriaBase = raiz.Find("Body");
            foreach (MeshRenderer pieza in coche.GetComponentsInChildren<MeshRenderer>(true))
            {
                Material material = pieza.sharedMaterial;
                if (material != null && material.name.StartsWith("WhiteHeadlightEmissive", StringComparison.Ordinal)) faros = material;
                if (material != null && material.name.StartsWith("BrakeLightEmissive", StringComparison.Ordinal)) frenos = material;
                // Se ocultan sin borrarlas: el juego sigue buscando estas piezas.
                if (pieza.transform.IsChildOf(carroceriaBase) || pieza.name.StartsWith("headlights_", StringComparison.Ordinal))
                    pieza.enabled = false;
            }
            // La oclusión del coche base no corresponde a esta textura.
            pintura.SetTexture("_AOMap", Texture2D.whiteTexture);

            var grupo = new GameObject("Mustang") { layer = coche.layer };
            grupo.transform.SetParent(raiz, false);
            grupo.transform.localPosition = Vector3.up * AjustesModelo.Altura.Value;
            for (int i = 0; i < modelo._partes.Count; i++)
            {
                string objeto = modelo._partes[i].Objeto;
                if (objeto.StartsWith("rueda", StringComparison.Ordinal)) continue;
                // Con "headlights_" en el nombre, el juego apaga los faros de los fantasmas.
                var pieza = new GameObject(objeto == "faros" ? "headlights_mustang" : objeto) { layer = coche.layer };
                pieza.transform.SetParent(grupo.transform, false);
                pieza.AddComponent<MeshFilter>().sharedMesh = modelo._mallas[i];
                pieza.AddComponent<MeshRenderer>().sharedMaterial = objeto == "faros" ? faros : objeto == "frenos" ? frenos : pintura;
            }

            modelo.PonerRuedas(raiz.Find("Wheels"));
            Recolocar(raiz);
        }

        private void PonerRuedas(Transform ruedas)
        {
            string[] nombres = { "WheelFL", "WheelFR", "WheelRL", "WheelRR" };
            for (int i = 0; i < nombres.Length; i++)
            {
                Transform rueda = ruedas.Find(nombres[i]);
                bool izquierda = i % 2 == 0;
                rueda.localPosition = new Vector3(izquierda ? -MediaVia : MediaVia, rueda.localPosition.y, i < 2 ? EjeDelantero : EjeTrasero);

                // El juego busca la malla por este nombre y ya trae su propio giro y escala, que aquí se compensan.
                Transform visible = rueda.Find(nombres[i] + "/w" + i);
                ArchivoObj.Parte parte = _partes.Find(p => p.Objeto == (izquierda ? "rueda_izq" : "rueda_der"));
                visible.GetComponent<MeshFilter>().sharedMesh =
                    Malla(parte, Quaternion.Inverse(visible.localRotation), 1f / visible.localScale.x);
            }
        }

        /// <summary>Lleva luces, humo y zona de choque a las medidas del Mustang.</summary>
        private static void Recolocar(Transform raiz)
        {
            Transform choque = raiz.Find("Collider");
            choque.localScale = Vector3.Scale(choque.localScale, new Vector3(1f, 1f, 1.09f));

            const string luces = "PrefabSpawns/Lights/", humo = "PrefabSpawns/Particles/";
            Mover(raiz, luces + "Headlights/Headlights", p => p + Vector3.forward * 0.42f);
            Mover(raiz, luces + "Headlights/HeadLightStock_MainMenu", p => p + Vector3.forward * 0.42f);
            Mover(raiz, luces + "Brakelights/BrakeLight L", p => new Vector3(-0.42f, 0.02f, -2.42f));
            Mover(raiz, luces + "Brakelights/BrakeLight R", p => new Vector3(0.42f, 0.02f, -2.42f));
            Mover(raiz, luces + "Backfire/Backfire L", p => new Vector3(-0.54f, -0.29f, -2.42f));
            Mover(raiz, humo + "Exhaust1", p => new Vector3(-0.54f, -0.29f, -2.42f));
        }

        private static void Mover(Transform raiz, string ruta, Func<Vector3, Vector3> cambio)
        {
            Transform punto = raiz.Find(ruta);
            if (punto != null) punto.localPosition = cambio(punto.localPosition);
        }
    }
}
