using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using Microsoft.Win32;

namespace InstaladorTramos
{
    /// <summary>Fallo que se puede contar tal cual a quien usa el instalador.</summary>
    internal sealed class Aviso : Exception
    {
        internal Aviso(string texto) : base(texto) { }
    }

    /// <summary>Una versión publicada en GitHub.</summary>
    internal sealed class Publicacion
    {
        internal Version Version;
        internal string Novedades, Url, Huella;
        internal long Bytes;
    }

    /// <summary>Busca el juego y las versiones, e instala. No sabe nada de ventanas.</summary>
    internal sealed class Motor
    {
        internal const string Mod = "Andalucia";
        internal const string PaginaVersiones = "https://github.com/SirJavs/Art-of-Rally/releases";
        private const string Exe = "artofrally.exe";

        // El repositorio tiene más mods: las versiones de este se reconocen por el comienzo de la etiqueta.
        private const string Etiqueta = "andalucia-v";

        internal string UrlVersiones = "https://api.github.com/repos/SirJavs/Art-of-Rally/releases?per_page=100";

        // BepInEx va fijado a la versión con la que se prueba el mod, con la huella de su archivo oficial.
        internal string UrlBepInEx = "https://github.com/BepInEx/BepInEx/releases/download/v5.4.23.6/BepInEx_win_x64_5.4.23.6.zip";
        internal string HuellaBepInEx = "6c57a714a892efb4e9e1fef63d608a3391f30ec984031c465404e4ee381a0755";

        /// <summary>Recibe lo que se está haciendo y el porcentaje (-1 si no se sabe).</summary>
        internal Action<string, int> Progreso = delegate { };

        // ---------------------------------------------------------------- juego

        internal static bool EsElJuego(string carpeta)
        {
            return !string.IsNullOrEmpty(carpeta) && File.Exists(Path.Combine(carpeta, Exe));
        }

        internal static string BuscarJuego()
        {
            var steam = new List<string>();
            foreach (string clave in new[]
            {
                @"HKEY_CURRENT_USER\Software\Valve\Steam|SteamPath",
                @"HKEY_LOCAL_MACHINE\SOFTWARE\WOW6432Node\Valve\Steam|InstallPath",
                @"HKEY_LOCAL_MACHINE\SOFTWARE\Valve\Steam|InstallPath"
            })
            {
                string[] p = clave.Split('|');
                try { steam.Add(Registry.GetValue(p[0], p[1], null) as string); }
                catch (Exception) { /* sin permiso para leer esa clave: quedan las demás */ }
            }
            steam.Add(@"C:\Program Files (x86)\Steam");
            return BuscarEn(steam);
        }

