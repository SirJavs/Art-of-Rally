using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using UnityEngine;

namespace Andalucia
{
    /// <summary>
    /// Ficha del tramo y su registro en el juego. El juego conserva su cargador de tramos propios
    /// (CustomWorldSerializer) y la escena vacía donde los monta, pero ya no busca tramos en el disco:
    /// basta con darle la ficha para que lo añada a la zona CUSTOM y lo cargue él mismo.
    /// </summary>
    internal static class Tramo
    {
        internal const string Pais = "españa";
        private const string Nombre = "andalucía";
        private const float Kilometros = 5.5f;

        /// <summary>Solo tramo, en los dos sentidos. Con valores menores saldría también en conducción libre.</summary>
        private const int SoloTramo = 2;

        private static SerializationHelper.ModMetadata ficha;

        internal static SerializationHelper.ModMetadata Leer(string carpetaMod)
        {
            string carpeta = Path.Combine(carpetaMod, "tramo");
            byte[] datos = File.ReadAllBytes(Path.Combine(carpeta, "data.fun"));
            byte[] mallas = File.ReadAllBytes(Path.Combine(carpeta, "MeshBlob.fun"));
            // El juego las lee al cargar el tramo; si faltaran, se quedaría a medias.
            foreach (string imagen in new[] { "suelo.png", "paleta.png" })
                if (!File.Exists(Path.Combine(carpeta, imagen))) throw new FileNotFoundException("falta una imagen del tramo", imagen);
            return new SerializationHelper.ModMetadata
            {
                _stageName = Nombre,
                _shortDescription = "Olivares, horquillas, un pueblo blanco y un arroyo.",
                _author = "SirJavs",
                _version = 2,
                _path = carpeta,
                _isValidMod = true,
                _trackLength = Kilometros,
                _roadSurfacePrimary = (int)SerializationHelper.CustomStageData.ROAD_SURFACE.DIRT,
                _roadSurfaceSecondary = -1,
                _mapType = SoloTramo,
                _hash = Huella(datos, mallas),
                _polaroidSprite = Tarjeta(Path.Combine(carpetaMod, "tarjeta.jpg")),
                // El juego no sube los tiempos de los tramos que no usan clasificaciones.
                _isUsingLeaderboards = false,
                _isUsingCollectables = false
            };
        }

        /// <summary>Hay que llamarlo antes de que el juego cree sus zonas: es entonces cuando lee las fichas.</summary>
        internal static void Registrar(SerializationHelper.ModMetadata nueva)
        {
            ficha = nueva;
            var fichas = new List<SerializationHelper.ModMetadata>(CustomWorldSerializer._availableMods);
            fichas.Add(ficha);
            CustomWorldSerializer._availableMods = fichas.ToArray();
        }

        /// <summary>Retira el tramo con el juego ya arrancado.</summary>
        internal static void Quitar()
        {
            var fichas = new List<SerializationHelper.ModMetadata>(CustomWorldSerializer._availableMods);
            fichas.Remove(ficha);
            CustomWorldSerializer._availableMods = fichas.ToArray();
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
            catch (IOException ex)
            {
                Plugin.Registro.LogWarning("Tarjeta sin imagen: " + ex.Message);
                return null;
            }
        }
    }
}
