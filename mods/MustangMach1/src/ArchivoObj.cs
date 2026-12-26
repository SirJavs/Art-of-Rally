using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEngine;

namespace MustangMach1
{
    /// <summary>Lector de modelos .obj. No crea objetos de Unity, así que se puede probar fuera del juego.</summary>
    internal sealed class ArchivoObj
    {
        public sealed class Parte
        {
            public string Objeto;
            public string Material;
            public readonly List<Vector3> Vertices = new List<Vector3>();
            public readonly List<Vector3> Normales = new List<Vector3>();
            public readonly List<Vector2> Uvs = new List<Vector2>();
            public readonly List<int> Triangulos = new List<int>();
            public bool SinNormales;
            internal readonly Dictionary<long[], int> Indices = new Dictionary<long[], int>(new Comparador());
        }

        public readonly List<Parte> Partes = new List<Parte>();

        private static readonly char[] Espacios = { ' ', '\t' };

        private sealed class Comparador : IEqualityComparer<long[]>
        {
            public bool Equals(long[] a, long[] b) { return a[0] == b[0] && a[1] == b[1] && a[2] == b[2]; }
            public int GetHashCode(long[] a) { return (int)(a[0] * 73856093 ^ a[1] * 19349663 ^ a[2] * 83492791); }
        }

        public static ArchivoObj Leer(string ruta)
        {
            var obj = new ArchivoObj();
            var v = new List<Vector3>();
            var vn = new List<Vector3>();
            var vt = new List<Vector2>();
            var porClave = new Dictionary<string, Parte>();
            string material = "", objeto = "";

            foreach (string cruda in File.ReadAllLines(ruta))
            {
                string linea = cruda.Trim();
                if (linea.Length == 0 || linea[0] == '#') continue;
                int corte = linea.IndexOfAny(Espacios);
                if (corte < 0) continue;
                string orden = linea.Substring(0, corte);
                string valor = linea.Substring(corte + 1).Trim();
                switch (orden)
                {
                    // El .obj usa ejes de mano derecha y Unity de mano izquierda: se invierte X.
                    case "v": v.Add(Invertir(Tres(valor))); break;
                    case "vn": vn.Add(Invertir(Tres(valor))); break;
                    case "vt":
                        float[] uv = Numeros(valor, 2);
                        vt.Add(new Vector2(uv[0], uv[1]));
                        break;
                    case "o": objeto = valor; break;
                    case "usemtl": material = valor; break;
                    case "f":
                        Parte parte;
                        string clave = objeto + "|" + material;
                        if (!porClave.TryGetValue(clave, out parte))
                        {
                            parte = new Parte { Objeto = objeto, Material = material };
                            porClave.Add(clave, parte);
                            obj.Partes.Add(parte);
                        }
                        Cara(parte, valor, v, vt, vn);
                        break;
                }
            }
            return obj;
        }

        private static void Cara(Parte parte, string valor, List<Vector3> v, List<Vector2> vt, List<Vector3> vn)
        {
            string[] esquinas = valor.Split(Espacios, StringSplitOptions.RemoveEmptyEntries);
            var indices = new int[esquinas.Length];
            for (int i = 0; i < esquinas.Length; i++)
            {
                string[] p = esquinas[i].Split('/');
                var clave = new long[]
                {
                    Indice(p[0], v.Count),
                    p.Length > 1 && p[1].Length > 0 ? Indice(p[1], vt.Count) : -1,
                    p.Length > 2 && p[2].Length > 0 ? Indice(p[2], vn.Count) : -1
                };
                int indice;
                if (!parte.Indices.TryGetValue(clave, out indice))
                {
                    indice = parte.Vertices.Count;
                    parte.Indices.Add(clave, indice);
                    parte.Vertices.Add(v[(int)clave[0]]);
                    parte.Uvs.Add(clave[1] >= 0 ? vt[(int)clave[1]] : Vector2.zero);
                    parte.Normales.Add(clave[2] >= 0 ? vn[(int)clave[2]] : Vector3.up);
                    if (clave[2] < 0) parte.SinNormales = true;
                }
                indices[i] = indice;
            }
            // Al invertir X también se invierte el sentido de las caras.
            for (int i = 1; i + 1 < indices.Length; i++)
            {
                parte.Triangulos.Add(indices[0]);
                parte.Triangulos.Add(indices[i + 1]);
                parte.Triangulos.Add(indices[i]);
            }
        }

        private static int Indice(string texto, int total)
        {
            int n = int.Parse(texto, CultureInfo.InvariantCulture);
            return n > 0 ? n - 1 : total + n;
        }

        private static Vector3 Invertir(Vector3 p) { return new Vector3(-p.x, p.y, p.z); }

        private static Vector3 Tres(string valor)
        {
            float[] n = Numeros(valor, 3);
            return new Vector3(n[0], n[1], n[2]);
        }

        private static float[] Numeros(string valor, int cuantos)
        {
            string[] trozos = valor.Split(Espacios, StringSplitOptions.RemoveEmptyEntries);
            var n = new float[cuantos];
            for (int i = 0; i < cuantos && i < trozos.Length; i++)
                n[i] = float.Parse(trozos[i], NumberStyles.Float, CultureInfo.InvariantCulture);
            return n;
        }
    }
}
