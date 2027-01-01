using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using UnityEngine;

namespace Andalucia
{
    /// <summary>
    /// Fichas de los tramos y su registro en el juego. El juego conserva su cargador de tramos propios
    /// (CustomWorldSerializer) y la escena vacía donde los monta, pero ya no busca tramos en el disco:
    /// basta con darle la ficha para que lo añada a la zona CUSTOM y lo cargue él mismo.
    /// </summary>
    internal static class Tramo
    {
        internal const string Pais = "españa";

        /// <summary>Solo tramo, en los dos sentidos. Con valores menores saldría también en conducción libre.</summary>
        private const int SoloTramo = 2;

        /// <summary>Los tramos del mod, en el orden en que salen en los menús.</summary>
        private static readonly Datos[] Todos =
        {
            new Datos
            {
                Carpeta = "tramo", Tarjeta = "tarjeta.jpg", Nombre = "andalucía", Kilometros = 5.5f,
                Firme = SerializationHelper.CustomStageData.ROAD_SURFACE.DIRT,
                Descripcion = "Olivares, horquillas, un pueblo blanco y un arroyo."
            },
            new Datos
            {
                Carpeta = "hazas-llanas", Tarjeta = "hazas-llanas.jpg", Nombre = "hazas llanas", Kilometros = 8.0f,
                Firme = SerializationHelper.CustomStageData.ROAD_SURFACE.TARMAC_DRY,
                Descripcion = "De Güéjar Sierra a la nieve. Trazado: © OpenStreetMap contributors."
            },
            new Datos
            {
                Carpeta = "lagos", Tarjeta = "lagos.jpg", Nombre = "lagos de covadonga", Kilometros = 12.4f,
                Firme = SerializationHelper.CustomStageData.ROAD_SURFACE.TARMAC_DRY,
                Descripcion = "De Covadonga al lago Ercina. Relieve: CC-BY 4.0 scne.es. Mapa: © OpenStreetMap contributors."
            }
        };

        private static readonly List<SerializationHelper.ModMetadata> fichas = new List<SerializationHelper.ModMetadata>();

        private sealed class Datos
        {
            internal string Carpeta, Tarjeta, Nombre, Descripcion;
            internal float Kilometros;
            internal SerializationHelper.CustomStageData.ROAD_SURFACE Firme;
        }

        /// <summary>Lee las fichas de todos los tramos. Si uno falla, los demás siguen.</summary>
        internal static List<SerializationHelper.ModMetadata> Leer(string carpetaMod)
        {
            var leidas = new List<SerializationHelper.ModMetadata>();
            foreach (Datos datos in Todos)
            {
                try
                {
                    leidas.Add(Leer(carpetaMod, datos));
                }
                catch (Exception ex)
                {
                    Plugin.Registro.LogError("No se ha podido leer el tramo «" + datos.Nombre + "». " + ex);
                }
            }
            return leidas;
        }

        private static SerializationHelper.ModMetadata Leer(string carpetaMod, Datos tramo)
        {
            string carpeta = Path.Combine(carpetaMod, tramo.Carpeta);
            byte[] datos = File.ReadAllBytes(Path.Combine(carpeta, "data.fun"));
            byte[] mallas = File.ReadAllBytes(Path.Combine(carpeta, "MeshBlob.fun"));
            // El juego las lee al cargar el tramo; si faltaran, se quedaría a medias.
            foreach (string imagen in new[] { "suelo.png", "paleta.png" })
                if (!File.Exists(Path.Combine(carpeta, imagen))) throw new FileNotFoundException("falta una imagen del tramo", imagen);
            return new SerializationHelper.ModMetadata
            {
                _stageName = tramo.Nombre,
                _shortDescription = tramo.Descripcion,
                _author = "SirJavs",
                _version = 2,
                _path = carpeta,
                _isValidMod = true,
                _trackLength = tramo.Kilometros,
                _roadSurfacePrimary = (int)tramo.Firme,
                _roadSurfaceSecondary = -1,
                _mapType = SoloTramo,
                _hash = Huella(datos, mallas),
                _polaroidSprite = Tarjeta(Path.Combine(carpetaMod, tramo.Tarjeta)),
                // El juego no sube los tiempos de los tramos que no usan clasificaciones.
                _isUsingLeaderboards = false,
                _isUsingCollectables = false
            };
        }

        /// <summary>Hay que llamarlo antes de que el juego cree sus zonas: es entonces cuando lee las fichas.</summary>
        internal static void Registrar(List<SerializationHelper.ModMetadata> nuevas)
        {
            fichas.AddRange(nuevas);
            var todas = new List<SerializationHelper.ModMetadata>(CustomWorldSerializer._availableMods);
            todas.AddRange(nuevas);
            CustomWorldSerializer._availableMods = todas.ToArray();
        }

        /// <summary>Retira los tramos con el juego ya arrancado.</summary>
        internal static void Quitar()
        {
            var todas = new List<SerializationHelper.ModMetadata>(CustomWorldSerializer._availableMods);
            todas.RemoveAll(fichas.Contains);
            fichas.Clear();
            CustomWorldSerializer._availableMods = todas.ToArray();
            AreaManager.InitCustomArea();
        }

        /// <summary>Identifica el tramo por su contenido, con el mismo largo que las huellas del juego.</summary>
        private static string Huella(byte[] datos, byte[] mallas)
        {
            using (SHA256 sha = SHA256.Create())
            {
                sha.TransformBlock(datos, 0, datos.Length, null, 0);
                sha.TransformFinalBlock(mallas, 0, mallas.Length);
                var texto = new StringBuilder(64);
                foreach (byte b in sha.Hash) texto.Append(b.ToString("x2"));
                return texto.ToString(0, 35);
            }
        }

        /// <summary>Imagen de la tarjeta del tramo. Sin ella se puede jugar igual.</summary>
        private static Sprite Tarjeta(string archivo)
        {
            try
            {
                byte[] contenido = File.ReadAllBytes(archivo);
                var textura = new Texture2D(2, 2, TextureFormat.RGB24, true) { hideFlags = HideFlags.HideAndDontSave };
                if (!textura.LoadImage(contenido)) throw new InvalidDataException("no es una imagen válida");
                Sprite imagen = Sprite.Create(textura, new Rect(0, 0, textura.width, textura.height), new Vector2(0.5f, 0.5f));
                imagen.hideFlags = HideFlags.HideAndDontSave;
                return imagen;
            }
            catch (Exception ex)
            {
                Plugin.Registro.LogWarning("Tarjeta sin imagen: " + ex.Message);
                return null;
            }
        }
    }
}
