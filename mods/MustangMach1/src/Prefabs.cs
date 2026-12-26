using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using Object = UnityEngine.Object;

namespace MustangMach1
{
    /// <summary>Crea el coche a partir de uno del juego y sirve sus recursos.</summary>
    internal static class Prefabs
    {
        private const string ShaderCoche = "Custom/CarShader1";

        private static GameObject _almacen;
        private static GameObject _plantilla;
        private static readonly Dictionary<string, Texture2D> Propias = new Dictionary<string, Texture2D>();

        /// <summary>Sustituye a Resources.Load(string) en los métodos parcheados.</summary>
        public static Object Cargar(string ruta)
        {
            return ruta == Coche.RutaPrefab ? Obtener() : Resources.Load(ruta);
        }

        /// <summary>Sustituye a Resources.Load&lt;Texture&gt;(string) en los métodos parcheados.</summary>
        public static Texture CargarTextura(string ruta)
        {
            const string raiz = Coche.RaizPrefabs + Coche.Prefab + "/";
            if (ruta == null || !ruta.StartsWith(raiz, StringComparison.Ordinal))
                return Resources.Load<Texture>(ruta);

            string resto = ruta.Substring(raiz.Length);
            // Las texturas propias solo encajan en la carrocería propia.
            if (Modelo.Cargado != null)
            {
                const string carpeta = "Liveries/";
                Texture propia = resto.StartsWith(carpeta, StringComparison.Ordinal)
                    ? Propia("decoraciones", resto.Substring(carpeta.Length), false) ?? Propia("decoraciones", "1", false)
                    : Propia("modelo", "suciedad", true);
                if (propia != null) return propia;
            }
            return Resources.Load<Texture>(Coche.RaizPrefabs + Coche.PrefabBase + "/" + resto);
        }

        private static Texture2D Propia(string carpeta, string nombre, bool lineal)
        {
            string ruta = Path.Combine(Path.Combine(Plugin.Carpeta, carpeta), Path.GetFileName(nombre) + ".png");
            Texture2D textura;
            if (Propias.TryGetValue(ruta, out textura) && textura != null) return textura;
            if (!File.Exists(ruta)) return null;
            textura = Texturas.Leer(ruta, lineal);
            if (textura == null) return null;
            Propias[ruta] = textura;
            return textura;
        }

        private static Object Obtener()
        {
            if (_plantilla != null) return _plantilla;
            Object original = Resources.Load(Coche.RaizPrefabs + Coche.PrefabBase + "/" + Coche.PrefabBase);
            try
            {
                if (_almacen == null)
                {
                    // Al colgar de un objeto inactivo, la plantilla no ejecuta nada hasta que el juego la copia.
                    _almacen = new GameObject("MustangMach1_Plantillas");
                    _almacen.SetActive(false);
                    Object.DontDestroyOnLoad(_almacen);
                }
                var plantilla = (GameObject)Object.Instantiate(original, _almacen.transform);
                plantilla.name = Coche.Prefab;
                plantilla.GetComponent<Setup>().carClass = Car.CarClass.GROUP_2;
                Material pintura = SepararMateriales(plantilla);
                PonerSonido(plantilla);
                Modelo.AplicarA(plantilla, pintura);
                _plantilla = plantilla;
                return plantilla;
            }
            catch (Exception ex)
            {
                Plugin.Registro.LogError("No se ha podido montar el coche; se usa \"the zetto\" en su lugar. " + ex);
                return original;
            }
        }

        /// <summary>Añade el coche al garaje, en el hueco que le corresponde dentro del Grupo 2.</summary>
        public static void PrepararGaraje(Transform garaje)
        {
            int indice = CarManager.SixtiesCarList.FindIndex(Coche.Es);
            if (indice < 0) return;
            string hueco = (indice + 1).ToString();

            Transform grupo = garaje.Find("CarModels/60s");
            // Sin el DLC de Australia, el juego conserva ese coche en el hueco siguiente al último visible.
            Transform ocupante = grupo.Find(hueco);
            if (ocupante != null)
            {
                ocupante.name = hueco + "_original";
                ocupante.gameObject.SetActive(false);
            }

            int indiceBase = CarManager.SeventiesCarList.FindIndex(c => c.prefabName == Coche.PrefabBase);
            Transform original = garaje.Find("CarModels/70s/" + (indiceBase + 1)) ?? grupo.GetChild(0);
            GameObject copia = Object.Instantiate(original.gameObject, grupo, false);
            copia.name = hueco;
            try
            {
                Modelo.AplicarA(copia, SepararMateriales(copia));
            }
            catch (Exception ex)
            {
                Plugin.Registro.LogError("No se ha podido aplicar el modelo en el garaje. " + ex);
            }
        }

        /// <summary>Da al coche su propia copia de la pintura; si no, cambiaría también la del coche base.</summary>
        private static Material SepararMateriales(GameObject raiz)
        {
            var copias = new Dictionary<Material, Material>();
            Material principal = null;
            foreach (MeshRenderer pieza in raiz.GetComponentsInChildren<MeshRenderer>(true))
            {
                Material[] materiales = pieza.sharedMaterials;
                bool cambiado = false;
                for (int i = 0; i < materiales.Length; i++)
                {
                    Material original = materiales[i];
                    if (original == null || original.shader.name != ShaderCoche) continue;
                    Material copia;
                    if (!copias.TryGetValue(original, out copia))
                    {
                        copia = new Material(original) { name = Coche.Prefab, hideFlags = HideFlags.DontUnloadUnusedAsset };
                        copias.Add(original, copia);
                        if (principal == null) principal = copia;
                    }
                    materiales[i] = copia;
                    cambiado = true;
                }
                if (cambiado) pieza.sharedMaterials = materiales;
            }
            return principal;
        }

        private static void PonerSonido(GameObject plantilla)
        {
            var donante = Resources.Load(Coche.RaizPrefabs + Coche.PrefabSonido + "/" + Coche.PrefabSonido) as GameObject;
            var origen = donante != null ? donante.GetComponent<SoundController>() : null;
            var destino = plantilla.GetComponent<SoundController>();
            if (origen == null || destino == null) return;
            destino.engineThrottle = origen.engineThrottle;
            destino.engineNoThrottle = origen.engineNoThrottle;
            // Más grave que el V8 original: es un motor grande y de pocas vueltas.
            destino.engineThrottlePitchFactor = origen.engineThrottlePitchFactor * 0.75f;
            destino.engineNoThrottlePitchFactor = origen.engineNoThrottlePitchFactor * 0.75f;
        }
    }

    internal static class Texturas
    {
        public static Texture2D Leer(string ruta, bool lineal)
        {
            try
            {
                var textura = new Texture2D(2, 2, TextureFormat.RGBA32, true, lineal);
                if (!ImageConversion.LoadImage(textura, File.ReadAllBytes(ruta)))
                {
                    Plugin.Registro.LogWarning("Imagen no válida: " + Path.GetFileName(ruta));
                    return null;
                }
                textura.name = Path.GetFileNameWithoutExtension(ruta);
                textura.wrapMode = TextureWrapMode.Clamp;
                textura.anisoLevel = 4;
                textura.hideFlags = HideFlags.DontUnloadUnusedAsset;
                return textura;
            }
            catch (Exception ex)
            {
                Plugin.Registro.LogWarning("No se puede leer " + Path.GetFileName(ruta) + ": " + ex.Message);
                return null;
            }
        }
    }
}