        /// <summary>Mira en las bibliotecas de Steam, que pueden estar en otros discos.</summary>
        internal static string BuscarEn(IEnumerable<string> carpetasSteam)
        {
            foreach (string steam in carpetasSteam.Where(c => !string.IsNullOrEmpty(c)))
            {
                var bibliotecas = new List<string> { steam };
                string lista = Path.Combine(steam, "steamapps", "libraryfolders.vdf");
                try
                {
                    if (File.Exists(lista))
                        foreach (Match m in Regex.Matches(File.ReadAllText(lista), "\"path\"\\s+\"([^\"]+)\""))
                            bibliotecas.Add(m.Groups[1].Value.Replace(@"\\", @"\"));
                }
                catch (IOException) { /* Steam la está escribiendo: queda la biblioteca principal */ }
                foreach (string b in bibliotecas)
                {
                    string juego = Path.Combine(b, "steamapps", "common", "artofrally");
                    if (EsElJuego(juego)) return Path.GetFullPath(juego);
                }
            }
            return null;
        }

        internal static bool JuegoAbierto()
        {
            return Process.GetProcessesByName("artofrally").Length > 0;
        }

        private static string CarpetaMod(string juego) { return Path.Combine(juego, "BepInEx", "plugins", Mod); }

        internal static bool TieneBepInEx(string juego)
        {
            return File.Exists(Path.Combine(juego, "winhttp.dll")) && File.Exists(Path.Combine(juego, "BepInEx", "core", "BepInEx.dll"));
        }

        /// <summary>Versión instalada, o null si no está.</summary>
        internal static Version Instalada(string juego)
        {
            return VersionDe(Path.Combine(CarpetaMod(juego), Mod + ".dll"));
        }

        private static Version VersionDe(string dll)
        {
            if (!File.Exists(dll)) return null;
            FileVersionInfo v = FileVersionInfo.GetVersionInfo(dll);
            return new Version(v.FileMajorPart, v.FileMinorPart, v.FileBuildPart);
        }

        // ---------------------------------------------------------------- versiones

        internal Publicacion Ultima()
        {
            string json;
            try { json = Encoding.UTF8.GetString(Descargar(UrlVersiones, null, 0)); }
            catch (WebException ex)
            {
                var r = ex.Response as HttpWebResponse;
                if (r != null && (int)r.StatusCode == 403)
                    throw new Aviso("GitHub limita las consultas por hora y ya se han agotado. Prueba dentro de un rato.");
                throw new Aviso("No se ha podido consultar GitHub. Comprueba la conexión a internet.\n\n" + ex.Message);
            }
            Publicacion mejor = Elegir(json);
            if (mejor == null) throw new Aviso("Todavía no hay ninguna versión publicada.\n\nPágina de versiones: " + PaginaVersiones);
            return mejor;
        }

        /// <summary>De la respuesta de GitHub, la versión más alta de este mod que esté completa.</summary>
        internal static Publicacion Elegir(string json)
        {
            Publicacion mejor = null;
            var lista = new JavaScriptSerializer { MaxJsonLength = int.MaxValue }.DeserializeObject(json) as object[];
            foreach (Dictionary<string, object> p in (lista ?? new object[0]).OfType<Dictionary<string, object>>())
            {
                string etiqueta = Texto(p, "tag_name");
                Version v;
                if (!etiqueta.StartsWith(Etiqueta, StringComparison.OrdinalIgnoreCase) || !Version.TryParse(etiqueta.Substring(Etiqueta.Length), out v)) continue;
                if (true.Equals(p["draft"]) || true.Equals(p["prerelease"])) continue;
                if (v.Build < 0) v = new Version(v.Major, v.Minor, 0);
                object archivos;
                if (!p.TryGetValue("assets", out archivos) || !(archivos is object[])) continue;
                Dictionary<string, object> zip = ((object[])archivos).OfType<Dictionary<string, object>>()
                    .FirstOrDefault(a => Texto(a, "name").EndsWith(".zip", StringComparison.OrdinalIgnoreCase));
                // Sin huella no se puede comprobar la descarga, así que esa versión no cuenta.
                if (zip == null || !Texto(zip, "digest").StartsWith("sha256:")) continue;
                if (mejor != null && mejor.Version >= v) continue;
                mejor = new Publicacion
                {
                    Version = v, Novedades = Texto(p, "body").Trim(), Url = Texto(zip, "browser_download_url"),
                    Huella = Texto(zip, "digest").Substring(7), Bytes = Convert.ToInt64(zip["size"])
                };
            }
            return mejor;
        }

        private static string Texto(Dictionary<string, object> d, string clave)
        {
            object v;
            return d.TryGetValue(clave, out v) && v != null ? v.ToString() : "";
        }

        private byte[] Descargar(string url, string que, long bytes)
        {
            var peticion = (HttpWebRequest)WebRequest.Create(url);
            peticion.UserAgent = "Instalador-Tramos-de-Espana";
            peticion.Timeout = peticion.ReadWriteTimeout = 30000;
            using (WebResponse r = peticion.GetResponse())
            using (Stream origen = r.GetResponseStream())
            using (var todo = new MemoryStream())
            {
                long total = r.ContentLength > 0 ? r.ContentLength : bytes;
                var trozo = new byte[81920];
                int n, antes = -1;
                while ((n = origen.Read(trozo, 0, trozo.Length)) > 0)
                {
                    todo.Write(trozo, 0, n);
                    int ahora = total > 0 ? (int)Math.Min(100, todo.Length * 100 / total) : -1;
                    if (que != null && ahora != antes) Progreso(que, antes = ahora);
                }
                return todo.ToArray();
            }
        }

        private byte[] DescargarComprobado(string url, string que, long bytes, string huella)
        {
            byte[] datos;
            try { datos = Descargar(url, que, bytes); }
            catch (Exception ex) when (ex is WebException || ex is IOException)
            {
                throw new Aviso("La descarga se ha cortado. No se ha cambiado nada; vuelve a intentarlo.\n\n" + ex.Message);
            }
            using (SHA256 sha = SHA256.Create())
            {
                string real = BitConverter.ToString(sha.ComputeHash(datos)).Replace("-", "");
                if (!real.Equals(huella, StringComparison.OrdinalIgnoreCase))
                    throw new Aviso("El archivo descargado no coincide con el publicado, así que no se ha instalado. Vuelve a intentarlo.");
            }
            return datos;
        }

        // ---------------------------------------------------------------- instalar

        internal void Instalar(string juego, Publicacion p)
        {
            ExigirCerrado(juego);
            // Primero se descarga y se comprueba todo; hasta entonces no se toca el juego.
            byte[] bepinex = TieneBepInEx(juego) ? null : DescargarComprobado(UrlBepInEx, "Descargando BepInEx", 0, HuellaBepInEx);
            byte[] zip = DescargarComprobado(p.Url, "Descargando los tramos", p.Bytes, p.Huella);

            Progreso("Instalando", -1);
            ExigirCerrado(juego);
            if (bepinex != null) Extraer(bepinex, juego, false);

            string bep = Path.Combine(juego, "BepInEx"), destino = CarpetaMod(juego);
            // Fuera de «plugins»: BepInEx cargaría también las copias que encontrara dentro.
            string nueva = Path.Combine(bep, Mod + ".nuevo"), anterior = Path.Combine(bep, Mod + ".anterior");
            Directory.CreateDirectory(Path.Combine(bep, "plugins"));
            Recuperar(destino, anterior);
            Borrar(nueva);
            try
            {
                Extraer(zip, nueva, true);
                string contenido = Path.Combine(nueva, Mod);
                Version v = VersionDe(Path.Combine(contenido, Mod + ".dll"));
                if (v == null || v != p.Version) throw new Aviso("La versión publicada está mal empaquetada. No se ha cambiado nada.");
                if (Directory.Exists(destino)) Directory.Move(destino, anterior);
                try { Directory.Move(contenido, destino); }
                catch
                {
                    Recuperar(destino, anterior);
                    throw;
                }
            }
            finally { Borrar(nueva); }
            Borrar(anterior);
            Progreso("Listo", 100);
        }

        internal void Desinstalar(string juego)
        {
            ExigirCerrado(juego);
            string destino = CarpetaMod(juego), fuera = Path.Combine(juego, "BepInEx", Mod + ".anterior");
            Borrar(fuera);
            // Se aparta entera antes de borrarla: si algo la tiene abierta, falla aquí y no queda a medias.
            if (Directory.Exists(destino)) Directory.Move(destino, fuera);
            Borrar(fuera);
        }

        private static void ExigirCerrado(string juego)
        {
            if (!EsElJuego(juego)) throw new Aviso("En esa carpeta no está el juego.");
            if (JuegoAbierto()) throw new Aviso("El juego está abierto. Ciérralo y vuelve a intentarlo.");
        }

        /// <summary>Si una instalación anterior se cortó a medias, devuelve a su sitio la versión que había.</summary>
        private static void Recuperar(string destino, string anterior)
        {
            if (!Directory.Exists(anterior)) return;
            if (Directory.Exists(destino)) Borrar(anterior);
            else Directory.Move(anterior, destino);
        }

        private static void Borrar(string carpeta)
        {
            if (Directory.Exists(carpeta)) Directory.Delete(carpeta, true);
        }

        private static void Extraer(byte[] zip, string destino, bool pisar)
        {
            string raiz = Path.GetFullPath(destino).TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar;
            using (var archivo = new ZipArchive(new MemoryStream(zip), ZipArchiveMode.Read))
                foreach (ZipArchiveEntry e in archivo.Entries)
                {
                    if (e.FullName.EndsWith("/")) continue;
                    string ruta = Path.GetFullPath(Path.Combine(raiz, e.FullName));
                    if (!ruta.StartsWith(raiz, StringComparison.OrdinalIgnoreCase)) throw new Aviso("El archivo descargado contiene rutas no válidas.");
                    if (!pisar && File.Exists(ruta)) continue;
                    Directory.CreateDirectory(Path.GetDirectoryName(ruta));
                    using (Stream de = e.Open())
                    using (FileStream a = File.Create(ruta)) de.CopyTo(a);
                }
        }
    }
}
